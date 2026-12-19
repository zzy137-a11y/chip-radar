"""Public search pages. No account, cookie reuse or access challenge handling."""
import os
import re
from src.analysis import directions
from urllib.parse import urljoin, urlsplit, quote

BOSS = 'www.zhipin.com'
LIEPIN = 'www.liepin.com'
NOW = 'www.nowcoder.com'
SXS = 'www.shixiseng.com'
PATHS = {
    BOSS: r'/job_detail/[\w-]+\.html',
    LIEPIN: r'/(?:job|a)/\d+\.shtml',
    NOW: r'/jobs/detail/\d+/?',
    SXS: r'/intern/inn_[\w-]+',
}


def queries(source, words, day):
    yield source['url'], source['name']
    if not words or not source.get('search'):
        return
    offset = list(PATHS).index(urlsplit(source['url']).hostname)
    word = words[(day + offset * 10) % len(words)]
    query = re.sub('工程师$', '', word) + '实习生'
    if word.endswith('Engineer'):
        query = word.replace('Engineer', 'Intern')
    elif word.isascii():
        query = word+' Intern'
    if offset == 2:
        query = ('深圳 ' if (day + day//len(words))%2 else '上海 ') + query
    yield source['search'] + quote(query), source['name'] + ' · ' + word


def links(url, anchors, category):
    host = urlsplit(url).hostname
    results = []
    for href, label in anchors:
        u = urlsplit(urljoin(url, href))
        if u.hostname != host or not re.fullmatch(PATHS[host], u.path):
            continue
        title = (label.strip().splitlines() or [''])[0].split('【')[0]
        if directions.candidate(title) or category(title, '') or (host == SXS and re.search('芯片|数字IC|逻辑设计|集成电路', title, re.I)):
            results.append('https://' + host + u.path)
    return list(dict.fromkeys(results))[:8]


class Restricted(ValueError):
    pass


def dynamic(url, listing):
    from playwright.sync_api import sync_playwright, TimeoutError
    host = urlsplit(url).hostname
    with sync_playwright() as api:
        browser = api.chromium.launch(channel=os.environ['RADAR_BROWSER'], headless=True)
        try:
            page = browser.new_page()
            response = page.goto(url, wait_until='domcontentloaded', timeout=30000)
            if not response or response.status >= 400 or urlsplit(page.url).hostname != host:
                raise Restricted('来源拒绝访问或跳转，停止读取')
            selector = {
                BOSS:'a[href*="/job_detail/"][href*=".html"]',
                LIEPIN:'a[href*="/job/"],a[href*="/a/"]',
                NOW:'a[href*="/jobs/detail/"]',
            }.get(host, 'a[href*="/detail"]')
            try:
                if listing:
                    page.locator(selector).first.wait_for(state='attached',timeout=10000)
                else:
                    page.get_by_text(re.compile('职位描述|岗位职责|职位介绍')).first.wait_for(timeout=9000)
            except TimeoutError:
                pass
            text = page.locator('body').inner_text(timeout=5000)
            if re.search('安全验证|访问过于频繁|请完成验证|滑动验证|请先登录后查看|扫码关注【牛客】|扫码登录', text[:700]):
                raise Restricted('需要登录或验证，停止读取')
            if urlsplit(page.url).hostname != host:
                raise Restricted('来源跳转，停止读取')
            if listing:
                return page.locator(selector).evaluate_all('els=>els.map(a=>[a.href,a.innerText])')
            if urlsplit(page.url).path != urlsplit(url).path:
                raise Restricted('详情页已跳转')
            return page.content()
        finally:
            browser.close()


def metadata(host, text):
    """Only use the job header, never company address or recommended jobs."""
    head = re.split('职位介绍|职位描述|岗位职责|公司简介|相关推荐', text)[0]
    if host == SXS:
        m = re.search(r'(?m)^(.{1,95}?)实习招聘-(.+?)实习生招聘-实习僧', head)
        city = re.search(r'(?m)^(?:[^\n]{1,25}/天|薪资面议)\s+([^\s]+)\s+[^\n]*(?:天[/／]周|实习\d)', head)
        if m and city:
            return m[1], city[1], m[2]
    elif host == LIEPIN:
        m = re.search(r'【(\S+)\s+(.+?)招聘】[-_](.+?)招聘信息-猎聘', head)
        if m and '实习' in m[2]:
            return m[2], m[1], m[3].removesuffix(m[1])
    elif host == BOSS:
        m = re.search(r'「([^\s「」]+)\s+(.+?)招聘」[-_](.+?)招聘-BOSS直聘', head)
        if m and '实习' in m[2]:
            return m[2], m[1], m[3]

def boss_detail(url):
    return bool(re.fullmatch(r'https://www\.zhipin\.com/job_detail/(?!l)[\w-]+\.html',url))
