# Job Hunt Engine

[Português](README.pt-BR.md) · Python 3.11+ · [CI](https://github.com/marcusviniciusf/job-hunt-engine/actions) · [Apache-2.0](LICENSE)

Collect public job listings, search across professions by title or description, and keep a private history of postings you reviewed. Runs locally with the Python standard library.

> Want to search by chatting with an agent? Use [Career Agent Skills](https://github.com/marcusviniciusf/career-agent-skills) independently. This repository is for batch collection and reconciliation.

## Try a conflicting job posting

A listing is active on the board but the application form is closed. Try both observations from [the fictional example](examples/review.json). After cloning, this demo runs offline.

```sh
git clone https://github.com/marcusviniciusf/job-hunt-engine.git
cd job-hunt-engine
python3 scripts/review_jobs.py --input examples/review.json --history work/demo.json
```

```json
{"example.org/jobs/42": "baseline"}
```

Open `work/demo.json`. The URL appears once, with `status: pending` and both sources in `conflicting_reports`. Repeat the last command to see `repeated`. These labels describe changes in your history, not publication dates.

## Choose a focus

The default covers all professions. Run either example from the project directory. The first runs offline with a fictional manual catalog. The second queries live feeds.

```sh
python3 scripts/collect_ats.py --sources examples/sources.json --keyword "analista financeiro" --keyword "financial analyst" --output work/finance.json
python3 scripts/discover_public.py --keyword "product designer" --title-only --output work/design.json
```

- Add `--title-only` to restrict keyword matches to titles and avoid incidental mentions.
- Repeat `--keyword` for alternative phrases in the title or description. Matching does not translate terms. ATS snapshots keep every posting and label matches via `triage_level`. Public feeds return matching leads only.
- For the previous mobile triage, use `--profile react-native` instead of keywords. Fields such as `rn_candidate` are available in that profile.
- Check location and work arrangements on the actual posting. Use `eligible` in reviews and separate history files per market. Legacy `br` input still works for Brazil. Public feeds focus on remote work. Register employer boards for on-site searches.

## From sources to a reviewed history

**1. Choose employer boards**

The [sample catalog](examples/sources.json) contains one fictional manual source. The first command below runs offline and reports `not_consulted_manual`. For real data, create `work/sources.json` using [the ATS guide](docs/ats.md), then replace the input path. Supported boards include Ashby, Greenhouse and Lever.

```sh
python3 scripts/collect_ats.py --sources examples/sources.json --output work/snapshot.json
```

**2. Discover leads on public feeds**

This optional command needs internet access. It queries Jobicy, Remote OK, We Work Remotely, Remotive and Remotar. See [coverage and limits](docs/discovery.md). LinkedIn and X require separate research.

```sh
python3 scripts/discover_public.py --output work/discovery.json
```

**3. Verify and reconcile**

Check the posting, geography and requirements on the employer’s site. Create `work/review.json` with one observation per source using the [review format](docs/monitoring.md). Raw snapshots and leads cannot be passed directly to this step.

```sh
python3 scripts/review_jobs.py --input work/review.json --history work/history.json
```

Keep the history file between runs. A failed request cannot prove a vacancy closed. Review current evidence before acting. Keep private inputs under `work/`. No scheduled jobs, notifications or applications are created.

## Offline checks

```sh
python3 -B -m unittest discover -s tests
python3 -B examples/check.py
```

Extracted from [Career Agent Skills](https://github.com/marcusviniciusf/career-agent-skills/tree/7136ed81b46c1f08a80a3215a3060e47d30db722/skills/br-rn-job-hunt) · [Contributing](AGENTS.md)
