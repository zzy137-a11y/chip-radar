"""Public board pagination shared by the collector and the coverage audit."""
import re
from src.monitoring import quality

# The scheduled collector handles one URL at a time.
observation={}
from urllib.parse import urlsplit, parse_qs

def total(text):
    for pattern in (r'全部职位（共\s*(\d+)',r'开启新的工作（(\d+)',r'(?m)^(\d+) 结果$',r'Showing (\d+) jobs',r'共\s*(\d+)\s*个职位'):
        if m:=re.search(pattern,text):
            return int(m[1])
    if '暂无匹配职位' in text:
        return 0

def scope(url):
    p=urlsplit(url)
    route,_,query=p.fragment.partition('?')
    filters=parse_qs(p.query+'&'+query)
    filters={re.sub(r'\[0\]$','',k):v for k,v in filters.items()}
    return p.scheme,p.netloc,p.path,route,{k:v for k,v in filters.items() if k not in ('page','pageNo','current','pageIndex','offset','currentPage','limit','pageSize')}

def snapshot(page):
    text=page.locator('body').inner_text(timeout=5000)
    if re.search('安全验证|Security Verification|访问过于频繁|扫码登录|登录后查看',text[:500]):
        raise ValueError('需要登录或安全验证')
    cards=page.locator('a[href]:visible').evaluate_all('els=>els.filter(a=>!a.href.includes("#/job/") || !a.parentNode.className.startsWith("job-")).slice(0,600).map(a=>[a.href,a.innerText.slice(0,400)])')
    return text,cards

def pages(page,limit=10):
    from playwright.sync_api import TimeoutError
    start=scope(page.url)
    text,cards=snapshot(page)
    found={}
    for u,label in cards:
        found.setdefault(u,label)
    if start[1]=='jobs.bytedance.com':
        later=page.get_by_text('稍后再说',exact=True).first
        if later.is_visible():
            later.click(timeout=4000)
    beisen=start[1].endswith('.zhiye.com') or '分享列表全部' in text
    multi=False
    for step in range(2,limit+1):
        if total(text)==0: break
        more=page.locator('[title="下一页"]:visible,[aria-label="下一页"]:visible,button[class*="sd-Pagination-forward"]:visible,.ant-pagination-next:visible').first
        number=page.locator(f'button[data-page="{step}"]:visible').first
        if start[3]=='/jobs' and number.count(): more=number
        if not more.count():
            more=page.get_by_text(re.compile(r'^(下一页|加载更多|查看更多职位)$')).first
        try:
            if more.count():
                if more.get_attribute('aria-disabled')=='true' or not more.is_enabled(): break
                more.evaluate('e=>e.scrollIntoView({block:"center"})')
                try:
                    more.click(timeout=3500)
                except TimeoutError:
                    # Some layouts cover the footer. Use the public numbered route only.
                    if start[3]!='/jobs' or not number.count(): break
                    from urllib.parse import parse_qsl,urlencode
                    base,_,query=page.url.partition('#/jobs')
                    filters=[(k,v) for k,v in parse_qsl(query.lstrip('?')) if k not in ('page','pageSize')]
                    filters.extend([('page',step),('pageSize',30)])
                    page.goto(base+'#/jobs?'+urlencode(filters),wait_until='domcontentloaded',timeout=12000)
            elif beisen or start[3]=='/jobs':
                page.evaluate('window.scrollTo(0,document.documentElement.scrollHeight)')
            else: break
            page.wait_for_timeout(3400)
            if scope(page.url)!=start: break
            body,links=snapshot(page)
        except TimeoutError:
            break
        if beisen:
            if body.count("招聘\n")>text.count("招聘\n"): multi=True
            if body==text: break
            text=body if body.count('招聘\n')>=text.count('招聘\n') else text
        fresh={u:l for u,l in links if u not in found and re.search(r'#/job/|/detail|/job/',u)}
        if not fresh and not beisen and start[1]!='career.huawei.com': break
        if fresh: multi=True
        found.update(fresh)
    observation.update(quality.measure(page.url,text,found.items(),total(text),multi))
    return text,list(found.items())

def workday(url,fetch,city):
    """Read a board sitemap or its same-board shards. Recheck JSON-LD at detail."""
    from html import unescape
    from urllib.parse import unquote
    root=url.rstrip('/')
    def locations(src):
        return [unescape(s.strip()) for s in re.findall(r'<loc>\s*([^<]+)</loc>',fetch(src))]
    links=locations(root+'/siteMap.xml')
    shards=[u for u in links if re.fullmatch(re.escape(root)+r'/[\w/-]+\.xml',u)]
    for u in shards[:4]:
        links.extend(locations(u))
    out=[]
    for u in dict.fromkeys(links):
        if not re.fullmatch(re.escape(root)+r'/job/[^?#]+',u) or '..' in unquote(u): continue
        slug=unquote(u).replace('_',' ')
        if (city.search(slug) and re.search(r'\bintern(ship)?\b|实习',slug,re.I)
                and re.search(r'asic|soc\b|rtl|digital|verification|fpga|[cgn]pu|silicon|microarchitecture|芯片',slug,re.I)):
            out.append(u)
    return out[:16]

def huawei_rows(items):
    seen=set()
    for item in items:
        code=str(item.get('advertisementId') or '')
        title=item.get('jobName') or ''
        city=item.get('workArea') or item.get('jobArea')
        kind=item.get('recruitmentType') or ''
        if kind and kind not in ('INTERN','实习','实习生'): continue
        if not kind and '实习' not in title: continue
        if not re.fullmatch(r'[\w-]+',code) or code in seen or not isinstance(city,str) or not title: continue
        seen.add(code)
        yield title,city,'https://career.huawei.com/cn/job-details?advertisementId='+code,str(item.get('jobRequire') or '')

def huawei(url,channel):
    from playwright.sync_api import sync_playwright
    items=[]
    def receive(response):
        p=urlsplit(response.url)
        if p.hostname!='career.huawei.com' or not p.path.endswith('/recruitmentPosition/pub/getJobPage') or response.status!=200: return
        try:
            rows=response.json()['data']['result']
            if isinstance(rows,list): items.extend(x for x in rows if isinstance(x,dict))
        except (ValueError,KeyError,TypeError):
            return
    with sync_playwright() as api:
        browser=api.chromium.launch(channel=channel,headless=True)
        try:
            page=browser.new_page()
            page.on('response',receive)
            page.goto(url,wait_until='domcontentloaded',timeout=30000)
            page.locator('.job-item').first.wait_for(timeout=15000)
            if scope(page.url)!=scope(url): raise ValueError('华为招聘项目发生跳转')
            pages(page)
            if scope(page.url)!=scope(url): raise ValueError('华为招聘范围发生变化')
        finally:
            browser.close()
    return list(huawei_rows(items))
