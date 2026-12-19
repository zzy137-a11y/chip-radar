import unittest
from src.monitoring import quality
from src.analysis import directions
from src import tracker as t
from src.collectors import employers


class QualityTests(unittest.TestCase):
    def test_keywords(self):
        for title in ['AXI控制器设计实习生','AI Accelerator Intern','数字逻辑实习生','GPGPU设计实习生','AMBA总线互联实习生','SystemC建模实习生','UVM验证实习生']:
            self.assertTrue(t.category(title,''),title)
        for title in ['前端开发实习','流水线实习','Redis缓存工程师','USB销售','Web前端开发','物流管理实习生','网络安全实习']:
            self.assertFalse(t.category(title,''),title)
        self.assertEqual(t.category('验证实习生','芯片级 UVM 验证平台，RTL调试'),'相关方向')
        self.assertFalse(t.category('设计实习生','网页设计'))
        self.assertIn('PCIe',directions.tags('PCIe IP设计'))
        self.assertFalse(directions.candidate('Advanced Analytics'))

    def test_kunlun(self):
        root='https://kunlunxin1.zhiye.com/custom/'
        link=root+'xiangqing?jobAdId=123'
        label='芯片硬件研发实习生\n硬件研发类 | 北京市,深圳市'
        self.assertEqual(list(employers.anchors(root+'shixisheng',[(link,label)],t.category)),[link])
        header='芯片硬件研发实习生\n硬件研发类 | 实习生招聘 | 北京市,深圳市\n发布时间：2026-05-25\n工作职责:\nRTL设计'
        self.assertEqual(employers.detail(link,header)[1:],('北京市,深圳市','2026-05-25'))
        self.assertFalse(employers.detail(link,header.replace('实习生招聘','社会招聘')))

    def test_partial(self):
        data=quality.measure('https://abc.zhiye.com/intern/jobs',
            '分享列表全部\n芯片硬件实习生\n实习生招聘\n实习\n上海市\n热招职位\n其他',[],13,False)
        self.assertEqual((data['count'],data['level']),(1,2))
        h=quality.check({'count':15},'2026-12-17',data,False)
        self.assertEqual(len(h['alerts']),3)
        h=quality.check(h,'2026-12-18',dict(data,projects=['new']),False)
        self.assertTrue(any('项目' in a for a in h['alerts']))

    def test_errors(self):
        h={}
        for d in [1,1,2,3]:
            h=quality.check(h,str(d),{},True)
        self.assertEqual(h['failures'],3)
        self.assertEqual(quality.check(h,'4',{},False)['failures'],0)

    def test_history(self):
        j=dict(official='https://example.org/job',source='官网 · 企业',company='企业',title='RTL',location='深圳')
        h=quality.history({},[j],set(),'1')
        self.assertEqual(quality.history(h,[],set(),'2'),h)
        h=quality.history(h,[dict(j,location='上海')],set(),'3')
        self.assertEqual(next(iter(h.values()))['event'],'变更')
        h=quality.history(h,[],{j['official']},'4')
        self.assertTrue(next(iter(h.values()))['ended'])

    def test_sources(self):
        sources=[s for s in t.read('config/config.json',{})['sources'] if s['kind']=='官网']
        self.assertGreaterEqual(len(sources),150)
        self.assertEqual(len({s['url'] for s in sources}),len(sources))
        for s in sources:
            self.assertIn(s['level'],range(6))
            self.assertTrue(s['evidence'])
            self.assertNotRegex(s['url'],r'(?i)recommendCode|sessionid|sourceToken|referral_code|shareId')
