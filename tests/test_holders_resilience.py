import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from radar.holders_http import fetch
from radar.holders_transaction import commit, locked
from radar.holders_advance import advance
from test_holders_preview import NOW, doc, old, row


class HttpTests(unittest.TestCase):
    def test_retry_after(self):
        sleeps=[]
        with patch('urllib.request.urlopen'):
            replies=iter([HTTPError('url',429,'limited',{'Retry-After':'3'},None), io.BytesIO(b'{"ok":1}')])
            def opener(*a,**k):
                value=next(replies)
                if isinstance(value,Exception): raise value
                return value
            self.assertEqual(fetch('https://example.org',opener=opener,sleep=sleeps.append),{'ok':1})
        self.assertEqual(sleeps,[3])
    def test_exhausted_retry_never_returns_zero(self):
        calls=[]
        def opener(*a,**k):
            calls.append(1)
            raise URLError('offline')
        with self.assertRaises(URLError): fetch('https://example.org',opener=opener,sleep=lambda n:None)
        self.assertEqual(len(calls),3)
    def test_long_rate_limit_fails_without_retry(self):
        def opener(*a,**k): raise HTTPError('url',429,'limited',{'Retry-After':'3600'},None)
        with self.assertRaises(HTTPError):
            fetch('https://example.org',opener=opener,sleep=lambda n:self.fail('Too early retry'))
    def test_bad_json_not_retried(self):
        with self.assertRaises(ValueError):
            fetch('https://example.org',opener=lambda *a,**k:io.BytesIO(b'bad'),sleep=lambda n:self.fail('retry'))


class RecoveryTests(unittest.TestCase):
    def test_every_write_boundary_restarts_idempotently(self):
        from radar import holders_transaction as tx
        original=tx.save
        for fail_at in range(1,6):
            with self.subTest(fail_at=fail_at), tempfile.TemporaryDirectory() as temp:
                directory=Path(temp)
                original(directory/'holders-current.json',old([row()]))
                original(directory/'holders-preview.json',{'version':1,'last_day':None,'events':{}})
                incoming=doc(rows=[row(a=20000,b=10000)])
                calls=[]
                def fail(path,data):
                    calls.append(path)
                    if len(calls)==fail_at: raise OSError('simulated power loss')
                    original(path,data)
                with patch.object(tx,'save',side_effect=fail):
                    with self.assertRaises(OSError): advance(incoming,directory,NOW)
                advance(incoming,directory,NOW)
                state=(directory/'holders-preview.json').read_bytes()
                self.assertEqual(len(json.loads(state)['events']),1)
                advance(incoming,directory,NOW)
                self.assertEqual(state,(directory/'holders-preview.json').read_bytes())
                self.assertFalse((directory/tx.JOURNAL).exists())
    def test_corrupt_checkpoint_rejected_on_same_day(self):
        with tempfile.TemporaryDirectory() as temp:
            directory=Path(temp)
            incoming=doc(rows=[row()])
            (directory/'holders-current.json').write_text(json.dumps(incoming))
            (directory/'holders-preview.json').write_text(json.dumps({'version':1,'last_day':'2026-11-20','events':{}}))
            with self.assertRaisesRegex(ValueError,'Inconsistent'): advance(incoming,directory,NOW)
    def test_journal_cannot_write_arbitrary_files(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError): commit(Path(temp),{'../escape':{}})

    def test_independent_processes_serialize_checkpoint(self):
        import subprocess
        import sys
        with tempfile.TemporaryDirectory() as temp:
            directory=Path(temp)
            (directory/'holders-current.json').write_text(json.dumps(old([row()])))
            (directory/'holders-preview.json').write_text(json.dumps({'version':1,'last_day':None,'events':{}}))
            incoming=directory/'incoming.json'
            incoming.write_text(json.dumps(doc(rows=[row(a=20000,b=10000)])))
            code='''import json,sys
from datetime import datetime
from pathlib import Path
from radar.holders_advance import advance
advance(json.loads(Path(sys.argv[1]).read_text()),Path(sys.argv[2]),datetime.fromisoformat(sys.argv[3]))
'''
            processes=[subprocess.Popen([sys.executable,'-c',code,str(incoming),str(directory),NOW.isoformat()],stdout=subprocess.PIPE,stderr=subprocess.PIPE) for _ in range(3)]
            for process in processes:
                stdout,stderr=process.communicate(timeout=15)
                self.assertEqual(process.returncode,0,stderr.decode())
            self.assertEqual(len(json.loads((directory/'holders-preview.json').read_text())['events']),1)
