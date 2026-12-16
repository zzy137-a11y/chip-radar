"""Extract role-specific fields from public employer pages."""
import os
import re
from urllib.parse import urlsplit

XIAOMI = 'xiaomi.jobs.f.mioffice.cn'
ANKER = 'anker-in.jobs.feishu.cn'
BEISEN = {'tsingmicro.zhiye.com','chipsea.zhiye.com','sigmastar.zhiye.com',
          'nationalchip.zhiye.com','hcmicro.zhiye.com','dioo.zhiye.com',
          'mthreads.zhiye.com','spinq.zhiye.com'}
MOKA = {'app.mokahr.com','apply.careers.dji.com'}
LISTS = BEISEN | MOKA | {XIAOMI,ANKER,'www.rwkvos.com','careers.mediatek.com'}


def render(url):
    from playwright.sync_api import sync_playwright, TimeoutError
    with sync_playwright() as api:
        browser=api.chromium.launch(channel=os.environ['RADAR_BROWSER'],headless=True)
        try:
            page=browser.new_page()
            response=page.goto(url,wait_until='domcontentloaded',timeout=30000)
            if not response or response.status >= 400:
                raise ValueError('官网未返回有效页面')
            try:
                page.wait_for_function("""() => /工作职责|职位描述|全部职位|个职位|职位已下线|开启新的工作|招聘类型|工作地点|Security Verification|安全验证|MSZ20/.test(document.body.innerText)""",timeout=10000)
            except TimeoutError:
                pass
            page.wait_for_timeout(1200)
            a,b=urlsplit(url),urlsplit(page.url)
            if a.hostname!=b.hostname or (a.fragment and a.fragment!=b.fragment) or (a.path.endswith('/detail') and a.path!=b.path):
                raise ValueError('来源已跳转，未确认原职位')
            text=page.locator('body').inner_text(timeout=5000)
            if re.search('安全验证|Security Verification|访问过于频繁|扫码登录',text[:500]):
                raise ValueError('需要登录或安全验证')
            cards=page.locator('a[href]').evaluate_all('els=>els.map(a=>[a.href,a.innerText.slice(0,160)])')
            return text,cards
        finally:
            browser.close()


def listings(url,text,cards):
    host=urlsplit(url).hostname
    if host in BEISEN:
        for m in re.finditer(r'(?m)^([^\n]+)\n[^\n]*招聘\n实习\n([^\n]+)(?:\n(\d{4}-\d+-\d+) 发布)?',text):
            yield m[1],m[2],m[3] or ''
    if host=='ysyx.oscc.cc':
        for m in re.finditer(r'(?m)^# \d+ ([^\n]+实习生)\n[^#]{0,120}?工作地点\n([^\n]+)',text):
            yield m[1],m[2],''


def detail(url,text):
    host=urlsplit(url).hostname
    if host in MOKA and '/job/' in url:
        title=re.search(r'(?m)^([^\n]+)\n分享\n(?:内推分享\n)?实习\|',text)
        loc=re.search(r'(?:工作地点\n)+([^\n]+)',text)
        date=re.search(r'发布于 (\d{4}-\d+-\d+)',text)
        if title and loc:
            return title[1],loc[1],date[1] if date else ''
    if host in (ANKER,XIAOMI) or host.endswith('.jobs.feishu.cn'):
        m=re.search(r'(?m)^([^\n]+)\n(?:热招\n)?([^\n]{1,65}?)(?:校招)?实习[^\n]*\n(?:职位描述|岗位职责)',text)
        if m:
            return m[1],m[2],''
    if host in BEISEN and '/detail' in urlsplit(url).path:
        return next(listings(url,text,[]),None)


def anchors(url,cards,category):
    host=urlsplit(url).hostname
    for link,label in cards:
        if not label or urlsplit(link).hostname!=host:
            continue
        lines=label.splitlines()
        title=lines[0]
        if host=='careers.mediatek.com' and len(lines)>1:
            title=lines[1]
        if not category(title,'') or not re.search('实习|intern',''.join(lines[:3]),re.I):
            continue
        if '/detail' in link or '#/job/' in link or '/careers/job?' in link or '/jobs/MSZ' in link:
            yield link
