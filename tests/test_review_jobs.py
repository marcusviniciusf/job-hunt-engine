import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from review_jobs import merge, key


class ReviewTests(unittest.TestCase):
    def test_merge_and_recheck(self):
        record = dict(company='Test', title='Mobile', source='Portal', status='active',
                      url='https://jobs.ashbyhq.com/test/123', br='yes', fit='rn', evidence='Brazil')
        history = {}
        mirror = dict(record, url=record['url']+'/application?src=x', source='Codex')
        self.assertEqual(list(merge(history,[record, mirror],'1').values()), ['baseline'])
        self.assertEqual(list(merge(history,[record],'2').values()), ['repeated'])
        merge(history,[dict(record,status='pending',evidence='timeout')],'3')
        job = history[key(record['url'])]
        self.assertEqual(job['status'],'active')
        self.assertEqual(job['last_check'],'pending')
        self.assertEqual(job['verified_at'],'2')
        self.assertEqual(job['sources'],['Codex','Portal'])
        self.assertEqual(list(merge(history,[dict(record,status='closed')],'4').values()), ['changed'])
        self.assertEqual(history[key(record['url'])]['status'],'closed')

    def test_ids(self):
        self.assertNotEqual(key('https://example.org/jobs?id=1'),key('https://example.org/jobs?id=2'))
        self.assertEqual(key('https://abc.inhire.app/vagas/123/slug'),key('https://abc.inhire.app/vagas/123'))

    def test_conflicts_are_pending_in_both_orders(self):
        active = dict(company='Example', title='Mobile', source='Board', status='active',
                      url='https://example.org/jobs/1', br='yes', fit='core', evidence='Brazil')
        for field, value in [('status', 'closed'), ('br', 'no'), ('fit', 'adjacent')]:
            other = dict(active, source='Page', **{field: value})
            left, right = {}, {}
            merge(left, [active, other], '1')
            merge(right, [other, active], '1')
            self.assertEqual(left, right)
            uid = key(active['url'])
            self.assertEqual(left[uid]['status'], 'pending')
            self.assertNotIn('verified_at', left[uid])
            self.assertEqual(len(left[uid]['conflicting_reports']), 2)
            merge(left, [active], '2')
            self.assertNotIn('conflicting_reports', left[uid])
            self.assertEqual(left[uid]['status'], 'active')

    def test_mirror_and_historical_verification(self):
        a = dict(company='Example', title='Mobile', source='Board', status='active',
                 url='https://example.org/jobs/1', br='yes', fit='core', evidence='Brazil')
        b = dict(a, source='Page', url='https://example.org/jobs/2', alias=a['url'], status='closed')
        for batch in ([a, b], [b, a]):
            h = {}
            merge(h, [a], '1')
            merge(h, batch, '2')
            self.assertEqual(list(h), [key(b['url'])])
            job = h[key(b['url'])]
            self.assertEqual(job['verified_at'], '1')
            self.assertEqual(job['last_check'], 'pending')
            self.assertEqual(job['status'], 'pending')

    def test_failed_check_does_not_override_current_confirmation(self):
        a = dict(company='Example', title='Mobile', source='Board', status='active',
                 url='https://example.org/jobs/1', br='yes', fit='core', evidence='Brazil')
        b = dict(a, source='Mirror', status='pending')
        for batch in ([a, b], [b, a]):
            h = {}
            merge(h, batch, '1')
            self.assertEqual(h[key(a['url'])]['last_check'], 'active')
