#!/usr/bin/env python3
"""Collect public jobs from registered ATS boards; report manual sources without fetching."""

import argparse
import html
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import tempfile
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlparse
from urllib.request import Request, urlopen


def add_search_options(parser):
    def keyword(value):
        if not value.strip():
            raise argparse.ArgumentTypeError("expected a non-empty phrase")
        return value.strip()

    parser.add_argument("--title-only", action="store_true", help="Match keywords only in job titles")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--keyword", action="append", default=[], type=keyword,
                       help="Match a phrase in title or description. Repeat for alternatives.")
    group.add_argument("--profile", choices=["react-native"], help="Use specialized mobile triage")


def keyword_signal(title, description, keywords, title_only=False):
    if not keywords:
        return "unfiltered"
    fields = [("title_match", title)]
    if not title_only:
        fields.append(("description_match", description))
    for signal, text in fields:
        for phrase in keywords:
            pattern = r"(?<!\w)" + r"[\s-]+".join(map(re.escape, phrase.split())) + r"(?!\w)"
            if re.search(pattern, text or "", re.I):
                return signal
    return "no_match"


class PlainText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def strip_html(value):
    parser = PlainText()
    parser.feed(html.unescape(value or ""))
    return re.sub(r"\s+", " ", " ".join(parser.parts)).strip()


def parse_board(url):
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.username or parsed.password:
        raise ValueError("board_url must be an HTTPS ATS board URL")
    host = parsed.hostname or ""
    path = [part for part in parsed.path.split("/") if part]
    if not path:
        raise ValueError("board_url is missing a board name")
    if host == "jobs.ashbyhq.com":
        ats = "ashby"
        board = path[0]
    elif host in {"boards.greenhouse.io", "job-boards.greenhouse.io"}:
        ats = "greenhouse"
        board = path[0]
    elif host in {"jobs.lever.co", "jobs.eu.lever.co"}:
        ats = "lever_eu" if host == "jobs.eu.lever.co" else "lever"
        board = path[0]
    else:
        raise ValueError("unsupported ATS board host")
    if not re.fullmatch(r"[A-Za-z0-9._-]+", board):
        raise ValueError("invalid board name")
    return ats, board


def fetch_json(url, timeout):
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "job-hunt-engine/2.0"})
    with urlopen(request, timeout=timeout) as response:
        raw = response.read(15_000_001)
        if len(raw) > 15_000_000:
            raise ValueError("ATS response exceeds 15 MB")
        return json.loads(raw)


def _rows_from_payload(data, key, ats):
    if ats == "lever" or ats == "lever_eu":
        if not isinstance(data, list):
            raise ValueError("unexpected Lever response")
        return data
    rows = data.get(key) if isinstance(data, dict) else None
    if not isinstance(rows, list):
        raise ValueError(f"unexpected {ats.title()} response")
    return rows


def collect_board(ats, board, timeout):
    safe = quote(board, safe="")
    if ats == "ashby":
        data = fetch_json(f"https://api.ashbyhq.com/posting-api/job-board/{safe}?includeCompensation=true", timeout)
        return _rows_from_payload(data, "jobs", ats)
    if ats == "greenhouse":
        data = fetch_json(f"https://boards-api.greenhouse.io/v1/boards/{safe}/jobs?content=true", timeout)
        return _rows_from_payload(data, "jobs", ats)
    if ats in {"lever", "lever_eu"}:
        rows = []
        lever_api = "api.eu.lever.co" if ats == "lever_eu" else "api.lever.co"
        for page in range(50):
            batch = fetch_json(f"https://{lever_api}/v0/postings/{safe}?mode=json&limit=100&skip={page * 100}", timeout)
            if not isinstance(batch, list):
                raise ValueError("unexpected Lever response")
            rows.extend(batch)
            if len(batch) < 100:
                break
        else:
            raise ValueError("Lever board exceeds 5,000 postings; coverage incomplete")
        return rows
    raise ValueError("unsupported ATS")


def _first_string(*values):
    return next((value for value in values if isinstance(value, str) and value.strip()), None)


def _country_code(value):
    if isinstance(value, dict):
        for key in ("countryCode", "country_code", "country_code_iso2", "countryCodeIso2"):
            code = value.get(key)
            if isinstance(code, str) and code.strip():
                return code.strip()
        for nested in value.values():
            code = _country_code(nested)
            if code:
                return code
    elif isinstance(value, list):
        for item in value:
            code = _country_code(item)
            if code:
                return code
    return None


def _ashby_location_details(row):
    locations = [{"location": row.get("location"), "address": row.get("address")}]
    locations.extend(row.get("secondaryLocations") or [])
    details = []
    for item in locations:
        if not isinstance(item, dict):
            continue
        address = item.get("address")
        if not isinstance(address, dict):
            address = {}
        postal = address.get("postalAddress")
        if not isinstance(postal, dict):
            postal = {}
        label = _first_string(item.get("location"))
        country = _first_string(postal.get("addressCountry"), address.get("addressCountry"))
        if label or country:
            details.append({"location": label, "country": country})
    return details


def normalize_row(ats, row):
    if not isinstance(row, dict):
        raise ValueError("record is not an object")
    if ats == "ashby":
        locations_raw = [row.get("location")]
        locations_raw.extend(
            item.get("location") for item in (row.get("secondaryLocations") or [])
            if isinstance(item, dict)
        )
        normalized = {
            "id": (row.get("jobUrl") or "").rstrip("/").split("/")[-1],
            "title": row.get("title"),
            "description": row.get("descriptionPlain") or strip_html(row.get("descriptionHtml")),
            "locations": locations_raw,
            "location_details": _ashby_location_details(row),
            "workplace_type": row.get("workplaceType"),
            "isRemote": row.get("isRemote"),
            "official_url": row.get("jobUrl"),
            "apply_url": row.get("applyUrl"),
            "published_at": row.get("publishedAt"),
            "compensation": row.get("compensation"),
            "is_listed": row.get("isListed", True),
            "country_code": _country_code(row),
        }
    elif ats == "greenhouse":
        location = row.get("location")
        normalized = {
            "id": str(row.get("id") or ""),
            "title": row.get("title"),
            "description": strip_html(row.get("content")),
            "locations": [location.get("name") if isinstance(location, dict) else location],
            "workplace_type": None,
            "isRemote": row.get("isRemote"),
            "official_url": row.get("absolute_url"),
            "apply_url": row.get("absolute_url"),
            "published_at": None,
            "updated_at": row.get("updated_at"),
            "compensation": None,
            "country_code": _country_code(row),
        }
    else:
        categories = row.get("categories") or {}
        locations = categories.get("allLocations") or [categories.get("location")]
        normalized = {
            "id": row.get("id"),
            "title": row.get("text"),
            "description": " ".join(filter(None, [
                row.get("descriptionPlain"), row.get("additionalPlain"),
                *[strip_html(item.get("content")) for item in (row.get("lists") or []) if isinstance(item, dict)],
            ])),
            "locations": locations if isinstance(locations, list) else [locations],
            "workplace_type": row.get("workplaceType"),
            "isRemote": row.get("isRemote"),
            "official_url": row.get("hostedUrl"),
            "apply_url": row.get("applyUrl"),
            "published_at": None,
            "compensation": row.get("salaryRange"),
            "country_code": _country_code(row),
        }
    normalized["title"] = _first_string(normalized.get("title"))
    normalized["description"] = normalized.get("description") if isinstance(normalized.get("description"), str) else ""
    normalized["locations"] = [
        item.strip() for item in normalized.get("locations", [])
        if isinstance(item, str) and item.strip()
    ]
    if not normalized["title"]:
        raise ValueError("record is missing a title")
    if not isinstance(normalized.get("official_url"), str) or not normalized["official_url"].strip():
        raise ValueError("record is missing an official URL")
    if not isinstance(normalized.get("id"), (str, int)) or not str(normalized["id"]).strip():
        normalized["id"] = normalized["official_url"].rstrip("/").split("/")[-1]
    return normalized


_RN_TITLE = re.compile(r"\breact[\s\-‑–]*native\b", re.I)
_RN_CONTEXT = re.compile(
    r"\b(?:build|implement|develop|maintain|ship|create|architect|write|deliver)\w*\b"
    r"[^.!?]{0,100}\breact[\s\-‑–]*native\b",
    re.I,
)
_OTHER_ROLE = re.compile(
    r"\b(?:developer support|technical support|customer support|customer success|"
    r"sales engineer(?:ing)?|data infrastructure|data platform|data engineer(?:ing)?|"
    r"data scientist|marketing|recruiter)\b",
    re.I,
)
_MOBILE_ROLE = re.compile(
    r"\bmobile\b|\bios\b|\bandroid\b|\bsdk\b|\bquality platform\b|\bmobile platform\b",
    re.I,
)
_MOBILE_TECH = re.compile(r"\b(?:swift|swiftui|kotlin|jetpack compose|android|ios|flutter)\b", re.I)
_EXPO_CONTEXT = re.compile(r"\b(?:expo|eas)\b.{0,70}\b(?:react native|mobile|app|application)\b", re.I)


def classify_job(title, description):
    title = title or ""
    description = description or ""
    text = f"{title}\n{description}"
    if _OTHER_ROLE.search(title):
        return "low_signal", "low", "title points to a role outside mobile product engineering"
    if _RN_TITLE.search(title) or _RN_CONTEXT.search(text):
        return "react_native", "high", "React Native appears in a mobile engineering context"
    if _MOBILE_ROLE.search(title) and _MOBILE_TECH.search(text):
        return "mobile_adjacent", "medium", "mobile role or platform with native/mobile technology"
    if _MOBILE_ROLE.search(title) and _EXPO_CONTEXT.search(text):
        return "mobile_adjacent", "low", "mobile role with Expo context; confirm React Native scope"
    if _RN_TITLE.search(text):
        return "low_signal", "low", "React Native is mentioned without clear mobile engineering ownership"
    if re.search(r"\bexpo\b", text, re.I):
        return "low_signal", "low", "Expo mention lacks clear mobile/React Native context"
    return "low_signal", "low", "no clear React Native or mobile engineering signal"


def write_atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
        temporary = stream.name
    os.replace(temporary, path)


def _manual_source_status(source):
    company = source.get("company")
    careers_url = source.get("careers_url") or source.get("source_url")
    announcement_url = source.get("announcement_url")
    if not isinstance(company, str) or not company.strip():
        raise ValueError("manual source needs company")
    if not isinstance(careers_url, str):
        raise ValueError("manual source needs careers_url")
    for field, url in (("careers_url", careers_url), ("announcement_url", announcement_url)):
        if url is None and field == "announcement_url":
            continue
        parsed = urlparse(url) if isinstance(url, str) else None
        if not parsed or parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError(f"manual {field} must be an HTTPS URL")
    return {
        "company": company,
        "mode": "manual",
        "careers_url": careers_url,
        "announcement_url": announcement_url,
        "source": source.get("source"),
        "evidence_note": source.get("evidence_note"),
        "status": "not_consulted_manual",
        "reason": "manual source is registered for discovery; this collector does not fetch it",
    }


def _valid_source(source):
    company = source.get("company") if isinstance(source, dict) else None
    if not isinstance(company, str) or not company.strip():
        raise ValueError("source needs company")
    if source.get("mode") == "manual":
        return company, None, None
    board_url = source.get("board_url")
    if not isinstance(board_url, str):
        raise ValueError("source needs board_url")
    ats, board = parse_board(board_url)
    return company, board_url, (ats, board)


def collect_sources(sources, timeout, checked_at, *, keywords=(), profile=None, title_only=False):
    result = {"schema_version": 2, "title_only": title_only, "keywords": list(keywords), "profile": profile, "checked_at": checked_at, "sources": [], "jobs": []}
    seen = set()
    for source in sources:
        if isinstance(source, dict) and source.get("mode") == "manual":
            try:
                result["sources"].append(_manual_source_status(source))
            except (ValueError, TypeError, AttributeError) as error:
                result["sources"].append({
                    "company": source.get("company"), "mode": "manual",
                    "status": "error", "error": str(error),
                })
            continue
        company = source.get("company") if isinstance(source, dict) else None
        board_url = source.get("board_url") if isinstance(source, dict) else None
        status = {"company": company, "board_url": board_url, "mode": "ats"}
        try:
            company, board_url, parsed = _valid_source(source)
            ats, board = parsed
            rows = collect_board(ats, board, timeout)
            valid_rows = []
            invalid_count = 0
            unlisted_count = 0
            for raw_row in rows:
                if ats == "ashby" and isinstance(raw_row, dict) and raw_row.get("isListed", True) is False:
                    unlisted_count += 1
                    continue
                try:
                    valid_rows.append(normalize_row(ats, raw_row))
                except (ValueError, TypeError, AttributeError, KeyError) as error:
                    invalid_count += 1
                    if invalid_count <= 3:
                        status.setdefault("record_errors", []).append(str(error))
            if invalid_count and not valid_rows:
                status.update({
                    "ats": ats, "board": board, "status": "error",
                    "count": 0, "valid_count": 0, "invalid_count": invalid_count,
                    "unlisted_count": unlisted_count,
                    "error": "no valid records; payload contained discarded records",
                })
            else:
                status.update({
                    "ats": ats, "board": board,
                    "status": "partial" if invalid_count else "ok",
                    "count": len(valid_rows), "valid_count": len(valid_rows),
                    "invalid_count": invalid_count, "unlisted_count": unlisted_count,
                })
                for row in valid_rows:
                    job_id = row.get("id") or row.get("official_url")
                    key = f"{ats}:{board}:{job_id}"
                    if key in seen:
                        continue
                    seen.add(key)
                    row.update({
                        "key": key, "company": company, "ats": ats, "board": board,
                        "source_board_url": board_url, "checked_at": checked_at,
                    })
                    if profile == "react-native":
                        triage, confidence, reason = classify_job(row.get("title"), row.get("description"))
                        row["rn_candidate"] = bool(
                            re.search(r"react[ -]native|\bexpo\b", (row.get("title") or "") + " " + (row.get("description") or ""), re.I)
                        )
                    else:
                        triage = keyword_signal(row.get("title"), row.get("description"), keywords, title_only)
                        confidence = None
                        reason = {"unfiltered": "no search filter", "title_match": "matched title",
                                  "description_match": "matched description",
                                  "no_match": "no requested keyword found"}[triage]
                    row["triage_level"] = triage
                    row["triage_confidence"] = confidence
                    row["triage_reason"] = reason
                    result["jobs"].append(row)
        except (HTTPError, URLError, TimeoutError, ValueError, json.JSONDecodeError, TypeError, AttributeError) as error:
            status.update({"status": "error", "count": 0, "error": str(error)})
        result["sources"].append(status)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", required=True, type=Path, help="JSON array of ATS and manual source entries")
    parser.add_argument("--output", required=True, type=Path, help="normalized JSON snapshot")
    parser.add_argument("--timeout", type=int, default=20)
    add_search_options(parser)
    args = parser.parse_args()
    if args.title_only and not args.keyword:
        parser.error("--title-only requires --keyword")
    sources = json.loads(args.sources.read_text(encoding="utf-8"))
    if not isinstance(sources, list):
        parser.error("sources must be a JSON array")
    checked_at = datetime.now(timezone.utc).isoformat()
    result = collect_sources(sources, args.timeout, checked_at, keywords=args.keyword, profile=args.profile, title_only=args.title_only)
    write_atomic(args.output, result)
    source_counts = {name: sum(source.get("status") == name for source in result["sources"])
                     for name in ("ok", "partial", "error", "not_consulted_manual")}
    print(json.dumps({
        "output": str(args.output), "sources": source_counts, "jobs": len(result["jobs"]),
        "sources_ok": source_counts["ok"], "sources_error": source_counts["error"],
        "keyword_matches": sum(job["triage_level"] in {"title_match", "description_match"}
                               for job in result["jobs"]),
        **({
            "rn_candidates": sum(job["rn_candidate"] for job in result["jobs"]),
            "react_native_triage": sum(job["triage_level"] == "react_native" for job in result["jobs"]),
            "mobile_adjacent": sum(job["triage_level"] == "mobile_adjacent" for job in result["jobs"]),
        } if args.profile == "react-native" else {}),
    }, ensure_ascii=False))
    ats_source_count = sum(source.get("mode") == "ats" for source in result["sources"])
    if source_counts["ok"] + source_counts["partial"] == 0 and (
        ats_source_count or source_counts["error"] or source_counts["not_consulted_manual"] == 0
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
