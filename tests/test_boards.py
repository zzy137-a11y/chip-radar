import unittest
from unittest.mock import patch
from src.collectors import boards
from src import tracker as t


class Boards(unittest.TestCase):
    def test_projects(self):
        root='https://app.mokahr.com/a#/jobs?project=123'
        self.assertEqual(boards.scope(root),boards.scope(root.replace('project','project%5B0%5D')+'&page=2&pageSize=30'))
        self.assertNotEqual(boards.scope(root),boards.scope(root+'4'))
        self.assertNotEqual(boards.scope(root),boards.scope(root.split('?')[0]))

    def test_counts(self):
        self.assertEqual(boards.total('全部职位（共 49 个）'),49)
        self.assertEqual(boards.total('开启新的工作（188）'),188)
        self.assertEqual(boards.total('暂无匹配职位'),0)
        self.assertIsNone(boards.total('登录后查看'))

    def test_workday(self):
        root='https://company.wd1.myworkdayjobs.com/Careers'
        u=root+'/job/Shanghai/CPU-Intern_101'
        index='<loc>'+root+'/jobs1.xml</loc><loc>https://other.com/jobs.xml</loc>'
        feed={root+'/siteMap.xml':index,root+'/jobs1.xml':''.join('<loc>'+x+'</loc>' for x in (u,u,u.replace('Intern','Internal'),u.replace('Shanghai','Xian')))}
        self.assertEqual(boards.workday(root,feed.__getitem__,t.CITY),[u])

    def test_huawei(self):
        row=dict(jobName='数字IC设计',workArea='深圳',recruitmentType='INTERN',advertisementId='123')
        rows=list(boards.huawei_rows([row,row,dict(row,advertisementId='456',recruitmentType='FULL_TIME'),dict(row,advertisementId='x&y')]))
        self.assertEqual(len(rows),1)
        self.assertTrue(rows[0][2].endswith('=123'))

    def test_feishu(self):
        u='https://c.jobs.feishu.cn/campus/position/123/detail'
        with patch.dict(t.os.environ,RADAR_BROWSER='chrome'),patch.object(t,'allowed',return_value=True),patch.object(t.employers,'render',return_value=('RTL设计工程师\n上海校招实习芯片类\n职位描述',[])):
            rows,_=t.collect(u,'官网 · 测试',False)
            self.assertEqual((rows[0]['location'],rows[0]['status']),('上海','待核实'))

    def test_avoid_recommended(self):
        text='全部职位（共 0 个）\n热招职位\nRTL工程师\n校园招聘\n实习\n深圳'
        self.assertFalse(list(t.employers.listings('https://chipsea.zhiye.com/intern/jobs',text,[])))
