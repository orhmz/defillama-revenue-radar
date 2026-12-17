import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from test_holders_preview import doc, row, old

class PipelineTests(unittest.TestCase):
    def test_separate_process_checkpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)
            previous,current,report,ledger=[p/n for n in ("previous.json","current.json","report.json","ledger.json")]
            previous.write_text(json.dumps(old([row()])))
            current.write_text(json.dumps(doc(rows=[row(a=20000,b=10000)])))
            cmd=[sys.executable,"-m","radar.holders_replay",str(previous),str(current),"--output",str(report),"--ledger",str(ledger)]
            subprocess.run(cmd,check=True,capture_output=True)
            self.assertEqual(len(json.loads(report.read_text())["preview_events"]),1)
            subprocess.run(cmd+["--require-ledger"],check=True,capture_output=True)
            self.assertEqual(json.loads(report.read_text())["preview_events"],[])
            ledger.unlink()
            result=subprocess.run(cmd+["--require-ledger"],capture_output=True)
            self.assertNotEqual(result.returncode,0)
            self.assertFalse(ledger.exists())
