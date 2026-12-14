"""Offline CI-health failure and repair-queue regressions."""
import copy
import json
import unittest
from datetime import timedelta
from radar.holders_ci_health import observe, parse, CAPTURE, REPO, BRANCH
from radar.holders_research_http import digest, Unavailable
from test_holders_preview import NOW

SHA='a'*40


def empty():
    doc={'version':1,'alerts_enabled':False,'repair_queue':{}}
    return {**doc,'checksum':digest(doc)}


def run(ident=1, conclusion='success', attempt=1, **changes):
    return {'id':ident,'run_attempt':attempt,'head_sha':SHA,'name':CAPTURE,'event':'workflow_dispatch',
            'html_url':f'https://github.com/{REPO}/actions/runs/{ident}',
            'head_branch':BRANCH,'head_repository':{'full_name':REPO},
            'created_at':(NOW-timedelta(minutes=10)).isoformat(),
            'updated_at':(NOW-timedelta(minutes=5)).isoformat(),
            'status':'completed','conclusion':conclusion,**changes}


class FakeClient:
    now=NOW
    def __init__(self,runs=None,error=False,total=None):self.runs=runs or [];self.error=error;self.total=total
    def read(self,url,**kwargs):
        if self.error:raise Unavailable('offline')
        data=kwargs['parse'](json.dumps({'total_count':len(self.runs) if self.total is None else self.total,'workflow_runs':self.runs}))
        return {'data':data,'url':url,'observed_at':NOW.isoformat(),'source_sha256':digest(data)}


class CIHealthTests(unittest.TestCase):
    def test_same_failure_is_queued_once_across_restart(self):
        first=observe(empty(),FakeClient([run(conclusion='failure')]),SHA)
        second=observe(json.loads(json.dumps(first)),FakeClient([run(conclusion='failure')]),SHA)
        self.assertEqual(first['repair_queue'],second['repair_queue'])
        self.assertEqual(len(second['repair_queue']),1)
        self.assertEqual(second['status'],'degraded')
        self.assertEqual(next(iter(second['repair_queue'].values()))['automatic_fix_attempts'],0)

    def test_outage_preserves_history_without_claiming_success(self):
        first=observe(empty(),FakeClient([run()]),SHA)
        result=observe(first,FakeClient(error=True),SHA)
        self.assertEqual(result['runs'],first['runs'])
        self.assertEqual(result['source_status'],'unavailable')
        self.assertEqual(result['status'],'unavailable')

    def test_new_attempt_is_distinct_and_success_is_not_a_root_cause_proof(self):
        first=observe(empty(),FakeClient([run(conclusion='failure')]),SHA)
        second=observe(first,FakeClient([run(attempt=2,updated_at=NOW.isoformat())]),SHA)
        task=next(iter(second['repair_queue'].values()))
        self.assertEqual(task['latest_later_success']['run_attempt'],2)
        self.assertFalse(task['root_cause_fix_verified'])
        third=observe(second,FakeClient([run(conclusion='failure',attempt=3)]),SHA)
        self.assertEqual(len(third['repair_queue']),2)

    def test_main_and_unrelated_or_fork_runs_are_excluded(self):
        rows=[run(head_branch='main'),run(name='Live radar'),run(head_repository={'full_name':'other/repo'})]
        result=observe(empty(),FakeClient(rows),SHA)
        self.assertFalse(result['runs'])
        self.assertFalse(result['repair_queue'])

    def test_missed_scan_and_truncated_history_are_explicit(self):
        result=observe(empty(),FakeClient([run(updated_at=(NOW-timedelta(hours=10)).isoformat())],total=200),SHA)
        self.assertEqual(result['scan_freshness'],'missed_expected_scan')
        self.assertEqual(result['coverage'],'bounded_recent_100_runs')

    def test_schema_unknown_status_timestamp_and_url_are_rejected(self):
        for change in ({'id':True},{'head_sha':'bad'},{'status':'new_unknown'},
                       {'html_url':'https://evil.example'},{'updated_at':None},{'conclusion':None}):
            with self.assertRaises(ValueError):
                parse(json.dumps({'total_count':1,'workflow_runs':[run(**change)]}))

    def test_corrupt_state_never_resets_queue(self):
        doc=empty();doc['repair_queue']['corrupt']={}
        with self.assertRaisesRegex(ValueError,'checksum'):
            observe(doc,FakeClient(),SHA)

    def test_future_observation_is_unavailable_and_cannot_erase_old_success(self):
        previous=observe(empty(),FakeClient([run()]),SHA)
        result=observe(previous,FakeClient([run(updated_at=(NOW+timedelta(hours=1)).isoformat())]),SHA)
        self.assertEqual(result['source_status'],'unavailable')
        self.assertEqual(result['runs'],previous['runs'])
