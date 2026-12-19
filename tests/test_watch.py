import unittest
from src.analysis import campus
from src.monitoring import depth
from src.monitoring import quality
from tests.test_campus import sample


class CoverageTests(unittest.TestCase):
    def test_inovance(self):
        home='https://recruit.inovance.com/#/campus/jobs'
        url=home.split('#')[0]+'#/jobs/019f4696-cc0c-7d5a-8b5c-a4b391d77d4a'
        text='【27校招】FPGA开发工程师\n业务板块\n研发\n工作地点\n上海市\n学历要求\n硕士\n发布时间\n2026-09-01'
        cards=list(depth.candidates(home,[(url,text),(url.replace('inovance','elsewhere'),text)]))
        self.assertEqual(len(cards),1)
        jobs,stats=campus.analyze(sample(name='汇川技术',url=home,text='共 1 个职位',cards=cards+cards,
            details=[(url,'返回职位列表\n'+text+'\n工作职责\nRTL逻辑开发')]))
        self.assertEqual((stats['read'],stats['level']),(1,4))
        self.assertEqual(jobs[0]['official'],url)

    def test_arm(self):
        d=sample(name='Arm',text='2 results found for Intern',cards=[('a','GPU Intern'),('b','Internship')],
            pages=2,details=[('https://careers.arm.com/job/shanghai/xyz','GPU Intern\nJob ID\n123\nDate posted\n09/01/2026\nLocation\nShanghai, China\nCategory\nHardware\nThe Role\nRTL')])
        jobs,h=campus.analyze(d)
        self.assertEqual((h['read'],h['total'],h['level']),(2,2,4))
        self.assertFalse(jobs)

    def test_separate_blocks(self):
        text='校园招聘\n数字IC设计工程师 若干 深圳 2026-09-10\n其他工程师 若干 北京 2026-09-10\n岗位职责\n'+'测试'*40
        rows,h=campus.analyze(sample(name='爱协生',text=text))
        self.assertEqual((len(rows),h['details'],h['read']),(1,1,2))
        self.assertEqual(rows[0]['location'],'深圳')

    def test_monitor(self):
        j=dict(official='https://example.org/job/42',title='RTL',company='甲',source='官网 · 甲',location='深圳')
        state={'jobs':[j]}
        quality.monitor(state,'jobs',[j],set(),'1')
        self.assertFalse(state['watch']['events'])
        quality.monitor(state,'jobs',[],set(),'2')
        self.assertFalse(state['watch']['events'])
        quality.monitor(state,'jobs',[dict(j,location='上海')],set(),'2')
        quality.monitor(state,'jobs',[dict(j,official='https://example.org/job/43')],set(),'2')
        quality.monitor(state,'jobs',[],{j['official']},'2')
        log=state['watch']['evidence']['甲']
        self.assertFalse(quality.proven(log))
        quality.monitor(state,'jobs',[dict(j,official='https://example.org/job/43')],{j['official']},'3')
        self.assertTrue(quality.proven(log))
        self.assertEqual([v['event'] for v in state['watch']['events']],['变更','新增','下架'])

    def test_partial_then_closed(self):
        u='https://a.jobs.feishu.cn/campus/position/42/detail'
        d=sample(text='',cards=[(u,'RTL工程师\n北京、上海、深圳、杭州校招正式硬件类')])
        state=depth.integrate({},[d])
        state['watch']['events'].clear()
        depth.integrate(state,[sample(text='',cards=[(u,'RTL工程师\n北京、上海、深圳等 4 个城市校招正式硬件类')])])
        depth.integrate(state,[sample(text='',error='HTTP 403')])
        self.assertFalse(state['watch']['events'])
        self.assertEqual(state['graduates'][0]['status'],'待核实')
        depth.integrate(state,[sample(text='',closures=[u])])
        self.assertEqual(state['graduates'][0]['status'],'已结束')
        self.assertEqual(state['watch']['events'][0]['event'],'下架')

    def test_channel_gap(self):
        prior={'甲':dict(url='a',read=20,details=3)}
        current={'甲':dict(url='a',level=2,read=6,total=20,details=0,checked='2',error='')}
        quality.audit_channels(current,prior)
        self.assertEqual(len(current['甲']['audit']['alerts']),3)
