import unittest
from unittest.mock import patch
from src.collectors import employers
from src import tracker as t


class TestPublicSources(unittest.TestCase):
    def test_job_fragment(self):
        link='https://app.mokahr.com/campus-recruitment/a/1#/job/a-b-c'
        self.assertEqual(t.clean_url(link),link)
        self.assertNotIn('#',t.clean_url('https://example.org/test#abc'))

    def test_city_scope(self):
        url='https://chipsea.zhiye.com/intern/jobs'
        text='深圳市\n数字设计实习生\n实习生招聘\n实习\n安徽省·合肥市\n2026-09-21 发布'
        with patch.dict(t.os.environ,RADAR_BROWSER='chrome'),patch.object(t,'allowed',return_value=True),patch.object(employers,'render',return_value=(text,[])):
            self.assertEqual(t.collect(url,'官网 · 芯海科技',True),([],[]))

    def test_official(self):
        self.assertEqual(employers.detail('https://anker-in.jobs.feishu.cn/a/detail','首页\n全定制存算电路实习生\n深圳、上海校招实习智能制造\n职位描述'),('全定制存算电路实习生','深圳、上海',''))
        self.assertEqual(employers.detail('https://app.mokahr.com/a#/job/b','FPGA实习生\n分享\n实习|研发\n发布于 2026-09-21\n工作地点\n工作地点\n上海 深圳'),('FPGA实习生','上海 深圳','2026-09-21'))

    def test_team(self):
        text='# 01 IC后端设计实习生\n招聘人数\n2人\n工作地点\n北京/深圳\n岗位职责\n# 02 EDA实习生\n工作地点\n北京'
        with patch.object(t,'fetch',return_value=text):
            jobs,_=t.collect('https://ysyx.oscc.cc/job/team.html','官网 · 一生一芯',True)
            self.assertEqual(len(jobs),1)
            self.assertEqual(jobs[0]['category'],'相关方向')

    def test_nowcoder_public(self):
        text='实习 职位详情页\n数字IC设计\n300元/天\n集成电路IC设计\n深圳/南京\n硕士\n已结束\n甲公司·HR\n岗位职责'
        url='https://www.nowcoder.com/jobs/detail/123'
        self.assertEqual(t.parse_jobs(t.Page(text),url,'牛客')[0]['status'],'已结束')
        self.assertFalse(t.parse_jobs(t.Page(text.replace('实习 职位','校招 职位')),url,'牛客'))

    def test_dates(self):
        j=t.job('甲','数字IC设计','深圳','2025-10-01','','https://jinliqiuzhi.com/jobs/1.html','锦鲤求职')
        o=t.job('甲','数字IC设计','深圳','','','https://example.org/job/1','官网 · 甲','https://example.org/job/1')
        self.assertEqual(t.date_label(t.merge([j],[o])[0]),'锦鲤求职标注日期')

    def test_closure(self):
        url='https://xiaomi.jobs.f.mioffice.cn/internship/position/123/detail'
        with patch.dict(t.os.environ,RADAR_BROWSER='chrome'),patch.object(t,'allowed',return_value=True),patch.object(employers,'render',return_value=('登录\n该职位已下线\n查看工作机会',[])):
            with self.assertRaises(t.OfficialClosure):
                t.collect(url,'官网 · 小米集团',False)
