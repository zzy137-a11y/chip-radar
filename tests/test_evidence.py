import json
import unittest
from unittest.mock import patch

from src.collectors import bytedance
from src import tracker as t


class EvidenceTest(unittest.TestCase):
    def test_byte_detail(self):
        url='https://jobs.bytedance.com/campus/position/123/detail'
        text='登录\nIP设计实习生（AI芯片）\n北京、深圳\n实习\n研发\n日常实习\n职位 ID：A123\n职位描述\nRTL\n相关职位\n职位已关闭'
        with patch.dict(t.os.environ, RADAR_BROWSER='chrome'), patch.object(t,'allowed',return_value=True), patch.object(bytedance,'render',return_value=text):
            j=t.collect(url,'官网 · 字节跳动',False)[0][0]
            self.assertEqual((j['published'],j['status']),('','待核实'))
            self.assertIn('A123',j['note'])
        self.assertIsNone(bytedance.fields(text.replace('实习\n研发','正式\n研发')))

    def test_time_is_not_publication(self):
        page=t.Page('<p>甲招聘「RTL实习生」，招聘类型：实习，工作地点：深圳。</p><li>截止时间：2026-11-01</li><li>时间：2026-10-10</li>')
        j=t.parse_jobs(page,'https://jinliqiuzhi.com/jobs/1.html','平台')[0]
        self.assertEqual(j['published'],'')
        self.assertEqual(j['deadline'],'2026-11-01')

    def test_separate_jobs(self):
        jobs=[{'@type':'JobPosting','title':'ASIC Intern','url':f'/job/{i}','jobLocation':{'address':{'addressLocality':'Shenzhen'}},'hiringOrganization':{'name':'A'}} for i in range(2)]
        page=t.Page('<script type="application/ld+json">'+json.dumps(jobs)+'</script>职位已关闭')
        found=t.merge([],t.parse_jobs(page,'https://example.com/list','官网 · A'))
        self.assertEqual(len(found),2)
        self.assertTrue(all(j['official']==j['url'] and j['status']=='待核实' for j in found))

    def test_homepage_and_noise(self):
        j=t.job('A','RTL实习生','深圳','','','https://example.com/job/1','平台','https://example.org/')
        self.assertFalse(j['official'])
        for title in ['IP运营实习','GPU Software Intern','CPU固件实习','芯片硅后测试实习']:
            self.assertFalse(t.category(title,'RTL'))
