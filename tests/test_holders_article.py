"""Offline complete-article identity and migration proof boundaries."""
import html
import json
import unittest
from pathlib import Path
from radar.holders_official_article import project_article
from radar.holders_research import source_proof
from test_holders_preview import NOW

REVIEW=json.loads(Path('evidence/holders-v2/official/aero-article-review.json').read_text())['reviewed_projection']
RULE=next(r for r in json.loads(Path('config/holders-research-sources.json').read_text())
          if r.get('disposition')=='Deprecated or migrated')
RAW='<article><h1>'+html.escape(REVIEW['heading'])+'</h1><p>'+html.escape(REVIEW['text'][len(REVIEW['heading']):].strip())+'</p>'+''.join('<a href="'+html.escape(u,quote=True)+'"></a>' for u in REVIEW['links'])+'</article>'
class Source:
    def __init__(self,raw):self.raw=raw
    def read(self,url,**kw):return {'data':kw['parse'](self.raw),'source_sha256':'offline-fixture','observed_at':NOW.isoformat()}

class ArticleTests(unittest.TestCase):
    def test_complete_reviewed_article_matches(self):
        self.assertEqual(source_proof(Source(RAW),RULE)['article_projection'],REVIEW)
    def test_site_chrome_script_and_style_do_not_change_article(self):
        raw='<nav>new menu</nav><script>untrusted data</script>'+RAW.replace('<article>','<article class="new"><style>.x{color:red}</style>')+'<footer>new footer</footer>'
        self.assertEqual(project_article(raw,RULE['article_selection']),REVIEW)
    def test_migration_ratio_and_launch_date_changes_block(self):
        for before,after in [('0.044','0.045'),('2026-10-22','2026-10-23')]:
            self.assertIn(before,RAW)
            with self.assertRaises(ValueError):source_proof(Source(RAW.replace(before,after)),RULE)
    def test_new_warning_and_removed_content_block(self):
        for raw in [RAW.replace('</article>','WARNING: migration paused.</article>'),RAW.replace('Conversion rates','')]:
            with self.assertRaises(ValueError):source_proof(Source(raw),RULE)
    def test_retargeted_links_block_even_if_visible_text_unchanged(self):
        raw=RAW.replace(html.escape(REVIEW['links'][0],quote=True),'https://unreviewed.example',1)
        with self.assertRaises(ValueError):source_proof(Source(raw),RULE)
    def test_duplicate_missing_nested_and_unclosed_articles_block(self):
        for raw in (RAW+RAW,RAW.replace('article','section'),RAW.replace('</article>',''),'<article>'+RAW+'</article>'):
            with self.assertRaises(ValueError):project_article(raw,RULE['article_selection'])
    def test_wrong_duplicate_and_missing_heading_block(self):
        for raw in (RAW.replace(REVIEW['heading'],'Different page',1),RAW.replace('</article>','<h1>Other</h1></article>'),RAW.replace('<h1>','<p>').replace('</h1>','</p>')):
            with self.assertRaises(ValueError):project_article(raw,RULE['article_selection'])
    def test_duplicate_link_attributes_are_ambiguous(self):
        raw=RAW.replace('<a href=','<a href="https://unreviewed.example" href=',1)
        with self.assertRaises(ValueError):project_article(raw,RULE['article_selection'])
