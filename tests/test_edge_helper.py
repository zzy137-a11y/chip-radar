"""Offline Edge integration. Run explicitly with Python and Playwright on Windows."""
import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'edge-helper'


class ManifestTests(unittest.TestCase):
    def test_permissions(self):
        manifest=json.loads((ROOT/'manifest.json').read_text('utf8'))
        self.assertEqual(set(manifest['permissions']), {'activeTab','scripting','storage','sidePanel'})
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
        manifest['host_permissions'].append('https://zzy137-a11y.github.io/*')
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
            assert popup.evaluate('chrome.runtime.getManifest().version')=='2.0.0'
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
            split="""<ul>
              <li class="active"><a class="job-name" href="/job_detail/test1.html">RTL设计实习生</a>
                <span class="company-name">甲芯片</span><span class="job-area">深圳</span>4-6K</li>
              <li><a class="job-name" href="/job_detail/test2.html">数字验证实习生</a>
                <span class="company-name">乙芯片</span><span class="job-area">上海</span></li></ul>
              <div class="job-detail-box"><h1>RTL设计实习生</h1><div class="company-name">甲芯片</div>
              <div class="job-sec-text">岗位职责：负责 RTL 设计与 AXI 接口开发<br>任职要求：熟悉 SystemVerilog 和 UVM<br>联系邮箱 hr@example.com</div></div>"""
            preview('zhipin.com/web/geek/jobs',split)
            expect(popup.locator('.matched')).to_have_count(1)
            assert '4-6K' in popup.inner_text('.matched')
            assert 'AXI' in popup.inner_text('.matched .skills')
            assert 'hr@example' not in popup.locator('.matched').text_content()
            popup.evaluate("document.querySelector('#save').click()")
            expect(popup.locator('#msg')).to_contain_text('新增 2')
            stored=popup.evaluate("chrome.storage.local.get(null)")
            record=stored['job:https://www.zhipin.com/job_detail/test1.html']
            assert 'AXI' in record['duties'] and 'UVM' in record['requirements']
            assert not stored['job:https://www.zhipin.com/job_detail/test2.html']['duties']
            popup.evaluate('chrome.storage.local.clear()')
            changed=split.replace('class="active"','').replace('<li>','<li class="active">')
            preview('zhipin.com/web/geek/jobs',changed)
            assert not popup.locator('.matched').count()
            assert '未附加' in popup.inner_text('#msg')
            preview('zhipin.com/web/geek/jobs',split.replace('甲芯片</div>','丙芯片</div>'))
            assert not popup.locator('.matched').count()
            preview('zhipin.com/job_detail/test3.html','<div class="job-banner"><h1>CPU设计实习生</h1></div><div class="job-sec-text">要求掌握 RISC-V 与 RTL 设计</div>')
            assert 'RISC-V' in popup.inner_text('.matched .skills')
            print('PASS matching, stale selection, conflicting company, tags and local JD')
            # Load the actual panel document. In a headless test it lives in a
            # background tab, so emulate a visible side panel for its timer.
            panel=ctx.new_page()
            panel.set_default_timeout(8000)
            panel.on('pageerror',lambda e:errors.append(str(e)))
            panel.goto(base+'index.html?panel')
            assert panel.is_visible('#follow')
            panel.evaluate("Object.defineProperty(document,'hidden',{get:()=>false})")
            sample=split
            page.goto('https://www.zhipin.com/web/geek/jobs')
            page.bring_to_front()
            panel.evaluate("document.querySelector('#follow').click()")
            expect(panel.locator('.matched')).to_have_count(1,timeout=9000)
            expect(panel.locator('article input:checked')).to_have_count(1)
            page.evaluate("""()=>{
              const cards=document.querySelectorAll('li');
              cards[0].className='';cards[1].className='active';
              document.querySelector('h1').innerText='数字验证实习生';
              document.querySelector('.job-detail-box .company-name').innerText='乙芯片';
              document.querySelector('.job-sec-text').innerText='职责：负责数字验证开发，使用 VCS';
            }""")
            expect(panel.locator('.matched .skills')).to_contain_text('VCS',timeout=9000)
            assert 'AXI' not in panel.inner_text('.matched .skills')
            panel.evaluate("document.querySelector('.matched input[type=text]').dispatchEvent(new Event('input',{bubbles:true}))")
            assert not panel.is_checked('#follow')
            assert not errors,errors
            panel.close()
            print('PASS live selection changes and pause on edit')
            home="""<h2>精选职位</h2><h2>最新职位</h2><ul>
              <li><a href="/job_detail/home1.html?ka=private">
               <div class="job-name" title="AI FPGA开发实习生">AI FPGA开发实习生…</div>
               <span>200-400元/天</span><div>3个月 本科</div></a>
               <div class="job-card-footer"><span class="company-name">深圳市元芯动力科技</span>
               <span class="area">深圳·南山区</span></div></li>
              <li><a class="job-name" href="/job_detail/home2.html">数字IC前端工程师</a>25-50K·14薪</li>
              <li><div class="job-name">ASIC实习生</div><div class="company-name">乙公司</div><div class="job-area">上海</div></li>
              <li style="display:none"><a href="/job_detail/hidden.html">RTL实习生</a></li></ul>"""
            for path in ['','shenzhen/','web/geek/recommend']:
                preview('zhipin.com/'+path,home)
                assert popup.locator('article').count()==2
                row=popup.locator('article').first
                assert row.locator('input[type=text]').first.input_value()=='AI FPGA开发实习生'
                assert row.locator('input[type=text]').nth(1).input_value()=='深圳市元芯动力科技'
                assert row.locator('select').input_value()=='深圳'
                assert '3个月' in row.inner_text()
                assert '200-400元/天' in row.inner_text() and '本科' in row.inner_text()
                assert '缺少实习标识 1 条' in popup.inner_text('#msg')
            popup.evaluate("""document.querySelector('#all').click(); document.querySelector('#save').click()""")
            expect(popup.locator('#msg')).to_contain_text('请填写对应岗位')
            popup.evaluate("""document.querySelector('article:last-child input[placeholder^="https"]').value=
              'https://www.zhipin.com/job_detail/xyz.html?secret=1';document.querySelector('#save').click()""")
            expect(popup.locator('#msg')).to_contain_text('新增 2')
            assert popup.evaluate("async()=>Object.keys(await chrome.storage.local.get(null)).every(k=>!k.includes('?'))")
            popup.evaluate("chrome.storage.local.clear()")
            preview('zhipin.com/web/geek/chat',home)
            assert not popup.locator('article').count()
            # The title and requirements can be nested separately from the footer.
            preview('zhipin.com/web/geek/jobs', """
              <ul>
                <li><div class="job-card-box"><a href="/job_detail/one.html">【实习生】数字IC中端/后端工程师(J14534)</a>
                  <div>4天/周 3个月 学历不限</div></div>
                  <div class="job-card-footer"><span>众星微</span><span>深圳·南山区·西丽</span></div></li>
                <li><a href="/job_detail/two.html">数字ic验证工程师（实习）</a>
                  <div>5天/周 8个月 本科视梵微电子深圳·南山区·科技园</div></li>
                <li><a href="/job_detail/three.html">ASIC设计实习生</a>
                  <div><a href="/gongsi/abc.html" title="深圳市甲芯科技有限公司">深圳市甲芯...</a>
                  <span class="job-card-location">上海·浦东新区</span></div></li>
                <li><a href="/job_detail/four.html">RTL实习生</a>
                  <div>5天/周 6个月 本科</div><span>张女士·HR</span><span>深圳·南山</span></li>
                <li><a href="/job_detail/five.html">RTL实习生</a><div>5天/周 6个月 本科</div></li>
              </ul>""")
            fields=popup.locator('article').evaluate_all("""cards=>cards.map(c=>[
                c.querySelectorAll('input[type=text]')[1].value,c.querySelector('select').value])""")
            assert fields==[['众星微','深圳'],['视梵微电子','深圳'],['深圳市甲芯科技有限公司','上海'],
                            ['','深圳'],['','请选择']],fields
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
            from src import tracker
            template=(ROOT.parent/'web/template.html').read_text('utf8')
            sample=template.replace('__PAYLOAD__',json.dumps({'state':{'jobs':[]},'sources':[]}))
            page.goto('https://zzy137-a11y.github.io/chip-radar/')
            page.bring_to_front()
            for _ in range(2):
                popup.evaluate('mergeBoard()')
                expect(page.locator('#rows .title')).to_have_count(2)
            page.evaluate("document.querySelector('#city').value='上海';draw()")
            expect(page.locator('#rows .title')).to_have_count(1)
            assert '个人收录' in page.inner_text('#rows')
            page.reload()
            expect(page.locator('#rows .title')).to_have_count(0)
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
