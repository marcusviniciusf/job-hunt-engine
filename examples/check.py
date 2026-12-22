"""Check both CLI entry points with synthetic data in a temporary directory."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[1]
job = root

with TemporaryDirectory() as tmp:
    def run(script, *args):
        result = subprocess.run([sys.executable, '-B', job / 'scripts' / script, *args],
                                cwd=tmp, check=True, capture_output=True, text=True)
        return json.loads(result.stdout)

    stats = run('collect_ats.py', '--sources', job / 'examples/sources.json', '--output', 'snapshot.json')
    assert stats['sources']['not_consulted_manual'] == 1
    for expected in ('baseline', 'repeated'):
        result = run('review_jobs.py', '--input', job / 'examples/review.json')
        assert list(result.values()) == [expected]
    jobs = json.loads((Path(tmp) / 'work/history.json').read_text())
    assert len(jobs) == 1
    record = next(iter(jobs.values()))
    assert record['status'] == 'pending' and len(record['conflicting_reports']) == 2
print('Validated manual source coverage and conflict reconciliation.')
