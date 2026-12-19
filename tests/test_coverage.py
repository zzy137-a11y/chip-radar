import unittest
from src.analysis import campus
from tests.test_campus import sample


class Coverage62(unittest.TestCase):
    def test_city_suffix(self):
        for title,place in [('岗位（base成都）','成都'),('验证-武汉/广州/深圳','武汉/广州/深圳'),
                            ('数字设计工程师（上海或成都）','上海或成都'),('上海研发部门',''),
                            ('北京面试（上海部门）','')]:
            self.assertEqual(campus.title_place(title),place)

    def test_mobile_match(self):
        u='https://app.mokahr.com/campus-recruitment/example/12#/job/abc'
        body='数字设计工程师\n分享\n全职\n职位描述\n负责RTL开发'
        m='职位详情\n数字设计工程师\n职位描述\n'+'逻辑开发'*20+'\n职位信息\n工作地点\n湖北·武汉市\n公司信息\n上海市'
        d=sample(text='',cards=[(u,'数字设计工程师\n全职')],details=[(u,body)],mobile=[(u,m)])
        jobs,h=campus.analyze(d)
        self.assertEqual(h['details'],1)
        self.assertEqual(h['examples'][0]['location'],'湖北·武汉市')
        self.assertFalse(jobs)
        for pair in [(u,m.replace('数字设计','软件')), (u+'2',m), (u,m.replace('工作地点','面试地点'))]:
            self.assertEqual(campus.analyze(dict(d,mobile=[pair]))[1]['details'],0)

    def test_inline_date(self):
        title='2027届校招-芯片研发岗'
        body=title+'\n招聘若干人青岛市、上海市\n2026-12-17更新\n工作职责\n方向1：数字设计/数字验证方向-上海\n'+'芯片 RTL 设计'*12
        d=sample(name='歌尔股份',text=title,expanded=['https://example.zhiye.com/campus/jobs',body])
        jobs,h=campus.analyze(d)
        self.assertEqual(h['details'],1)
        self.assertEqual((jobs[0]['location'],jobs[0]['published'],jobs[0]['status']),('上海','','待核实'))
        self.assertEqual(campus.analyze(dict(d,text='另一个职位'))[1]['details'],0)

    def test_untyped(self):
        u='https://app.mokahr.com/campus-recruitment/example/12#/job/abc'
        d=sample(text='',cards=[(u,'数字设计工程师（上海）')],details=[(u,'数字设计工程师（上海）\n分享\n申请职位\n职位描述\n芯片开发')])
        jobs,h=campus.analyze(d)
        self.assertEqual(h['level'],4)
        self.assertFalse(jobs)
