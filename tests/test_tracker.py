import unittest
from src.tracker import Page, parse_jobs, discover, merge, job, date, category

class TrackerTest(unittest.TestCase):
    def test_aggregator(self):
        p=Page('''<h1>IP设计实习生（AI芯片）</h1><p>字节跳动招聘「IP设计实习生（AI芯片）」，招聘类型：实习，工作地点：北京 / 上海 / 深圳，学历要求：本科及以上。</p><li>发布时间：2026-09-14</li><h2>岗位描述</h2><p>RTL</p><a href="https://jobs.bytedance.com/campus/position/123/detail">去官网手动填写</a>''')
        x=parse_jobs(p,'https://jinliqiuzhi.com/jobs/564087.html','平台')[0]
        self.assertEqual(x['company'],'字节跳动'); self.assertEqual(x['published'],'2026-09-14'); self.assertEqual(x['category'],'核心设计'); self.assertIn('jobs.bytedance.com',x['official'])
    def test_other_city(self):
        p=Page('''<h1>SoC设计实习生</h1><p>墨芯招聘「SoC设计实习生」，招聘类型：实习，工作地点：北京，学历要求：本科。</p><p>公司总部深圳</p>''')
        self.assertEqual(parse_jobs(p,'https://jinliqiuzhi.com/jobs/1.html','平台'),[])
    def test_campus_not_intern(self):
        p=Page('''<h1>数字IC设计工程师</h1><p>公司招聘「数字IC设计工程师」，招聘类型：校招，工作地点：深圳，学历要求：本科。</p><p>接受提前实习</p>''')
        self.assertEqual(parse_jobs(p,'https://jinliqiuzhi.com/jobs/1.html','平台'),[])
    def test_structured(self):
        p=Page('''<script type="application/ld+json">{"@type":"JobPosting","title":"ASIC Design Intern","employmentType":"INTERN","hiringOrganization":{"name":"测试公司"},"jobLocation":{"address":{"addressLocality":"Shenzhen"}},"datePosted":"2026-12-10"}</script>''')
        x=parse_jobs(p,'https://example.com/job/123','官网 · 测试公司')[0]; self.assertEqual(x['published'],'2026-12-10'); self.assertEqual(x['official'],'https://example.com/job/123')
    def test_classification(self):
        self.assertEqual(category('SoC设计实习生',''),'核心设计'); self.assertEqual(category('芯片SDK软件实习生','RTL'),''); self.assertEqual(category('SoC芯片验证实习生',''),'相关方向')
    def test_discovery(self):
        p=Page('<a href="/jobs/123.html">数字IC设计</a><a href="/jobs/999.html">销售</a>')
        self.assertEqual(discover(p,'https://jinliqiuzhi.com/jobs/shenzhen/'),['https://jinliqiuzhi.com/jobs/123.html'])
    def test_merge(self):
        a=job('字节跳动','IP设计实习生（AI芯片）','深圳','2026-09-14','','https://example.com/a','平台'); b=job('字节跳动','IP设计实习生（AI芯片）','深圳','','','https://example.com/b','官网 · 字节','https://example.com/b'); a['first_seen']='2026-12-01'; z=merge([a],[b]); self.assertEqual(len(z),1); self.assertEqual(z[0]['published'],'2026-09-14'); self.assertEqual(z[0]['first_seen'],'2026-12-01')
    def test_date(self):
        self.assertEqual(date('2026年12月5日'),'2026-12-05'); self.assertEqual(date('2026-02-31'),'')

if __name__=='__main__': unittest.main()
