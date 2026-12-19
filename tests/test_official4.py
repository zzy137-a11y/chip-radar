import unittest
from src.collectors import employers as e
from src import tracker as t
from unittest.mock import patch


class Official4(unittest.TestCase):
    def test_deep_links_are_scoped(self):
        base='https://app.mokahr.com/campus-recruitment/abc/1'
        link=base+'#/job/abcd'
        cards=[(link,'急\n芯片设计实习生\n分享'),(base+'#/job/other','IC设计工程师\n实习生招聘允许投递'),
               (link.replace('/abc/','/def/'),'芯片设计实习生')]
        self.assertEqual(list(e.anchors(base+'#/jobs',cards,t.category)),[link])

    def test_moka_header(self):
        link='https://app.mokahr.com/campus-recruitment/abc/1#/job/abcd'
        text='首页\nFPGA开发工程师（实习生）\n分享\n本科|江苏·南京市\n发布于 2026-03-06\n职位描述\n深圳总部'
        self.assertEqual(e.detail(link,text)[1: ],('江苏·南京市','2026-03-06'))
        self.assertFalse(e.detail(link,text.replace('（实习生）','')))
        with patch.dict(t.os.environ,RADAR_BROWSER='chrome'),patch.object(t,'allowed',return_value=True),patch.object(e,'render',return_value=(text,[])):
            self.assertEqual(t.collect(link,'官网 · 甲公司',False),([],[]))

    def test_beisen_location(self):
        u='https://longsys.zhiye.com/intern/jobs'
        text='RTL设计实习生\n实习生招聘\n实习\n上海市\n技术类\n2026-07-03 发布\n深圳总部'
        self.assertEqual(list(e.listings(u,text,[])),[('RTL设计实习生','上海市','2026-07-03')])

    def test_review(self):
        self.assertFalse(t.category('AI 芯片方向 · 技术文档与项目支持实习生',''))
        self.assertFalse(t.category('系统验证实习生','车载sensor FT配置'))
        self.assertEqual(t.category('ESL建模（AI芯片）实习生',''),'相关方向')
        self.assertEqual(t.category('IC开发工程师（实习生）','RTL代码设计'),'相关方向')
