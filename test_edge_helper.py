"""Offline Edge integration. Run explicitly with Python and Playwright on Windows."""
import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).parent / 'edge-helper'


class ManifestTests(unittest.TestCase):
    def test_permissions(self):
        manifest=json.loads((ROOT/'manifest.json').read_text('utf8'))
        self.assertEqual(set(manifest['permissions']), {'activeTab','scripting','storage'})
        for field in ['host_permissions','content_scripts','background']:
            self.assertNotIn(field,manifest)
        for page in (manifest['action']['default_popup'],manifest['options_page']):
            self.assertTrue((ROOT/page).exists())


def integration():
    from playwright.sync_api import sync_playwright, expect
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'helper'
        shutil.copytree(ROOT,path)
        # A headless run cannot click the toolbar to grant activeTab.
        # Only the disposable test copy gets access to intercepted sample pages.
        config=path/'manifest.json'
        manifest=json.loads(config.read_text('utf8'))
        manifest['host_permissions']=['https://www.'+h+'.com/*' for h in ('zhipin','liepin','nowcoder','shixiseng')]
        config.write_text(json.dumps(manifest),'utf8')
        eid=''.join(chr(97+int(x,16)) for x in hashlib.sha256(str(path).encode('utf-16-le')).hexdigest()[:32])
        base='chrome-extension://'+eid+'/'
        ctx=pw.chromium.launch_persistent_context(Path(tmp)/'profile',channel='msedge',headless=True,
            args=['--disable-extensions-except='+str(path),'--load-extension='+str(path)])
        try:
            popup=ctx.new_page()
            popup.set_default_timeout(4000)
            errors=[]
            popup.on('pageerror',lambda e:errors.append(str(e)))
            popup.goto(base+'index.html')
            assert popup.evaluate('chrome.runtime.getManifest().version')=='1.0.0'
            page=ctx.new_page()
            sample=''
            page.route('**/*',lambda r:r.fulfill(content_type='text/html; charset=utf-8',body=sample))
            def preview(host,html):
                nonlocal sample
                sample=html
                page.goto('https://www.'+host)
                page.bring_to_front()
                popup.evaluate("document.querySelector('#scan').click()")
                expect(popup.locator('#scan')).to_be_enabled()
                print(popup.inner_text('#msg'))
                assert not errors,errors
            def card(code,title,city,company='甲公司'):
                return f"""<li><a class="job-name" href="/job_detail/{code}.html?securityId=secret">{title}</a>
                    <span class="company-name">{company}</span><span class="job-area">{city}</span>
                    <p>5天/周 6个月</p><p>2026-12-01 刷新</p></li>"""
            html='<ul>'+card('aa','RTL设计实习生','深圳·南山')*2+card('bb','数字IC验证实习生','上海')+card('cc','ASIC实习生','北京','深圳甲')+card('dd','机械设计实习生','上海')+card('ee','数字IC实习生 已结束','深圳')+'</ul>'
            preview('zhipin.com/web/geek/jobs',html)
            assert popup.locator('article').count()==2
            assert popup.locator('article a').first.get_attribute('href').endswith('aa.html')
            popup.evaluate("document.querySelector('#save').click()")
            expect(popup.locator('#msg')).to_contain_text('新增 2')
            preview('zhipin.com/web/geek/jobs',html)
            assert popup.locator('article input:checked').count()==0
            preview('zhipin.com/job_detail/aa.html','<title>「深圳 RTL设计实习生招聘」-甲公司招聘-BOSS直聘</title><div class="job-banner">发布时间 2026-09-05</div>')
            popup.evaluate("document.querySelector('#all').click();document.querySelector('#save').click()")
            expect(popup.locator('#msg')).to_contain_text('更新 1')
            preview('zhipin.com/web/geek/jobs','安全验证'+html)
            assert not popup.locator('article').count()
            for url in ['nowcoder.com/jobs/detail/456','liepin.com/job/123.shtml','shixiseng.com/intern/inn_test']:
                preview(url,'<h1>SoC实习生</h1><div class="job-area">上海</div><div class="company-name">乙公司</div>')
                assert popup.locator('article').count()==1
            lib=ctx.new_page()
            lib.set_default_timeout(4500)
            lib.goto(base+'library.html')
            lib.wait_for_selector('article')
            assert lib.locator('article').count()==2
            assert '2026-09-05' in lib.locator('article').first.inner_text()
            assert '2026-12-01' not in lib.inner_text('body')
            lib.select_option('#city','上海')
            expect(lib.locator('article')).to_have_count(1)
            with lib.expect_download() as dl:
                lib.click('#export')
            data=dl.value.path().read_text('utf-8-sig')
            assert '数字IC验证实习生' in data and 'secret' not in data and 'RTL' not in data
            lib.on('dialog',lambda dialog:dialog.accept())
            lib.click('button.remove')
            expect(lib.locator('article')).to_have_count(0)
            lib.reload()
            lib.wait_for_selector('article')
            assert lib.locator('article').count()==1
            print('PASS Edge offline fixtures, storage, deduplication, filters, CSV, removal')
        finally:
            ctx.close()


if __name__=='__main__':
    if '--edge' in sys.argv:
        integration()
    else:
        unittest.main()
