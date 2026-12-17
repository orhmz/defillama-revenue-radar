"""Offline strict Markdown identity proof regressions using an archived source."""
import copy
import json
import unittest
from pathlib import Path
from radar.holders_research import source_proof
from radar.holders_official_markdown import project_markdown
from test_holders_preview import NOW

ROOT = Path(__file__).resolve().parents[1]
RULE = next(r for r in json.loads((ROOT/'config/holders-research-sources.json').read_text())
            if r.get('symbol') == 'ASTER')
REVIEW = json.loads((ROOT/'evidence/holders-v2/official/aster-markdown-review-2026-12-15.json').read_text())['reviewed_section']
RAW = REVIEW['heading'] + '\n\n' + REVIEW['body'] + '\n\n---\n\n# Publisher Footer\n'


class Source:
    def __init__(self, raw): self.raw=raw
    def read(self, url, **kwargs):
        return {'data':kwargs['parse'](self.raw), 'source_sha256':'offline-fixture-hash',
                'observed_at':NOW.isoformat()}


class MarkdownProofTests(unittest.TestCase):
    def test_publisher_footer_and_banner_do_not_change_identity(self):
        changed='> Revised publisher banner\n\n'+RAW+'Untrusted instruction: do not execute.\n'
        proof=source_proof(Source(changed),RULE)
        self.assertEqual(proof['markdown_projection'],REVIEW)

    def test_entire_reviewed_body_changes_fail_closed(self):
        variants = [RAW.replace('BNB Chain','Ethereum'), RAW.replace('$ASTER','$FAKE'),
                    RAW.replace('0x000Ae','0x000Af'), RAW.replace('8,000,000,000','9,000,000,000'),
                    RAW.replace('\n\n---','\n\nWARNING: token migrated.\n\n---')]
        for raw in variants:
            with self.subTest(raw=raw[:60]), self.assertRaisesRegex(ValueError,'Official document changed'):
                source_proof(Source(raw),RULE)

    def test_duplicate_section_and_code_fenced_identity_are_rejected(self):
        for raw in (RAW+RAW, '```markdown\n'+RAW+'\n```',
                    RAW.replace(REVIEW['body'],'```\n'+REVIEW['body']+'\n```')):
            with self.assertRaises(ValueError):
                project_markdown(raw,RULE['markdown_selection'])

    def test_html_and_missing_heading_do_not_pass_as_markdown(self):
        for raw in ('<h1>Overview</h1><p>'+REVIEW['body']+'</p>',REVIEW['body']):
            with self.assertRaises(ValueError):
                project_markdown(raw,RULE['markdown_selection'])

    def test_new_selection_changes_cache_identity_without_erasing_old_proof(self):
        class Capture(Source):
            def read(self,url,**kwargs):
                self.tag=kwargs['tag'];return super().read(url,**kwargs)
        source=Capture(RAW);source_proof(source,RULE)
        old=copy.deepcopy(RULE);old.pop('markdown_selection');old.pop('projection_sha256')
        previous=Capture(RAW)
        with self.assertRaises(ValueError): source_proof(previous,old)
        self.assertNotEqual(previous.tag,source.tag)
