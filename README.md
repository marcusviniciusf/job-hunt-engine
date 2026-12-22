# ![Job Hunt Engine](docs/header.svg)

<p align="center">
  <strong>English</strong> · <a href="README.pt-BR.md">Português</a> &nbsp; · &nbsp; Python 3.11+ &nbsp; · &nbsp; <a href="LICENSE">Apache 2.0</a>
</p>
<p align="center">
  <a href="#demo">Demo</a> &nbsp; · &nbsp; <a href="#collection">Collection</a> &nbsp; · &nbsp; <a href="#filters">Filters</a> &nbsp; · &nbsp; <a href="#history">History</a> &nbsp; · &nbsp; <a href="#tests">Tests</a>
</p>

**Collect job postings from public sources. Filter by role. Keep a private record of what changed.**

Three local commands use the Python standard library. Start with one employer, explore public feeds or bring listings you already checked. Each command writes JSON you can inspect.

| I have | Run | I get |
|---|---|---|
| Employer career pages | [`collect_ats.py`](scripts/collect_ats.py) | A snapshot of supported boards with match labels |
| A role or keyword | [`discover_public.py`](scripts/discover_public.py) | Unverified leads from public feeds |
| Reviewed postings | [`review_jobs.py`](scripts/review_jobs.py) | One history entry per job and a change report |

> Prefer working in chat? [Career Agent Skills](https://github.com/marcusviniciusf/career-agent-skills) works independently without Python.

## Demo

**One opening, two conflicting sources.** The employer lists a financial analyst role in Lisbon. The application form says it closed. Try the [fictional input](examples/review.json) with Git and Python 3.11+. After the download, the demo runs offline.

```sh
git clone https://github.com/marcusviniciusf/job-hunt-engine.git
cd job-hunt-engine
python3 scripts/review_jobs.py \
  --input examples/review.json \
  --history work/demo.json
```

**First run with a fresh history**

```json
{
  "example.org/jobs/42": "baseline"
}
```

The terminal reports **what changed**. Open `work/demo.json` to see **the job status**. The record is `pending` and preserves both observations in `conflicting_reports`. Repeat the last command with the same file to see `repeated`.

## Collection

Choose either route below. Both produce candidates for review. Run commands from the repository root.

### A · Search public feeds

This search uses the internet. It looks for either title across Jobicy, Remote OK, We Work Remotely, Remotive and Remotar.

```sh
python3 scripts/discover_public.py \
  --keyword "product designer" \
  --keyword "UX designer" \
  --title-only \
  --output work/design.json
```

Inspect `leads` for matches and `sources` for coverage. These feeds favor remote jobs. A partial result or a blocked source leaves gaps. LinkedIn and X require separate research. [Source limits](docs/discovery.md).

### B · Follow specific employers

Use Ashby, Greenhouse or Lever for employers you already know. First, try the offline [sample catalog](examples/sources.json). Its single manual entry produces `not_consulted_manual`, which means no request was made.

```sh
python3 scripts/collect_ats.py \
  --sources examples/sources.json \
  --keyword "financial analyst" \
  --keyword "analista financeiro" \
  --output work/finance.json
```

<details>
<summary><strong>Connect a real employer board</strong></summary>

Open the careers page on the employer’s website. Follow its link to a supported hiring platform (ATS). Save a JSON array like this as `work/sources.json`. Replace the example name and URL with the employer and the actual board URL.

```json
[
  {
    "company": "Example Labs",
    "board_url": "https://jobs.ashbyhq.com/replace-with-board-name"
  }
]
```

Repeat the command above with `--sources work/sources.json`. Use the board URL rather than a link to an individual opening. [Supported formats](docs/ats.md).

</details>

## Filters

| Option | Behavior |
|---|---|
| No filter | Any profession within the sources queried. |
| `--keyword "data analyst"` | Looks for a phrase in the title or description. Repeat for alternatives in other languages. |
| `--title-only` | Requires a keyword. Avoids incidental mentions in the description. |
| `--profile react-native` | Enables specialized mobile triage and the legacy `rn_candidate` field on ATS results. Use instead of keyword options. |

> [!IMPORTANT]
> With keywords, **employer boards** keep all valid postings and mark `triage_level` as `title_match`, `description_match` or `no_match`. **Public feeds** return only matching leads. Neither result establishes hiring eligibility.

## History

1. Open the official posting and application page. Check the status, hiring region and role requirements.
2. Create `work/review.json` using the [review example](examples/review.json). Record one observation per source, with the same URL for the same opening. Raw collector output needs this review step.
3. Reuse one history file per role and market. Keep the demo file separate.

```sh
python3 scripts/review_jobs.py \
  --input work/review.json \
  --history work/history.json
```

| Change | Meaning |
|---|---|
| `baseline` | First batch in an empty history. |
| `new` | First appearance in an existing history. The posting may be older. |
| `changed` | Status, eligibility, fit, terms or the latest check outcome changed. |
| `repeated` | No change to those tracked fields. |

Use `eligible` for the target market. Older Brazilian records using `br` still work. A failed check does not prove closure. Check `last_check` and the verification date before relying on an older status. [Review guide](docs/monitoring.md).

Keep private files in `work/`. Respect provider limits. Scheduling, notifications and applications remain under your control.

## Tests

Both checks run offline with synthetic data.

```sh
python3 -B -m unittest discover -s tests
python3 -B examples/check.py
```

---

[Original code](https://github.com/marcusviniciusf/career-agent-skills/tree/7136ed81b46c1f08a80a3215a3060e47d30db722/skills/br-rn-job-hunt) · [Credits](NOTICE) · [Contributing](AGENTS.md) · [CI](https://github.com/marcusviniciusf/job-hunt-engine/actions)
