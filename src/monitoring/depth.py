"""Bounded public list and detail sampling, independent of matching jobs."""
import asyncio
import json
import os
import re
from pathlib import Path
from urllib.parse import urlsplit, urljoin
from src.collectors import boards
from src.monitoring import quality
from src import tracker as t

MISSING_CITY={'华虹集团','文远知行','烽火通信','移远通信','安路科技','芯驰科技','广电运通','德州仪器'}

async def read(page):
    text=await page.locator('body').inner_text(timeout=4500)
    if re.search('安全验证|访问过于频繁|Security Verification|登录后查看|当前网页已关停',text[:500]):
        raise ValueError('访问受限')
    if urlsplit(page.url).hostname in ('careers.arm.com','careers.synopsys.com') and await page.locator('#search-results-list,#search-results-jobs').count():
        links=await page.locator('#search-results-list a[href*="/job/"],#search-results-jobs a[href*="/job/"]').evaluate_all("els=>els.map(a=>[a.href,a.innerText])")
        return text,links
    if urlsplit(page.url).hostname=='recruit.inovance.com':
        links=await page.locator('a[href*="#/jobs/"]:visible').evaluate_all('''els=>els.map(a=>{
            let box=a;
            while(box.parentElement && !box.innerText.includes('发布时间'))box=box.parentElement;
            return [a.href,box.querySelectorAll('a[href*="#/jobs/"]').length===1?box.innerText:a.innerText];
        })''')
        return text,links
    links=await page.locator('a[href]:visible').evaluate_all("""els=>els.filter(a=>!a.href.includes("#/job/") || !a.parentNode.className.startsWith("job-")).slice(0,700).map(a=>[a.href,a.innerText.slice(0,800)])""")
    return text,links

def candidates(url,links):
    p=urlsplit(url)
    for u,l in links:
        q=urlsplit(u)
        if not l.strip() or q.netloc!=p.netloc or q.scheme!='https': continue
        if p.hostname=='recruit.inovance.com' and re.fullmatch('/jobs/[a-f0-9-]{36}',q.fragment):
            yield u,l
        if q.fragment.startswith('/job/') and q.path==p.path or re.search(r'/position/[^/]+/detail|/custom/xiangqing|/job/[^/]+/|/jobs/MSZ|/jobs/detail/',q.path):
            yield u,l

async def open_page(p,u):
    r=await p.goto(u,wait_until='domcontentloaded',timeout=21000)
    if not r or r.status>=400: raise ValueError('HTTP '+str(r.status if r else 0))
    await p.wait_for_timeout(3300)
    if urlsplit(p.url).hostname!=urlsplit(u).hostname: raise ValueError('跨域跳转')

EXPAND={
    '芯网动力':r'验证工程师|芯片设计工程师','匠芯创科技':r'数字电路工程师|IC设计工程师',
    '赛昉科技':r'CPU设计工程师|SoC验证工程师','华大九天':r'软件开发工程师',
    '裕太微电子':r'工程师【','歌尔股份':r'展开',
    '地平线':r'实习生|工程师','TCL华星':r'管培生|工程师','云天励飞':r'\(J\d+\)',
}

async def expanded(p,d):
    name=d['name']
    before=d['text']
    ctx=p.context
    candidates=list(dict.fromkeys(x.strip() for x in before.splitlines()
                     if re.search(EXPAND[name],x) and 1<len(x)<90))
    if name=='云天励飞':
        candidates=[v for v in candidates if re.search('数字前端|核设计|建模|数字后端',v)]
    for title in candidates[:4 if name=='云天励飞' else 1]:
        if p.url!=d['url']:break
        fresh=set(ctx.pages)
        await p.get_by_text(title,exact=True).first.click(timeout=3500)
        await p.wait_for_timeout(4800)
        sub=next(iter(set(ctx.pages)-fresh),p)
        url=sub.url
        if urlsplit(url).hostname!=urlsplit(d['url']).hostname:return
        if not await asyncio.to_thread(t.allowed,url):return
        after=(await read(sub))[0]
        if after!=before:
            if name=='云天励飞' and '/detail' in url and title in after.splitlines():
                d['details'].append([url,after[:9500]])
            else:d['expanded']=[url,after[:18000]]
        if sub!=p:await sub.close()

async def probe(b,s):
    u=s['url']
    d=dict(name=s['name'],url=u,at=str(t.now()),details=[],pages=0)
    ctx=await b.new_context()
    try:
        if s.get('directory_only'):raise ValueError('仅企业主页')
        if not await asyncio.to_thread(t.allowed,u):raise ValueError('规则未放行或不可读')
        p=await ctx.new_page()
        await open_page(p,u)
        text,links=await read(p)
        d['project_links']=[a for a in links if '实习' in a[1] and len(a[1])<30]
        d.update(text=text,cards=[],pages=1)
        if start_url:=urlsplit(u).fragment:
            if start_url.startswith('/jobs') and boards.scope(p.url)!=boards.scope(u):
                raise ValueError('项目范围发生跳转')
        if not text.strip():raise ValueError('未读取到正文')
        if '系统正在维护' in text:raise ValueError('官网维护中')
        arm=s['name']=='Arm'
        if arm:
            await p.wait_for_timeout(1600)
            text,links=await read(p)
        start=boards.scope(p.url)
        seen=dict(candidates(u,links))
        beisen='分享列表全部' in text
        d['cards']=list(seen.items())
        if start[1]=='jobs.bytedance.com':
            later=p.get_by_text('稍后再说',exact=True).first
            if await later.is_visible():await later.click(timeout=2500)
        for step in range(2,66):
            if boards.total(text)==0:break
            if beisen:
                await p.evaluate('window.scrollTo(0,document.documentElement.scrollHeight)')
            elif arm and seen:
                if len(seen)>=int(await p.locator('#search-results-jobs').get_attribute('data-results-count') or 1000):break
                nxt=p.locator('#pagination-bottom a.next:not(.disabled)').first
                if not await nxt.count():break
                await nxt.evaluate('e=>e.click()')
                await p.wait_for_timeout(2400)
            elif s['name']=='新思科技':
                nxt=p.locator('#pagination-bottom a.next:not(.disabled)').first
                if not await nxt.count():break
                await nxt.evaluate('e=>e.click()')
                await p.wait_for_timeout(1800)
            elif seen:
                more=p.locator('#pagination-bottom a.next:not(.disabled):visible,[title="下一页"]:visible,[aria-label="下一页"]:visible,button[class*="sd-Pagination-forward"]:visible,.ant-pagination-next:visible').first
                if not await more.count() or await more.get_attribute('aria-disabled')=='true' or not await more.is_enabled():break
                try:
                    await more.evaluate('e=>e.scrollIntoView({block:"center"})')
                    await more.click(timeout=2500)
                except Exception:
                    if start[3]!='/jobs' or not await p.locator(f'button[data-page="{step}"]:visible').count():break
                    from urllib.parse import parse_qsl,urlencode
                    base,_,query=p.url.partition('#/jobs')
                    filters=[(k,v) for k,v in parse_qsl(query.lstrip('?')) if k not in ('page','pageSize')]
                    filters.extend([('page',step),('pageSize',30)])
                    await p.goto(base+'#/jobs?'+urlencode(filters),wait_until='domcontentloaded',timeout=12000)
            else:break
            await p.wait_for_timeout(2400)
            dest=boards.scope(p.url)
            if arm and dest[:2]==start[:2] and dest[2].rstrip('/')==urlsplit(u).path.rstrip('/')+'/5' and start[3:]==dest[3:]:
                start=dest
            if dest!=start:
                if not (dest[1].endswith('.jobs.feishu.cn') and start[:2]==dest[:2] and dest[2] in (start[2].rstrip('/')+'/position',start[2].rstrip('/')+'/position/list') and start[3:]==dest[3:]):break
                start=dest
            body,links=await read(p)
            if beisen:
                if body.count('招聘\n')<=text.count('招聘\n'):break
                text=body
                d['text']=text
            else:
                fresh=dict(candidates(u,links))
                if not fresh.keys()-seen.keys():
                    await p.wait_for_timeout(1700)
                    if boards.scope(p.url)!=start:break
                    _,links=await read(p)
                    fresh=dict(candidates(u,links))
                    if not fresh.keys()-seen.keys():break
                seen.update(fresh)
            d['pages']+=1
            d['cards']=list(seen.items())
            if not beisen and len(seen)==boards.total(text):break
        if start[1]=='jobs.bytedance.com' and len(seen)<(boards.total(text) or 0):
            # Live ordering can move a position across the boundary between requests.
            steps=min(20,d['pages']-1)
            for i in range(2*steps):
                selector='[title="上一页"]:visible,[aria-label="上一页"]:visible,.ant-pagination-prev:visible' if i<steps else '[title="下一页"]:visible,[aria-label="下一页"]:visible,.ant-pagination-next:visible'
                prev=p.locator(selector).first
                if not await prev.count() or not await prev.is_enabled():break
                try:
                    await prev.click(timeout=2500)
                    await p.wait_for_timeout(2300)
                    if boards.scope(p.url)!=start:break
                    back,links=await read(p)
                    if boards.total(back)!=boards.total(text):break
                    seen.update(candidates(u,links))
                    d['rechecked']=d.get('rechecked',0)+1
                    if len(seen)>=boards.total(text):break
                except Exception:break
        d['cards']=list(seen.items())
        def priority(title):
            return 0 if t.category(title,'') else 1 if re.search('芯片|硬件研发|验证实习',title) else 2
        if s['name'] in EXPAND:
            try:await expanded(p,d)
            except Exception:pass
        elif beisen:
            nodes=p.locator('[class*="STJobTitle-"]:visible')
            if not await nodes.count():
                nodes=p.locator('[role="gridcell"] :is(div,span):visible').filter(has_text=re.compile(r'^[^\n]{2,75}\(J[0-9]+\)$'))
            titles=await nodes.all_inner_texts()
            def rank(i):
                block=text.partition(titles[i]+'\n')[2][:70].splitlines()
                return (priority(titles[i]),not t.CITY.search(' '.join(block[:3])))
            for i in sorted(range(len(titles)),key=rank)[:5]:
                try:
                    before=set(ctx.pages)
                    await nodes.nth(i).click(timeout=3000)
                    await p.wait_for_timeout(1500)
                    opened=set(ctx.pages)-before
                    if not opened:
                        body=await nodes.nth(i).evaluate('e=>e.parentNode.parentNode.parentNode.innerText')
                        if '工作职责' in body or '任职资格' in body:
                            d['details'].append([u,body[:9500]])
                        continue
                    sub=opened.pop()
                    await sub.wait_for_timeout(5500)
                    if urlsplit(sub.url).hostname==start[1] and '/detail' in sub.url and await asyncio.to_thread(t.allowed,sub.url):
                        d['details'].append([sub.url,(await read(sub))[0][:9500]])
                    await sub.close()
                except Exception:continue
        else:
            def rank_card(pair):
                title=re.sub(r'^(急|热)\n','',pair[1]).split('\n')[0]
                local=bool(t.CITY.search(pair[1][:120]+' '+pair[0].split('?')[0]))
                return (not local,priority(title)) if arm else (priority(title),not local)
            ranked=sorted(seen.items(),key=rank_card)
            samples=ranked[:5]
            if any('#/job/' in link for link in seen):
                from src.analysis.campus import title_place
                located=[pair for pair in ranked if title_place(re.sub(r'^(急|热)\n','',pair[1]).splitlines()[0])]
                samples.extend(located[:3])
            # Some campus boards only show location on the detail page.
            samples.extend(pair for pair in ranked[5:15] if '#/job/' in pair[0] and rank_card(pair)[0]==0)
            for link,label in dict(samples).items():
                if not await asyncio.to_thread(t.allowed,link):continue
                sub=await ctx.new_page()
                try:
                    await open_page(sub,link)
                    if boards.scope(sub.url)==boards.scope(link):
                        d['details'].append([link,(await read(sub))[0][:9500]])
                except ValueError as ex:
                    if str(ex) in ('HTTP 403','HTTP 429','访问受限'):break
                except Exception:pass
                finally:await sub.close()
            # The public mobile layout sometimes includes work locations omitted on desktop.
            if start[1]=='app.mokahr.com' and s['name'] in MISSING_CITY:
                mobile=await b.new_context(is_mobile=True,has_touch=True,viewport={'width':390,'height':844},
                    user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
                try:
                    for link,label in list(dict(samples).items())[:6]:
                        if '#/job/' not in link:continue
                        target=link.replace('app.mokahr.com/','app.mokahr.com/m/',1)
                        if not await asyncio.to_thread(t.allowed,target):continue
                        sub=await mobile.new_page()
                        try:
                            await open_page(sub,target)
                            if boards.scope(sub.url)!=boards.scope(target):continue
                            body=(await read(sub))[0][:9500]
                            d.setdefault('mobile',[]).append([link,body])
                        except ValueError as ex:
                            if str(ex) in ('HTTP 403','HTTP 429','访问受限'):break
                        except Exception:pass
                        finally:await sub.close()
                finally:await mobile.close()
        # Rotate old detail URLs independently of list presence. A missing URL,
        # HTTP error, redirect, or access restriction never implies a closure.
        prior=[v for v in s.get('tracked',[]) if urlsplit(v).hostname==start[1]
               and v!=u and v not in dict(d['details']) and v.startswith('https://')]
        if prior:
            offset=(t.now().date().toordinal()*2)%len(prior)
            for v in (prior[offset:]+prior[:offset])[:2]:
                if not await asyncio.to_thread(t.allowed,v):continue
                sub=await ctx.new_page()
                try:
                    await open_page(sub,v)
                    if boards.scope(v)==boards.scope(sub.url):
                        body=(await read(sub))[0]
                        # Keep this evidence separate from list coverage and L4 sampling.
                        if t.CLOSED.search(body[:220]):d.setdefault('closures',[]).append(v)
                except Exception:continue
                finally:await sub.close()
    except Exception as ex:d['error']=str(ex)[:70] if isinstance(ex,ValueError) else type(ex).__name__
    finally:await ctx.close()
    return d

async def sweep(root):
    from playwright.async_api import async_playwright
    root.mkdir(exist_ok=True)
    cfg=t.read('config/config.json',{})
    async with async_playwright() as w:
        b=await w.chromium.launch(channel=os.environ['RADAR_BROWSER'])
        sem=asyncio.Semaphore(5)
        async def one(i,s):
            file=root/f'{i}.json'
            if file.exists():return
            async with sem:
                try:
                    d=await asyncio.wait_for(probe(b,s),timeout=250)
                except Exception:
                    d=dict(name=s['name'],url=s['url'],at=str(t.now()),pages=0,details=[],error='采样超时或异常')
                file.write_text(json.dumps(d,ensure_ascii=False),encoding='utf8')
        sources=cfg['sources']+[dict(name=n,url=u,kind='官网') for n,u in cfg.get('campus_lists',[])]
        # Queue each origin separately so one slow board cannot starve its next tenant.
        tracked={}
        for j in t.read('data/state.json',{}).get('graduates',[]):
            if j.get('official') and j.get('status')!='已结束':
                tracked.setdefault(j['company'],[]).append(j['official'])
        groups={}
        for i,s in enumerate(sources):
            if s['kind']=='官网':
                s=dict(s,tracked=tracked.get(s['name'],[]))
                groups.setdefault(urlsplit(s['url']).hostname,[]).append((i,s))
        async def group(entries):
            for i,s in entries:
                await one(i,s)
        await asyncio.gather(*(group(entries) for entries in groups.values()))
        await b.close()

def integrate(state,documents):
    from src.analysis import campus
    report={}
    observed=[]
    closures=set()
    previous={j['id']:j for j in state.get('graduates',[])}
    jobs=dict(previous)
    stats={}
    for d in documents:
        rows,h=campus.analyze(d)
        name=d['name']
        for j in rows:
            key=j['id']
            if j.get('official'):
                known=next((k for k,x in jobs.items() if x.get('official')==j['official'] and x['company']==name),None)
                if known:
                    key=known
                    j['id']=key
            old=jobs.get(key)
            if old:
                j['first_seen']=old['first_seen']
                short=re.fullmatch(r'(.+)等\s*(\d+)\s*个城市',j['location'])
                if short and old['location'].startswith(short[1]+'、') and len(old['location'].split('、'))==int(short[2]):
                    j['location']=old['location']
                if not j['published'] and old.get('published'):
                    j.update(published=old['published'],date_note=old['date_note'])
                if not j['official'] and old.get('official'):
                    j.update(url=old['url'],official=old['official'],note=old['note'])
                if not j.get('tags'):j['tags']=old.get('tags',[])
                if old['status']=='已结束':j['status']='已结束'
            jobs[key]=j
            observed.append(j)
        # An absent role is not proof of closure. Only accept explicit detail evidence.
        closed={url for url,body in d['details'] if url!=d['url'] and t.CLOSED.search(body[:220])}
        closed.update(d.get('closures',[]))
        closures.update(closed)
        for j in jobs.values():
            if j.get('official') in closed:j['status']='已结束'
        h.update(url=d['url'],matched=len(rows))
        if d.get('rechecked'):h['rechecked']=d['rechecked']
        stats.setdefault(name,[]).append(h)
    for name,observations in stats.items():
        best=max(observations,key=lambda h:(h['level'],h['read'] or 0,h['details']))
        report[name]=dict(best,channels=observations) if len(observations)>1 else best
    if documents:
        quality.monitor(state,'graduates',observed,closures,max(d['at'][:10] for d in documents))
    state['graduates']=sorted(jobs.values(),key=lambda j:j.get('published',''),reverse=True)
    state['graduate_new']=len(jobs)-len(previous)
    prior=state.get('depth',{})
    for name,record in report.items():
        record['peak']=max(prior.get(name,{}).get('peak',0),record['level'])
    quality.audit_channels(report,prior)
    state['depth']=report
    return state

def refresh():
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as work:
        root=Path(work)
        asyncio.run(sweep(root))
        docs=[json.loads(p.read_text('utf8')) for p in sorted(root.glob('*.json'),key=lambda f:int(f.stem))]
        t.DEPTH_CACHE.update({d['url']:d for d in docs})
        state=integrate(t.read('data/state.json',{'jobs':[]}),docs)
        t.save('data/state.json',state)
        print('Official employers checked:',len(state['depth']),'Graduate records:',len(state['graduates']))
