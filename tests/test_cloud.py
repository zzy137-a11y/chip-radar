import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import cloud
from src import tracker

class CloudTest(unittest.TestCase):
    def test_update_persistence_and_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name in ('config','data','web'):(root/name).mkdir()
            (root/'config/config.json').write_text(json.dumps({'sources':[{'name':'测试公司','url':'https://example.com/job/123','kind':'官网'}], 'search_queries':[], 'max_detail_pages_per_run':5}),encoding='utf-8')
            (root/'web/template.html').write_text((cloud.ROOT/'web/template.html').read_text(encoding='utf-8'),encoding='utf-8')
            (root/'web/audit.html').write_text('audit',encoding='utf8')
            (root/'data/seed.json').write_text('[]',encoding='utf-8')
            page='<script type="application/ld+json">{"@type":"JobPosting","title":"RTL Design Intern","employmentType":"INTERN","hiringOrganization":{"name":"测试公司"},"jobLocation":{"address":{"addressLocality":"Shenzhen"}},"datePosted":"2025-12-10"}</script>'
            with patch.object(tracker,'ROOT',root), patch.object(cloud,'ROOT',root), patch.object(tracker,'api_discover',return_value=[]), patch.object(tracker,'fetch',return_value=page):
                self.assertTrue(tracker.update()); cloud.build()
                self.assertEqual((root/'site/audit.html').read_text('utf8'),'audit')
                self.assertEqual(tracker.read('data/state.json',{})['new_count'],1)
                self.assertTrue((root/'site/index.html').exists()); self.assertEqual(len(json.loads((root/'site/jobs.json').read_text(encoding='utf-8'))['jobs']),1)
                self.assertTrue(tracker.update()); self.assertEqual(tracker.read('data/state.json',{})['new_count'],0)
                with patch.object(tracker,'fetch',side_effect=RuntimeError('blocked')):
                    self.assertFalse(tracker.update()); state=tracker.read('data/state.json',{}); self.assertEqual(len(state['jobs']),1); self.assertTrue(state['last_success']); self.assertEqual(state['report'][0]['outcome'],'error')
    def test_nonpublic_urls_rejected(self):
        for url in ['file:///etc/passwd','http://127.0.0.1/','http://169.254.169.254/','http://example.com:8080/']:
            with self.assertRaises(ValueError): tracker.public_url(url)
    def test_official_date_priority(self):
        a=tracker.job('测试公司','RTL实习生','深圳','2025-01-01','','https://example.com/a','官网 · 测试公司','https://example.com/a')
        b=tracker.job('测试公司','RTL实习生','深圳','2025-02-01','','https://example.org/b','平台')
        self.assertEqual(tracker.merge([a],[b])[0]['published'],'2025-01-01')

if __name__=='__main__': unittest.main()
