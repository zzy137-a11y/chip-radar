import unittest
from src.analysis import campus
from src.monitoring import depth

URL='https://example.zhiye.com/campus/jobs'
TEXT='全部职位（共 3 个）\n分享列表全部\n数字设计工程师\n校园招聘\n全职\n上海市\n2026-09-01 发布\nRTL设计实习生\n校园招聘\n实习\n深圳市\n数字验证工程师\n校园招聘\n全职\n北京市\n没有更多了'
def sample(**kwargs):
    return dict(dict(name='测试',url=URL,text=TEXT,pages=1,details=[],cards=[],at='2026-12-17'),**kwargs)


class CampusTests(unittest.TestCase):
    def test_types(self):
        rows,info=campus.analyze(sample())
        self.assertEqual(len(rows),1)
        self.assertEqual((rows[0]['location'],rows[0]['published'],rows[0]['status']),('上海市','2026-09-01','待核实'))
        self.assertEqual(info['read'],3)
        self.assertEqual(info['level'],2)
        self.assertFalse(rows[0]['official'])
        self.assertEqual(rows[0]['track'],'graduate')

    def test_no_match_detail(self):
        body='人力资源专员\n校园招聘\n全职\n成都市\n工作职责\n校园活动'
        rows,info=campus.analyze(sample(text='',details=[(URL,body)]))
        self.assertFalse(rows)
        self.assertEqual(info['level'],4)
        self.assertEqual(info['details'],1)

    def test_pagination(self):
        rows,info=campus.analyze(sample(pages=2,text=TEXT.replace('3 个','20 个')))
        self.assertEqual((info['level'],info['total'],info['read']),(3,20,3))

    def test_separation(self):
        for kind in ['实习','社会招聘','校招实习','兼职','2025届校园招聘']:
            self.assertFalse(campus.role('甲',URL,('数字IC设计','上海','',kind)))
        self.assertFalse(campus.role('甲','https://example.com/jobs',('数字IC设计','上海','','全职')))
        self.assertFalse(campus.role('甲',URL,('CPU软件工程师','上海','','校招')))
        self.assertFalse(campus.role('甲',URL,('数字设计','广州','','校招'),'深圳研发部'))

    def test_feishu(self):
        u='https://a.jobs.feishu.cn/campus/position/42/detail'
        fields=campus.detail(u,'登录\n数字芯片设计工程师\n西安、上海校招正式硬件类\n职位描述\nRTL')
        self.assertEqual(fields[:2],('数字芯片设计工程师','西安、上海'))
        self.assertEqual(campus.role('测试',u,fields)['published'],'')
        fields=campus.detail(u,'登录\n数字IC设计实习生\n北京、深圳\n实习\n研发\n职位描述\nRTL')
        self.assertFalse(campus.role('测试',u,fields))

    def test_moka(self):
        u='https://app.mokahr.com/campus-recruitment/test/123#/job/a'
        fields=campus.detail(u,'首页\n数字设计工程师\n分享\n全职|研发|上海市\n发布于 2026-11-08\n职位描述\n逻辑设计')
        self.assertEqual(fields[1:3],('上海市','2026-11-08'))
        self.assertTrue(campus.role('甲',u,fields))
        self.assertFalse(campus.role('甲',u.replace('campus-','social-'),fields))

    def test_distinct_list_jobs(self):
        state=depth.integrate({'jobs':[{'title':'实习生'}]},[sample(text=TEXT.replace('北京市','深圳市'))])
        self.assertEqual(len(state['graduates']),2)
        self.assertEqual(len({x['id'] for x in state['graduates']}),2)
        self.assertEqual(len(state['jobs']),1)
        depth.integrate(state,[sample(text='',error='访问受限',pages=0)])
        self.assertEqual(state['graduate_new'],0)
        self.assertEqual(len(state['graduates']),2)
        self.assertTrue(all(x['status']=='待核实' for x in state['graduates']))

    def test_authoritative_detail(self):
        url='https://a.jobs.feishu.cn/campus/position/42/detail'
        d=sample(cards=[(url,'RTL工程师\n深圳校招正式硬件类')],text='',details=[(url,'登录\nRTL工程师\n北京校招正式硬件类\n职位描述\n深圳总部')])
        self.assertFalse(campus.analyze(d)[0])

    def test_scope(self):
        u='https://app.mokahr.com/campus-recruitment/company/123#/jobs'
        other=u.replace('/company/','/other/').replace('/jobs','/job/1')
        self.assertEqual(list(depth.candidates(u,[(other,'RTL')])),[])
