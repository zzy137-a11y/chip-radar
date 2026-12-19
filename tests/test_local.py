import json
import os
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from scripts import boss_local as b
from src import tracker as t
from scripts.local_feed import public_row, import_jobs


class LocalTests(unittest.TestCase):
    def setUpConnection(self):
        mock=patch.object(b.socket,'create_connection')
        mock.start()
        self.addCleanup(mock.stop)

    def setUp(self):
        self.setUpConnection()
        self.row=t.job('甲公司','数字IC验证实习生','上海','','',b.SEEDS[0],'BOSS直聘')

    def test_allowlist(self):
        row=public_row(dict(self.row,cookie='never',note='hidden'))
        self.assertNotIn('cookie',row)
        self.assertNotIn('note',row)
        for change in [dict(company='微信1234567'),dict(title='销售'),dict(url=b.SEEDS[0]+'?key=private'),
                       dict(url='https://www.zhipin.com/job_detail/lx.html'),dict(status='正在招聘')]:
            self.assertIsNone(public_row(dict(row,**change)))
        self.assertEqual(list(import_jobs([row],t.job))[0]['status'],'待核实')

    def test_distinct_cities(self):
        other=dict(self.row,location='深圳',url=b.SEEDS[1])
        self.assertEqual(len(t.merge([self.row],[other])),2)
        self.assertEqual(t.cities(dict(location='Shenzhen / Shanghai')),{'深圳','上海'})

    def test_map(self):
        base='https://test.wd1.myworkdayjobs.com/Careers'
        good=base+'/job/China-Shanghai/ASIC-Design-Intern---2027_JR123'
        with patch.object(t,'fetch',return_value=''.join('<loc>'+u+'</loc>' for u in [
                good,good.replace('Shanghai','Paris'),good.replace('test.','other.')])):
            self.assertEqual(t.collect(base,'官网 · 测试',True),([],[good]))

    def test_retry(self):
        with TemporaryDirectory() as d, patch.object(b,'HOME',Path(d)), patch.object(b,'collect',return_value=[self.row]) as collect, patch.object(b,'publish',side_effect=RuntimeError('Git push')):
            self.assertEqual(b.run(),1)
            self.assertTrue((Path(d)/'pending.json').exists())
            self.assertFalse((Path(d)/'success.json').exists())
            with patch.object(b,'publish'):
                self.assertEqual(b.run(),0)
                self.assertEqual(b.run(),0)
                self.assertEqual(collect.call_count,2)

    def test_challenge(self):
        with TemporaryDirectory() as d, patch.object(b,'HOME',Path(d)), patch.object(b,'collect',side_effect=b.Restricted('验证')), patch.object(b,'notify'), patch.object(b,'publish') as publish:
            self.assertEqual(b.run(),3)
            publish.assert_not_called()
            self.assertFalse((Path(d)/'success.json').exists())

    @unittest.skipUnless(shutil.which('git'),'git unavailable')
    @patch.dict(os.environ, GIT_CONFIG_COUNT="0")
    def test_isolated_sync(self):
        with TemporaryDirectory() as d, patch.object(b,'HOME',Path(d)):
            root=Path(d)
            repo=root/'upstream'
            (root/'git-path.txt').write_text(shutil.which('git'),encoding='utf8')
            def git(*args):
                return subprocess.check_output(['git','-C',str(repo),*args]).decode('utf8').strip()
            repo.mkdir()
            git('init','-b','main')
            git('-c','user.name=test','-c','user.email=test@example.org','commit','--allow-empty','-m','test')
            git('config','receive.denyCurrentBranch','ignore')
            before=git('rev-parse','HEAD')
            with patch.object(b,'REMOTE',repo.as_uri()):
                b.publish([dict(self.row,cookie='never')])
                b.publish([self.row])
            self.assertEqual(git('rev-parse','HEAD^'),before)
            self.assertEqual(git('ls-tree','--name-only','HEAD'),'boss.json')
            self.assertEqual(json.loads(git('show','HEAD:boss.json')),[public_row(self.row)])


class InstallerLayoutTest(unittest.TestCase):
    def test_installed_entrypoint(self):
        import importlib.util
        import re
        root=Path(__file__).resolve().parents[1]
        script=(root/'scripts/install-boss.ps1').read_text('utf8')
        module=re.search(r"(?m)^\$argsLine = '-m ([\w.]+)'",script)[1]
        self.assertEqual(Path(importlib.util.find_spec(module).origin),root/'scripts/boss_local.py')
