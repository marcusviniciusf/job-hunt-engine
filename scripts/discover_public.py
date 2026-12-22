#!/usr/bin/env python3
"""Collect job leads from documented public feeds for local research."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from urllib.error import URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from collect_ats import add_search_options, fetch_json, keyword_signal, strip_html, write_atomic


SOURCES = {
    "Jobicy": "https://jobicy.com/api/jobs?count=50",
    "Remote OK": "https://remoteok.com/api",
    "We Work Remotely": "https://weworkremotely.com/remote-jobs.rss",
    "Remotive": "https://remotive.com/api/remote-jobs",
    "Remotar": "https://api.remotar.com.br/jobs",
}

REMOTAR_PAGE_SIZE = 100
REMOTAR_MAX_PAGES = 3

RN = re.compile(r"\breact[\s-]*native\b", re.I)
MOBILE = re.compile(r"\b(mobile|android|ios|flutter|kotlin|swiftui)\b", re.I)
REMOTAR_MOBILE_TITLE = re.compile(r"\b(mobile|android|ios|flutter|swiftui)\b", re.I)


def read_rss(url, timeout):
    req = Request(url, headers={"User-Agent": "job-hunt-engine/2.0"})
    with urlopen(req, timeout=timeout) as response:
        content = response.read(5_000_001)
    if len(content) > 5_000_000:
        raise ValueError("RSS exceeds 5 MB")
    root = ElementTree.fromstring(content)
    if root.tag != "rss" or root.find("channel") is None:
        raise ValueError("unexpected RSS format")
    return [{key: item.findtext(key) for key in ("title", "description", "link", "pubDate", "region", "company")}
            for item in root.findall("./channel/item")]


def read_feed(name, url, timeout):
    if name == "We Work Remotely":
        return read_rss(url, timeout)
    payload = fetch_json(url, timeout)
    if name in {"Jobicy", "Remotive"}:
        payload = payload.get("jobs") if isinstance(payload, dict) else None
    if not isinstance(payload, list):
        raise ValueError("unexpected jobs response")
    return [row for row in payload if not (name == "Remote OK" and isinstance(row, dict) and "legal" in row and not row.get("id"))]


def field(row, *names):
    return next((row[n].strip() for n in names if isinstance(row.get(n), str) and row[n].strip()), "")


def remotar_rows(url, timeout):
    """Read a bounded window and keep successful pages if a later one fails."""
    rows = []
    pages = 0
    total_pages = None
    error = None
    for page in range(1, REMOTAR_MAX_PAGES + 1):
        params = urlencode({"active": "true", "page": page, "limit": REMOTAR_PAGE_SIZE})
        try:
            payload = fetch_json(f"{url}?{params}", timeout)
            if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
                raise ValueError("unexpected Remotar jobs response")
            meta = payload.get("meta")
            if not isinstance(meta, dict) or meta.get("current_page") != page:
                raise ValueError("unexpected Remotar pagination")
        except (URLError, TimeoutError, ValueError) as exc:
            error = str(exc)
            break
        rows.extend(payload["data"])
        pages += 1
        total_pages = meta.get("last_page")
        if not payload["data"] or (isinstance(total_pages, int) and page >= total_pages):
            break
    return rows, {
        "pages_checked": pages,
        "pages_available": total_pages,
        "window_limit": REMOTAR_MAX_PAGES * REMOTAR_PAGE_SIZE,
        **({"error": error} if error else {}),
    }


def remotar_lead(row, *, keywords=(), profile=None, title_only=False):
    if not isinstance(row, dict):
        raise ValueError("job is not an object")
    job_id = str(row.get("id", ""))
    if not re.fullmatch(r"[1-9][0-9]*", job_id):
        raise ValueError("invalid Remotar job ID")
    location = ", ".join(
        field(row[name], "name") for name in ("city", "state", "country")
        if isinstance(row.get(name), dict) and field(row[name], "name")
    )
    company = row.get("company")
    portal_url = f"https://remotar.com.br/job/{job_id}"
    external_url = field(row, "externalLink")
    try:
        parsed = urlsplit(external_url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            external_url = ""
    except ValueError:
        external_url = ""
    lead = as_lead("Remotar", {
        "title": row.get("title"),
        "url": external_url or portal_url,
        "description": " ".join(field(row, key) for key in ("subtitle", "description")),
        "company": (field(company, "name") if isinstance(company, dict) else "")
                   or field(row, "companyDisplayName"),
        "location": location,
        "date": row.get("createdAt"),
    }, keywords=keywords, profile=profile, title_only=title_only)
    if lead and lead["signal"] == "mobile_title" and not REMOTAR_MOBILE_TITLE.search(lead["title"]):
        return None
    if lead:
        lead.update(external_id=job_id, portal_url=portal_url)
    return lead


def as_lead(source, row, *, keywords=(), profile=None, title_only=False):
    if not isinstance(row, dict):
        raise ValueError("job is not an object")
    title = field(row, "jobTitle", "position", "title")
    url = field(row, "url", "link")
    parsed = urlsplit(url)
    if not title or parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("job missing title or HTTPS source URL")
    description = strip_html(field(row, "jobDescription", "description"))
    if profile != "react-native":
        signal = keyword_signal(title, description, keywords, title_only)
        if signal == "no_match":
            return None
    elif RN.search(title + " " + description):
        signal = "react_native_mention"
    elif MOBILE.search(title):
        signal = "mobile_title"
    else:
        return None
    return {
        "source": source, "source_url": url, "title": title,
        "company": field(row, "companyName", "company_name", "company"),
        "location_hint": field(row, "jobGeo", "candidate_required_location", "location", "region"),
        "source_date": field(row, "pubDate", "publication_date", "date"),
        "signal": signal, "status": "unverified",
    }


def discover(timeout, *, keywords=(), profile=None, title_only=False):
    result = {"title_only": title_only, "profile": profile, "keywords": list(keywords), "checked_at": datetime.now(timezone.utc).isoformat(), "sources": [], "leads": []}
    for name, url in SOURCES.items():
        if profile == "react-native":
            url += {"Jobicy": "&tag=react-native", "Remotive": "?category=software-dev"}.get(name, "")
        status = {"source": name, "url": url}
        leads, invalid = {}, 0
        try:
            if name == "Remotar":
                rows, coverage = remotar_rows(url, timeout)
                status.update(coverage)
            else:
                rows = read_feed(name, url, timeout)
            for row in rows:
                try:
                    if name == "Remotar":
                        lead = remotar_lead(row, keywords=keywords, profile=profile, title_only=title_only)
                    else:
                        lead = as_lead(name, row, keywords=keywords, profile=profile, title_only=title_only)
                except ValueError:
                    invalid += 1
                    continue
                if lead:
                    leads[lead["source_url"]] = lead
            if status.get("error"):
                outcome = "partial" if status["pages_checked"] else "error"
            elif invalid:
                outcome = "partial" if invalid < len(rows) else "error"
            else:
                outcome = "ok"
            status.update(status=outcome, rows=len(rows), invalid=invalid, leads=len(leads))
        except (URLError, TimeoutError, ValueError, ElementTree.ParseError) as error:
            status.update(status="error", error=str(error))
        result["sources"].append(status)
        result["leads"].extend(leads.values())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--timeout", type=int, default=10)
    add_search_options(parser)
    args = parser.parse_args()
    if args.title_only and not args.keyword:
        parser.error("--title-only requires --keyword")
    if args.timeout < 1:
        parser.error("--timeout must be positive")
    result = discover(args.timeout, keywords=args.keyword, profile=args.profile, title_only=args.title_only)
    write_atomic(args.output, result)
    print(json.dumps({"sources": result["sources"], "leads": len(result["leads"])}, ensure_ascii=False))
    if not any(row["status"] in {"ok", "partial"} for row in result["sources"]):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
