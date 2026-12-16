"""Optional rendering of public ByteDance campus pages in an isolated browser."""
import html
import os
import re
from urllib.parse import urlsplit

HOST = 'jobs.bytedance.com'
DETAIL = re.compile(r'/campus/position/[0-9]+/detail/?')

def supports(url):
    p = urlsplit(url)
    return p.hostname == HOST and (p.path == '/campus/position' or DETAIL.fullmatch(p.path))

def fields(text):
    header = text.split('相关职位')[0].split('职位描述')[0]
    match = re.search(r'(?m)^([^\n]+)\n([^\n]{1,100})\n实习\n(?:[^\n]+\n){0,5}职位\s*ID[：:]\s*([\w-]+)', header)
    return match.groups() if match else None

def render(url):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as api:
        browser = api.chromium.launch(channel=os.getenv('RADAR_BROWSER','chrome'),headless=True)
        try:
            page = browser.new_page()
            page.goto(url,wait_until='domcontentloaded',timeout=45000)
            if urlsplit(url).path == '/campus/position':
                cards = page.locator('a[href*="/detail"]')
                cards.first.wait_for(timeout=20000)
                if not supports(page.url):
                    raise ValueError('官网发生跳转')
                items = []
                for card in cards.all():
                    label = card.inner_text().splitlines()
                    if len(label)>1 and '实习' in ''.join(label[:2]):
                        href = html.escape(card.get_attribute('href') or '')
                        items.append(f'<a href="{href}">{html.escape(label[0])}</a>')
                return ''.join(items)
            page.get_by_text('职位描述',exact=True).first.wait_for(timeout=20000)
            if urlsplit(page.url).path != urlsplit(url).path:
                raise ValueError('官网详情发生跳转')
            return page.locator('body').inner_text()
        finally:
            browser.close()
