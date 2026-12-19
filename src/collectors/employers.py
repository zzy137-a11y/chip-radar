"""Extract role-specific fields from public employer pages."""
from src.collectors import boards
from src.analysis import directions
import os
import re
from urllib.parse import urlsplit

XIAOMI = 'xiaomi.jobs.f.mioffice.cn'
ANKER = 'anker-in.jobs.feishu.cn'
BEISEN = {'bestechnic.zhiye.com','yeestor.zhiye.com','biwin1.zhiye.com','longsys.zhiye.com','joulwatt.zhiye.com','mediatek.zhiye.com','tsingmicro.zhiye.com','chipsea.zhiye.com','sigmastar.zhiye.com',
          'nationalchip.zhiye.com','hcmicro.zhiye.com','dioo.zhiye.com',
          'mthreads.zhiye.com','spinq.zhiye.com'}
MOKA = {'campus.allwinnertech.com','app.mokahr.com','apply.careers.dji.com'}
LISTS = BEISEN | MOKA | {XIAOMI,ANKER,'www.rwkvos.com','careers.mediatek.com'}


def is_beisen(host):
    return host in BEISEN or (host or '').endswith('.zhiye.com') or host in {'career.pxwsemi.com','career.h3c.com','we.zyt.com','hr-campus.vivo.com','campus.boe.com','jobs.hisense.com','job.sdmctech.com'}

def is_feishu(host):
    return host in {XIAOMI,'jobs.sunrise-ai.com','talent.aactechnologies.com'} or (host or '').endswith('.jobs.feishu.cn')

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
            a_list=(urlsplit(url).fragment.startswith('/jobs') or
                    is_feishu(urlsplit(url).hostname) and not urlsplit(url).path.endswith('/detail'))
            if a_list:
                try:
                    page.locator('a[href*="#/job/"],a[href*="/detail"]').first.wait_for(timeout=8000)
                except TimeoutError:
                    pass
            page.wait_for_timeout(1200)
            a,b=urlsplit(url),urlsplit(page.url)
            if a.hostname!=b.hostname or (a.fragment and a.fragment!=b.fragment) or (a.path.endswith('/detail') and a.path!=b.path):
                raise ValueError('来源已跳转，未确认原职位')
            text=page.locator('body').inner_text(timeout=5000)
            if re.search('安全验证|Security Verification|访问过于频繁|扫码登录',text[:500]):
                raise ValueError('需要登录或安全验证')
            if '当前网页已关停' in text[:80]:
                raise ValueError('招聘入口已关停')
            if (is_beisen(a.hostname) and a.path.endswith('/jobs')) or a_list:
                return boards.pages(page)
            return boards.snapshot(page)
        finally:
            browser.close()


def listings(url,text,cards):
    host=urlsplit(url).hostname
    if is_beisen(host):
        text=text.split('\n热招职位\n')[0]
        for m in re.finditer(r'(?m)^([^\n]+)\n[^\n]*招聘\n实习\n([^\n]+)(?:\n[^\n]*类)?(?:\n(\d{4}-\d+-\d+) 发布)?',text):
            yield m[1],m[2],m[3] or ''
    if host=='ysyx.oscc.cc':
        for m in re.finditer(r'(?m)^# \d+ ([^\n]+实习生)\n[^#]{0,120}?工作地点\n([^\n]+)',text):
            yield m[1],m[2],''


def detail(url,text):
    host=urlsplit(url).hostname
    if host=='kunlunxin1.zhiye.com' and urlsplit(url).path=='/custom/xiangqing':
        m=re.search(r'(?m)^([^\n]+)\n硬件研发类 *\| *实习生招聘 *\| *([^\n]+)\n发布时间：(\d{4}-\d+-\d+)\n工作职责',text)
        if m: return m.groups()
    if host in MOKA and '/job/' in url:
        title=re.search(r'(?m)^([^\n]+)\n分享\n(?:内推分享\n)?实习\s*\|',text)
        loc=re.search(r'(?:工作地点\n)+([^\n]+)',text)
        date=re.search(r'发布于 (\d{4}-\d+-\d+)',text)
        if title and loc:
            return title[1],loc[1],date[1] if date else ''
        # New Moka layout puts degree and location together in the job header.
        header=text.split('职位描述')[0]
        alt=re.search(r'(?m)^([^\n]+)\n分享\n(?:内推分享\n)?([^\n]{1,180}\|[^\n]+)',header)
        if alt and ('实习' in alt[1] or alt[2].startswith('实习|')):
            city=alt[2].rsplit('|',1)[1].strip()
            if '全职' not in alt[2]:
                return alt[1],city,date[1] if date else ''
    if is_feishu(host):
        m=re.search(r'(?m)^([^\n]+)\n(?:热招\n)?([^\n]{1,65}?)(?:校招)?实习[^\n]*\n(?:职位描述|岗位职责)',text)
        if m:
            return m[1],m[2],''
    if is_beisen(host) and '/detail' in urlsplit(url).path:
        return next(listings(url,text,[]),None)


def anchors(url,cards,category):
    host=urlsplit(url).hostname
    for link,label in cards:
        if not label or urlsplit(link).hostname!=host:
            continue
        lines=label.splitlines()
        if host=='kunlunxin1.zhiye.com' and urlsplit(link).path=='/custom/xiangqing':
            if '实习' in lines[0] and '硬件研发类' in label: yield link
            continue
        if host in MOKA:
            if urlsplit(link).path!=urlsplit(url).path: continue
            lines=[l.strip() for l in lines if l.strip() not in ('急','热','热招','急招','置顶','')]
            if not lines: continue
        title=lines[0]
        if is_feishu(host):
            if len(lines)<2 or '实习' not in lines[1] or '正式' in lines[1]: continue
        if host=='careers.mediatek.com' and len(lines)>1:
            title=lines[1]
        if host in MOKA and not re.search('实习|intern',title,re.I) and not any(l.startswith('实习|') for l in lines[1:3]): continue
        if not (category(title,'') or directions.candidate(title) or re.search('IC开发|系统验证|芯片验证',title,re.I)) or not re.search('实习|intern',''.join(lines[:3]),re.I):
            continue
        if '/detail' in link or '#/job/' in link or '/careers/job?' in link or '/jobs/MSZ' in link:
            yield link
