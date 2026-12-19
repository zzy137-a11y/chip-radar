import unittest
from src.collectors import platforms
from src import tracker as t


class PlatformTests(unittest.TestCase):
    def test_search_coverage(self):
        cfg=t.read('config/config.json',{})
        words=cfg['keywords']
        self.assertGreaterEqual(len(words),80)
        self.assertEqual(len(set(words)),len(words))
        for s in cfg['sources']:
            if 'search' in s:
                self.assertEqual(len({list(platforms.queries(s,words,d))[1][0] for d in range(len(words))}),len(words))

    def test_shixiseng(self):
        page=t.Page('<title>数字芯片设计工程师实习招聘-甲公司实习生招聘-实习僧</title><p>2026-01-08 刷新</p><p>150-200/天 深圳 本科 5天／周 实习3个月</p><p>职位描述</p><p>截止日期：2026-12-31</p>')
        j=t.parse_jobs(page,'https://www.shixiseng.com/intern/inn_x','平台')[0]
        self.assertEqual((j['company'],j['published'],j['deadline']),('甲公司','','2026-12-31'))

    def test_liepin_city(self):
        for city in ['上海','深圳','北京']:
            page=t.Page(f'<title>【{city} 数字IC设计工程师（实习生）招聘】-深圳市甲公司{city}招聘信息-猎聘</title><p>90天前更新</p>')
            items=t.parse_jobs(page,'https://www.liepin.com/job/123.shtml','平台')
            self.assertEqual(bool(items),city in ('上海','深圳'))

    def test_boss(self):
        url='https://www.zhipin.com/web/geek/jobs'
        cards=[('/job_detail/xyz.html?ka=test','DDR数字设计实习生'),('/job_detail/abc.html','销售'),('https://unrelated.com/job_detail/123.html','ASIC实习生')]
        links=platforms.links(url,cards,t.category)
        self.assertEqual(links,['https://www.zhipin.com/job_detail/xyz.html'])
        j=t.parse_jobs(t.Page('<title>「深圳 DDR数字设计实习生招聘」-甲公司招聘-BOSS直聘</title>'),links[0],'平台')[0]
        self.assertEqual(j['status'],'待核实')

    def test_roles(self):
        for title in ['数字电路设计工程师','处理器设计工程师','GPUIP 设计工程师','数字集成电路设计工程师','ISP逻辑设计工程师']:
            self.assertEqual(t.category(title,''),'核心设计')
        for title in ['数字验证工程师','芯片DFT设计工程师','SoC数字实现工程师']:
            self.assertEqual(t.category(title,''),'相关方向')
        for title in ['电源硬件','模拟IC设计工程师','电子工程师','产品研发设计']:
            self.assertFalse(t.category(title,''))
