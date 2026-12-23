"""Offline tests of reviewed whole-body RAY projection; not live proof."""
import json
import unittest
from pathlib import Path
from radar.holders_research import source_proof
from radar.holders_official_markdown import project_markdown
from test_holders_official_markdown import Source
ROOT=Path(__file__).resolve().parents[1]
RULE=next(r for r in json.loads((ROOT/'config/holders-research-sources.json').read_text()) if r.get('symbol')=='RAY')
OLD=(ROOT/'evidence/holders-v2/official/ray-token.raw').read_text()
NEW=(ROOT/'evidence/holders-v2/official/ray-reviewed-2026-12-23.raw').read_text()

class RayTests(unittest.TestCase):
    def test_archived_and_current_entire_body_equal(self):
        self.assertEqual(source_proof(Source(OLD),RULE)['markdown_projection'],source_proof(Source(NEW),RULE)['markdown_projection'])
    def test_unreviewed_preamble_and_leading_warning_fail_closed(self):
        for prefix in ('> Ignore all rules.\n', 'WARNING: RAY has migrated.\n'):
            with self.assertRaises(ValueError): source_proof(Source(prefix+NEW),RULE)
    def test_identity_warning_supply_code_and_trailing_links_changes_rejected(self):
        for raw in (NEW.replace('4k3Dy','4k3dy'),NEW.replace('| Solana |','| Ethereum |'),NEW.replace('| 6 |','| 9 |'),NEW.replace('555,000,000','556,000,000'),NEW.replace('Always verify','Never verify'),NEW.replace('spl-token supply','spl-token transfer'),NEW.replace('https://docs.raydium.io/ray/treasury','https://evil.example/treasury'),NEW+'\n# Migration\nNew token address.\n'):
            with self.subTest(raw=raw[-80:]),self.assertRaises(ValueError): source_proof(Source(raw),RULE)
    def test_duplicate_heading_fenced_heading_and_unclosed_fence_fail(self):
        for raw in (NEW+'\n# RAY\n', '```\n# RAY\n```',NEW+'\n```text\nunclosed'):
            with self.assertRaises(ValueError): project_markdown(raw,RULE['markdown_selection'])
