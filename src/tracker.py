"""Local job tracker, Python 3.10+, standard library only."""
if __name__ == '__main__' and not __package__:
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.collectors import boards
from src.analysis import directions
from src.monitoring import quality
import ipaddress, socket
from src.collectors import bytedance, platforms, employers
import argparse, datetime as dt, html, json, os, re, subprocess, sys, time, webbrowser
from pathlib import Path
from urllib import request, parse, error, robotparser
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parents[1]
BEIJING = dt.timezone(dt.timedelta(hours=8))
UA = 'SZICInternTracker/2.0 (public job monitoring)'
ROLE = re.compile(r'IC后端设计|全定制存算电路|数字\s*(?:IC|芯片|前端|前中端|逻辑|设计|电路|集成电路|实现|验证)|处理器设计|逻辑设计|逻辑验证|芯片DFT|DDR设计|GPU\s*IP|AI视觉芯片|芯片开发|IC数字|digital (?:ic|design)|IC设计|芯片.{0,8}(?:前端|设计|架构)|(?<![A-Za-z0-9])(?:RTL|SoC|ASIC|CPU|GPU|NPU|RISC-V|FPGA|IP)(?![A-Za-z0-9])|AI\s*芯片|微架构', re.I)
INTERN = re.compile(r'实习|\bintern(?:ship)?\b', re.I)
OTHER = re.compile(r'运营|稳定性管理|性能分析|硅后|运维|知识产权|品牌|网络安全|专利|\b(?:software|firmware|driver|marketing|sales|security|analog|layout|post.silicon)\b|固件|驱动|SDK|软件|算法工程师|编译器|模拟IC|模拟电路|射频|封装|销售|测试工程师|版图', re.I)
ADJ = re.compile(r'全定制存算电路|DFT|数字实现|验证|后端|中端|综合|FPGA|verification|physical design|floorplan|methodology|AI Design Agents|synthesis', re.I)
CLOSED = re.compile(r'停止招聘|招聘已结束|岗位已下架|职位已下线|职位已关闭|岗位已结束|不再接受申请|收藏\s*已结束|no longer accepting applications|job is no longer available', re.I)
CITY = re.compile(r'深圳|Shenzhen|上海|Shanghai', re.I)
DATE = r'(20\d{2})[-年/.](\d{1,2})[-月/.](\d{1,2})日?'
ROBOTS = {}
LAST = {}

def now(): return dt.datetime.now(BEIJING)
def read(name, default):
    p = ROOT / name
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else default

def atomic(name, data):
    p = ROOT/name; tmp = p.with_suffix(p.suffix+'.tmp'); tmp.write_text(data, encoding='utf-8'); tmp.replace(p)

def save(name, obj): atomic(name, json.dumps(obj, ensure_ascii=False, indent=2))
def norm(s): return re.sub(r'\s+', ' ', str(s or '')).strip()
def date(s):
    m = re.search(DATE, str(s or ''))
    if m:
        try: return dt.date(*map(int,m.groups())).isoformat()
        except ValueError: pass
    return ''
def clean_url(u):
    p = parse.urlsplit(u)
    if p.scheme not in ('http','https') or not p.hostname or p.username: return ''
    q = [(k,v) for k,v in parse.parse_qsl(p.query,keep_blank_values=True) if not k.lower().startswith('utm_') and k not in ('urlSource','pcm','from','source')]
    fragment=p.fragment if p.hostname in employers.MOKA and re.fullmatch('/job/[a-zA-Z0-9-]+',p.fragment) else ''
    if p.hostname=='recruit.inovance.com' and re.fullmatch('/jobs/[a-f0-9-]{36}',p.fragment):fragment=p.fragment
    return parse.urlunsplit((p.scheme,p.netloc,p.path or '/',parse.urlencode(q),fragment))

def public_url(url):
    p = parse.urlsplit(url)
    if p.scheme not in ('http','https') or not p.hostname or p.username or p.password or p.port not in (None, 80, 443):
        raise ValueError('不支持的网址')
    if not all(ipaddress.ip_address(info[4][0]).is_global for info in socket.getaddrinfo(p.hostname, p.port or (443 if p.scheme=='https' else 80), type=socket.SOCK_STREAM)):
        raise ValueError('非公网地址')
    return url

def raw(url, headers=None):
    public_url(url)
    host = parse.urlsplit(url).netloc
    wait = 1.2 - (time.monotonic()-LAST.get(host,0))
    if wait>0: time.sleep(wait)
    LAST[host] = time.monotonic()
    with request.build_opener(NoRedirect()).open(request.Request(url,headers={'User-Agent':UA, **(headers or {})}), timeout=12) as r:
        data = r.read(2_000_001)
        if len(data)>2_000_000: raise ValueError('页面过大')
        return data.decode(r.headers.get_content_charset() or 'utf-8',errors='replace')

class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self,*a,**k): return None

def allowed(url):
    p = parse.urlsplit(url); base = p.scheme+'://'+p.netloc
    if base not in ROBOTS:
        rp=robotparser.RobotFileParser(); rp.set_url(base+'/robots.txt')
        try: rp.parse(raw(base+'/robots.txt').splitlines()); ROBOTS[base]=rp
        except error.HTTPError as e:
            if e.code in (404,410): rp.parse([]); ROBOTS[base]=rp
            else: ROBOTS[base]=None
        except Exception: ROBOTS[base]=None
    return ROBOTS[base] is not None and ROBOTS[base].can_fetch(UA,url)

def fetch(url):
    # Respect robots and do not bypass redirects, login, anti-bot or access restrictions.
    public_url(url)
    if not allowed(url): raise ValueError('robots 未允许或无法读取')
    host=parse.urlsplit(url).netloc
    wait=1.2-(time.monotonic()-LAST.get(host,0))
    if wait>0: time.sleep(wait)
    LAST[host]=time.monotonic()
    opener=request.build_opener(NoRedirect())
    with opener.open(request.Request(url,headers={'User-Agent':UA,'Accept':'text/html,application/xhtml+xml'}),timeout=12) as r:
        b=r.read(2_000_001)
        if len(b)>2_000_000: raise ValueError('页面过大')
        return b.decode(r.headers.get_content_charset() or 'utf-8',errors='replace')

class Page(HTMLParser):
    def __init__(self, body):
        super().__init__(convert_charrefs=True); self.parts=[]; self.links=[]; self.h1=[]; self.ld=[]; self.skip=''; self.script=[]; self.isld=False; self.anchor=None; self.heading=False
        self.feed(body)
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag in ('script','style'): self.skip=tag; self.isld=tag=='script' and 'ld+json' in a.get('type',''); self.script=[]
        if self.skip: return
        if tag=='a': self.anchor=[a.get('href',''),[]]
        if tag=='h1': self.heading=True
        if tag in ('p','div','li','h1','h2','h3','br','tr','section'): self.parts.append('\n')
    def handle_endtag(self,tag):
        if tag==self.skip:
            if self.isld:
                try: self.ld.append(json.loads(''.join(self.script)))
                except (ValueError,TypeError): pass
            self.skip=''; self.isld=False; return
        if self.skip: return
        if tag=='a' and self.anchor:
            self.links.append((self.anchor[0],norm(''.join(self.anchor[1])))); self.anchor=None
        if tag=='h1': self.heading=False
        if tag in ('p','div','li','h1','h2','h3','tr','section'): self.parts.append('\n')
    def handle_data(self,d):
        if self.skip:
            if self.isld: self.script.append(d)
            return
        self.parts.append(d)
        if self.anchor: self.anchor[1].append(d)
        if self.heading: self.h1.append(d)
    @property
    def text(self): return '\n'.join(norm(x) for x in ''.join(self.parts).splitlines() if norm(x))
    @property
    def title(self): return norm(' '.join(self.h1))

def nodes(obj):
    if isinstance(obj,list):
        for v in obj: yield from nodes(v)
    elif isinstance(obj,dict):
        typ=obj.get('@type',[]); typ=[typ] if isinstance(typ,str) else typ
        if 'JobPosting' in typ: yield obj
        for v in obj.get('@graph',[]): yield from nodes(v)

def category(title, body):
    if directions.AVOID.search(title): return ''
    if re.search(r'(?<![a-z])(?:USB|MIPI|PCIe|DDR|AXI|AMBA)(?![a-z])',title,re.I) and re.search('数字|控制器|逻辑|RTL|ASIC|接口IP',title,re.I) and not OTHER.search(title):
        return '相关方向' if directions.RELATED.search(title) else '核心设计'
    if re.search('模拟芯片|热设计|平台研发实习生（AI芯片）|PISI实习|工程测试实习',title,re.I): return ''
    if re.search('SoC能效优化.*(?:手机助手|移动OS)',title,re.I): return ''
    if re.search('自研CPU Agentic AI',title,re.I): return '相关方向'
    if re.search('物理实现|ESL建模',title) and '芯片' in title: return '相关方向'
    if re.search('技术文档|项目支持|招聘运营|法务|数字化应用',title): return ''
    if re.search('Power Analysis and Optimization Intern|Silicon Co-design Intern|系统验证实习生|IC开发工程师',title,re.I):
        return '相关方向' if re.search(r'ASIC|RTL|Verilog|GPU/SOC|数字电路|芯片设计',body,re.I) else ''
    if re.search(r'(?<![a-z])IP(?![a-z])',title,re.I) and not re.search(r'芯片|IP设计|RTL|ASIC|SoC|硬件|digital|hardware|silicon|verilog',title+' '+body,re.I): return ''
    if re.search(r'design verification|digital implementation|formal verification',title,re.I) and not OTHER.search(title):
        return '相关方向' if re.search('RTL|ASIC|SoC|Verilog|digital design|EDA',body,re.I) else ''
    if OTHER.search(title): return ''
    if 'AI建模' in title and re.search('GPGPU芯片系统级建模|芯片架构性能建模',body):return '相关方向'
    if '芯片硬件研发' in title and re.search('RTL设计|Verilog',body,re.I): return '核心设计'
    if not ROLE.search(title) and re.search('芯片验证|IC验证|处理器核验证',title,re.I): return '相关方向'
    if not ROLE.search(title):
        expanded=directions.expanded(title,body)
        if expanded: return expanded
        if not (re.search(r'芯片|IC|ASIC',title,re.I) and ROLE.search(body)): return ''
    return '相关方向' if ADJ.search(title) and not re.search(r'设计.{0,3}[与及/]?验证|design.{0,5}verification',title,re.I) else '核心设计'


def origin_name(url):
    host=(parse.urlsplit(url).hostname or '').removeprefix('www.')
    return {'jinliqiuzhi.com':'锦鲤求职','nowcoder.com':'牛客','shixiseng.com':'实习僧',
            'zhipin.com':'BOSS直聘','liepin.com':'猎聘'}.get(host,host)

def date_label(j):
    if not j.get('published'): return j.get('date_note') or '未公开发布日期'
    if j.get('date_note','').startswith('官网'):
        return '官网标注发布日期'
    return origin_name(j.get('platform_url') or j['url'])+'标注日期'

def job(company,title,loc,pub,deadline,url,source,official='',note='',status='待核实',date_note='',body=''):
    title,loc,company=map(norm,(title,loc,company)); cat=category(title,body)
    if not clean_url(url) or not cat or not CITY.search(loc) or not title: return None
    pub=date(pub); deadline=date(deadline)
    if official and parse.urlsplit(official).path in ('','/') and not parse.urlsplit(clean_url(official)).fragment: official=''
    if pub and not date_note:
        date_note='官网标注发布日期' if source.startswith('官网') else origin_name(url)+'标注日期'
    if pub and pub>now().date().isoformat(): pub=''; date_note='来源日期异常，待核实'
    if deadline and deadline<now().date().isoformat(): status='已结束'
    d=now().date().isoformat()
    return dict(company=company or '未标明公司',title=title,location=loc,published=pub,deadline=deadline,url=clean_url(url),source=source,official=clean_url(official),category=cat,status=status,note=note,date_note=date_note or ('来源明确发布日期' if pub else '未公开发布日期'),first_seen=d,last_seen=d,tags=directions.tags(title+" "+body[:4000]))

def parse_jobs(page,url,source):
    out=[]; t=page.text; host=parse.urlsplit(url).hostname or ''; title=page.title
    records=[j for ld in page.ld for j in nodes(ld)]
    for j in records:
        if len(records)>1 and not j.get('url'): continue
        detail=clean_url(parse.urljoin(url,j.get('url') or url))
        if not detail or (len(records)>1 and detail==clean_url(url)): continue
        if source.startswith('官网') and parse.urlsplit(detail).hostname!=host: continue
        title=norm(j.get('title')); typ=norm(j.get('employmentType'))
        if not (INTERN.search(title) or re.search(r'INTERN|实习',typ,re.I)): continue
        loc=j.get('jobLocation',[]); loc=[loc] if isinstance(loc,dict) else loc; cities=[]
        for x in loc or []:
            a=x.get('address',{}) if isinstance(x,dict) else {}; a=a if isinstance(a,dict) else {'addressLocality':a}
            cities.append(norm(a.get('addressLocality') or a.get('addressRegion') or a.get('streetAddress')))
        org=j.get('hiringOrganization',{}); company=org.get('name','') if isinstance(org,dict) else str(org)
        obj=job(company,title,' / '.join(cities),j.get('datePosted'),j.get('validThrough'),detail,source,official=detail if source.startswith('官网') else '',status='已结束' if len(records)==1 and CLOSED.search(t.split('相关职位')[0]) else '待核实',note='结构化岗位数据；实际招聘名额需确认',body=str(j.get('description','')))
        if obj:
            if host.endswith('.myworkdayjobs.com') and source.startswith('官网'):
                obj['company']=source.removeprefix('官网 · ')
            out.append(obj)
    if records:
        if host=='jinliqiuzhi.com' and len(out)==1:
            out[0]['source']='锦鲤求职'
            out[0]['note']=''
        return out
    if host in (platforms.BOSS, platforms.LIEPIN, platforms.SXS) and re.fullmatch(platforms.PATHS[host],parse.urlsplit(url).path):
        meta=platforms.metadata(host,t)
        if meta:
            role,city,org=meta
            cut=re.split('职位描述|职位介绍|岗位职责|公司简介',t)[0]
            pub=re.search(r'(?:发布时间|发布日期)\s*[：:]?\s*'+DATE,cut)
            end=re.search(r'截止日期\s*[：:]\s*'+DATE,t.split('相关推荐')[0])
            refresh=re.search(DATE+r'[^\n]*刷新',cut)
            obj=job(org,role,city,pub[0] if pub else '',end[0] if end else '',url,
                    {platforms.BOSS:'BOSS直聘',platforms.LIEPIN:'猎聘',platforms.SXS:'实习僧'}[host],
                    note='平台公开详情，实际名额待确认',status='已结束' if CLOSED.search(cut) else '待核实',
                    date_note='仅有刷新日期 '+date(refresh[0]) if refresh and not pub else '')
            return [obj] if obj else []
    # Site-specific conservative extraction: location and type from the job's own metadata only.
    if host in ('jinliqiuzhi.com','www.jinliqiuzhi.com') and re.fullmatch(r'/jobs/\d+\.html',parse.urlsplit(url).path):
        m=re.search(r'([^\n]{1,80}?)招聘「([^」]+)」[，,]\s*招聘类型[：:]\s*([^，,。\n]+)[，,]\s*工作地点[：:]\s*([^，,。\n]+)',t)
        if m and INTERN.search(m[3]):
            company, title, _, loc=m.groups(); header=t.split('岗位描述')[0]
            pub=re.search(r'(?:发布时间|发布日期)\s*[：:]?\s*'+DATE,header)
            deadline=re.search(r'(?:截止日期|截止时间)\s*[：:]?\s*'+DATE,header)
            official=next((parse.urljoin(url,u) for u,a in page.links if '去官网手动填写' in a), '')
            if official and parse.urlsplit(official).hostname==host: official=''
            obj=job(company,title,loc,pub.group(0) if pub else '',deadline.group(0) if deadline else '',url,'锦鲤求职',official, '平台记录，原始公告和当前HC需确认', '已结束' if CLOSED.search(header) else '待核实','锦鲤求职标注日期' if pub else '',body=t.split('其他公司在招')[0])
            if obj: out.append(obj)
    elif host=='www.nowcoder.com' and '/jobs/detail/' in url:
        header=t.split('岗位职责')[0]
        m=re.search(r'(?m)^实习\s+职位详情页\n([^\n]+)\n[^\n]+\n([^\n]+)\n([^\n]+)',header)
        comp=re.search(r'(?m)^([^\n·]{2,55})·[^\n]+$',header)
        if m and '模拟' not in m[2]:
            obj=job(comp[1] if comp else '',m[1],m[3],'','',url,'牛客',
                    status='已结束' if CLOSED.search(header) or '已结束' in header else '待核实',body=t.split('岗位要求')[0])
            if obj: out.append(obj)
    else:
        # Only accept generic detail pages with an explicit title, location and internship label.
        header=t[:2000]; loc=re.search(r'(?:工作地点|工作城市|职位地点|Job Location|Location)\s*[：:]\s*([^\n]{1,100})',header,re.I)
        kind=re.search(r'(?:招聘类型|职位类型|岗位类型|Employment Type)\s*[：:]\s*([^\n]{1,70})',header,re.I)
        if title and len(title)<120 and loc and (INTERN.search(title) or (kind and INTERN.search(kind[1]))) and (ROLE.search(title) or directions.candidate(title)):
            p=re.search(r'(?:发布日期|发布时间|Date Posted)\s*[：:]?\s*'+DATE,header,re.I)
            deadline=re.search(r'(?:截止日期|截止时间)\s*[：:]?\s*'+DATE,header)
            obj=job(source.removeprefix('官网 · ') if source.startswith('官网') else '',title,loc[1],p.group(0) if p else '',deadline.group(0) if deadline else '',url,source,url if source.startswith('官网') else '',note='公开详情页；名额待核实',status='已结束' if CLOSED.search(header) else '待核实',body=t)
            if obj: out.append(obj)
    return out

def discover(page,url):
    out=[]; host=parse.urlsplit(url).hostname
    for href, label in page.links:
        u=clean_url(parse.urljoin(url,href)); p=parse.urlsplit(u)
        if not u or p.hostname!=host or u==clean_url(url): continue
        is_detail=bool(re.search(r'/jobs/\d+\.html$|/jobs/detail/|/position/[^/]+/detail|/job[-_/]?detail|/intern/inn_|/job/[^/]+',p.path,re.I))
        if is_detail and not OTHER.search(label) and (ROLE.search(label) or directions.candidate(label) or '查看职位' in label): out.append(u)
    return list(dict.fromkeys(out))

def api_discover(cfg,report):
    key=os.environ.get('BRAVE_API_KEY','')
    if not key: report.append({'name':'全网搜索 API','result':'未配置；仅扫描已列公开来源'}); return []
    found=[]
    for q in cfg['search_queries']:
        try:
            params=parse.urlencode({'q':q,'country':'CN','search_lang':'zh-hans','count':10,'freshness':'pm'})
            res=json.loads(raw('https://api.search.brave.com/res/v1/web/search?'+params,{'X-Subscription-Token':key,'Accept':'application/json'}))
            # Only use API for transient discovery; no API snippets or metadata stored.
            for r in res.get('web',{}).get('results',[]):
                if ROLE.search(r.get('title','')+' '+r.get('description','')): found.append(clean_url(r.get('url','')))
        except Exception as e: report.append({'name':'全网搜索 API','result':'请求失败：'+type(e).__name__}); break
    report.append({'name':'全网搜索 API','result':f'发现 {len(set(found))} 个候选网址，须进一步读取原网页'}); return list(dict.fromkeys(x for x in found if x))

def source_for(url,cfg):
    for name,root in cfg.get('intern_lists',[]):
        p=parse.urlsplit(root)
        if p.hostname==parse.urlsplit(url).hostname and p.path==parse.urlsplit(url).path and p.hostname in employers.MOKA:
            return '官网 · '+name
    host=parse.urlsplit(url).hostname
    for s in cfg['sources']:
        if s['kind']=='官网' and host==parse.urlsplit(s['url']).hostname:
            if host=='wecruit.hotjob.cn' and parse.urlsplit(url).path.split('/')[1]!=parse.urlsplit(s['url']).path.split('/')[1]: continue
            if host in ('app.mokahr.com','campus.51job.com','careers.smartrecruiters.com') and not parse.urlsplit(url).path.startswith(parse.urlsplit(s['url']).path.rsplit('/',1)[0]+'/'): continue
            return '官网 · '+s['name']
    return origin_name(url)

def cities(j):
    return {city for city,pattern in [('深圳','深圳|Shenzhen'),('上海','上海|Shanghai')]
            if re.search(pattern,j['location'],re.I)}

def identity(x):
    title=re.sub(r'[\s（）()\-]|实习生|实习|芯片研发','',x['title']).lower()
    company=re.sub(r'[\s（）()]+|深圳市|深圳|股份有限公司|有限责任公司|有限公司','',x['company'])
    return company+'|'+title

def merge(old,new):
    for x in new:
        idx=next((i for i,y in enumerate(old) if (clean_url(y['url'])==clean_url(x['url']) and (not x['source'].startswith('官网') or x['official'] or (x['title']==y['title'] and cities(x) & cities(y)))) or (x['official'] and x['official'] in (y.get('official'),y['url'])) or (x['company']!='未标明公司' and identity(x)==identity(y) and cities(x) & cities(y) and not (x.get('official') and y.get('official') and x['official']!=y['official']))),None)
        if idx is None: old.append(x); continue
        y=old[idx]; z={**y,**{k:v for k,v in x.items() if v}}
        z['first_seen']=y['first_seen']; z['last_seen']=max(y['last_seen'],x['last_seen'])
        if x['company']=='未标明公司': z['company']=y['company']
        if y.get('official') and not x.get('official'): z['official']=y['official']
        if y.get('published') and (not x['published'] or (y.get('date_note','').startswith('官网') and not x['source'].startswith('官网'))):
            z['published']=y['published']; z['date_note']=y.get('date_note','')
        if y['source'].startswith('官网') and not x['source'].startswith('官网'):
            z.update({k:y[k] for k in ('source','url','official','location','title','note','category','last_seen')})
            z['platform_url']=x['url']
            z['deadline']=y['deadline']
            z['status']=y['status']
        elif x['source'].startswith('官网') and not y['source'].startswith('官网'):
            z['platform_url']=y['url']
            z['deadline']=x['deadline']
        if y.get('status')=='已结束' and x['status']!='已结束': z['status']='待核实' if x.get('published','')>y.get('published','') and x.get('published') else '已结束'
        old[idx]=z
    return old

class OfficialClosure(Exception):
    pass


DEPTH_CACHE={}

def collect(url,source,follow):
    host=parse.urlsplit(url).hostname or ''
    dynamic=os.environ.get('RADAR_BROWSER')
    if host=='ysyx.oscc.cc' or (dynamic and (host in employers.LISTS or employers.is_feishu(host) or employers.is_beisen(host)) and source.startswith('官网')):
        if host=='ysyx.oscc.cc':
            text,cards=Page(fetch(url)).text,[]
        else:
            if not allowed(url): raise ValueError('robots 未允许或无法读取')
            cached=DEPTH_CACHE.get(url) if follow else None
            if cached and cached.get('text') and not cached.get('error') and cached.get('pages') and (cached.get('cards') or '分享列表全部' in cached['text']):
                text,cards=cached['text'],cached['cards']
                boards.observation.update(quality.measure(url,text,cards+cached.get('project_links',[]),boards.total(text),cached['pages']>1))
            else:
                text,cards=employers.render(url)
        if not follow and re.search(r'(?m)^(?:该|当前)?职位已(?:下线|关闭)$',text[:120]):
            raise OfficialClosure(url)
        rows=list(employers.listings(url,text,cards))
        detail=employers.detail(url,text)
        if not detail and employers.is_feishu(host) and not follow:
            fields=bytedance.fields(text)
            if fields: detail=fields[0],fields[1],''
        if detail and detail not in rows: rows.append(detail)
        output=[]
        for title,city,pub in rows:
            obj=job(source.removeprefix('官网 · '),title,city,pub,'',url,source,
                    url if detail else '',body=text.split('相关推荐')[0] if detail else '',status='已结束' if detail and CLOSED.search(text[:300]) else '待核实')
            if obj: output.append(obj)
        return output,list(dict.fromkeys(clean_url(u) for u in employers.anchors(url,cards,category) if clean_url(u))) if follow else []
    if host==platforms.BOSS and (follow or not platforms.boss_detail(url)):
        raise ValueError('BOSS 参数搜索仅供手动访问，后台限无参数职位入口及详情')
    if follow and host in platforms.PATHS:
        if dynamic and host!=platforms.SXS:
            if not allowed(url): raise ValueError('robots 未允许或无法读取')
            anchors=platforms.dynamic(url,True)
        else:
            anchors=Page(fetch(url)).links
        return [],platforms.links(url,anchors,category)
    if dynamic and host==platforms.BOSS and not follow:
        if not allowed(url): raise ValueError('robots 未允许或无法读取')
        return parse_jobs(Page(platforms.dynamic(url,False)),url,source),[]
    if host.endswith('.myworkdayjobs.com') and follow:
        return [],boards.workday(url,fetch,CITY)
    if dynamic and host=='career.huawei.com' and follow:
        if not allowed(url): raise ValueError('robots 未允许或无法读取')
        rows=[]
        for title,loc,link,body in boards.huawei(url,dynamic):
            item=job(source.removeprefix('官网 · '),title,loc,'','',link,source,link,body=body)
            if item: rows.append(item)
        return rows,[]
    if follow and bytedance.supports(url) and DEPTH_CACHE.get(url,{}).get('cards'):
        return [],[clean_url(link) for link,label in DEPTH_CACHE[url]['cards']
                   if bytedance.supports(link) and '实习' in ''.join(label.splitlines()[:2])
                   and (category(label.splitlines()[0],'') or directions.candidate(label.splitlines()[0]))]
    if bytedance.supports(url) and os.environ.get('RADAR_BROWSER'):
        if not allowed(url): raise ValueError('robots 未允许或无法读取')
        text=bytedance.render(url)
        if follow: return [],discover(Page(text),url)
        fields=bytedance.fields(text)
        if not fields: return [],[]
        title,loc,code=fields
        obj=job('字节跳动',title,loc,'','',url,source,url,
                '官网职位 '+code+'，当地名额待核实',
                '已结束' if CLOSED.search(text.split('相关职位')[0]) else '待核实',body=text.split('相关职位')[0])
        return ([obj] if obj else []),[]
    page=Page(fetch(url))
    return parse_jobs(page,url,source),discover(page,url) if follow else []

def update():
    cfg=read('config/config.json',{}); state=read('data/state.json',{'jobs':read('data/seed.json',[]),'report':[]}); report=[]; new=[]; queue=[]; visited=set(); ok=0
    blocked=set(); closed=set()
    day=now().date().isoformat()
    health=state.get('health',{})
    primary={s['url']:s['name'] for s in cfg['sources'] if s['kind']=='官网'}
    def scan(url,source,name,follow):
        nonlocal ok
        host=parse.urlsplit(url).hostname
        if url in visited: return
        if host in blocked:
            if url in primary:
                health[name]=quality.check(health.get(name),day,{},True)
                health[name]['alerts'].append('同域访问受限，本轮跳过')
            return
        boards.observation.clear()
        visited.add(url)
        try:
            jobs,links=collect(url,source,follow)
            if url in cfg.get('public_postings',[]):
                jobs=[j for j in jobs if j['status']!='已结束' or any(old['url']==j['url'] for old in state['jobs'])]
            queue.extend(links); new.extend(jobs)
            if jobs: ok+=1
            msg=f'读取 {len(jobs)} 个匹配岗位，发现 {len(links)} 个详情候选' if jobs or links else '未解析到匹配岗位；可能动态加载、列表结构变化或确无匹配，需人工确认'
        except OfficialClosure:
            closed.add(url)
            jobs=[];links=[];msg='官网明确显示该职位已下线或关闭'
        except Exception as e:
            if isinstance(e,platforms.Restricted) or getattr(e,'code',0) in (403,429): blocked.add(host)
            msg='无法读取：'+(str(e).splitlines()[0][:125] if isinstance(e,(ValueError,error.HTTPError)) and str(e) else type(e).__name__); jobs=[]; links=[]
        if url in primary:
            key=primary[url]
            health[key]=quality.check(health.get(key),day,boards.observation,msg.startswith('无法读取'))
            if health[key]['alerts']: msg+=' · '+'，'.join(health[key]['alerts'])
        report.append({'name':name,'result':msg,'matched':len(jobs),'candidates':len(links),'outcome':'closed' if url in closed else 'error' if msg.startswith('无法读取') else ('matched' if jobs else ('candidates' if links else 'unparsed'))})
    for j in state['jobs']:
        if parse.urlsplit(j.get('official','')).path in ('','/'): j['official']=''
        if j.get('published') and not j['source'].startswith('官网'):
            j['date_note']=date_label(j)
    from scripts.local_feed import import_jobs
    new.extend(import_jobs(read('boss.json',[]),job))
    for link in cfg.get('public_postings',[]):
        p=parse.urlsplit(link)
        if p.scheme=='https' and p.hostname in platforms.PATHS and re.fullmatch(platforms.PATHS[p.hostname],p.path):
            scan(link,origin_name(link),link,False)
    for ref in cfg.get('details',[]):
        scan(ref['url'],'官网 · '+ref['company'],ref['url'],False)
    for s in cfg['sources']:
        if s.get('directory_only'): continue
        if parse.urlsplit(s['url']).hostname==platforms.BOSS:
            report.append(dict(name=s['name'],result='参数搜索限手动访问，详情由本机任务补充',matched=0,candidates=0,outcome='manual'))
            continue
        for url,label in platforms.queries(s,cfg.get('keywords',[]),now().date().toordinal()):
            scan(url,('官网 · ' if s['kind']=='官网' else '')+s['name'],label,True)
    for name,url in cfg.get('intern_lists',[]):
        scan(url,'官网 · '+name,name+' · 实习专栏',True)
    queue=list(dict.fromkeys(queue))
    # Keep already discovered Shenzhen internships ahead of mixed campus listings.
    queue.sort(key=lambda u: (not source_for(u,cfg).startswith('官网'), 'jinliqiuzhi.com' in u))
    # Reserve space for fresh discoveries, existing records and optional search.
    api=api_discover(cfg,report)
    live=[x for x in state['jobs'] if x.get('status')!='已结束']
    official=[x['official'] for x in live if x.get('official') and source_for(x['official'],cfg).startswith('官网')]
    known=[x.get('platform_url') or x['url'] for x in live]
    if known:
        offset=(now().date().toordinal()*17)%len(known)
        known=known[offset:]+known[:offset]
    candidates=list(dict.fromkeys(queue[:30]+official[:10]+known[:10]+api[:10]+queue[30:]+official[10:]+known[10:]+api[10:]))
    for u in candidates[:int(cfg.get('max_detail_pages_per_run',40))]: scan(u,source_for(u,cfg),u,False)
    if len(candidates)>int(cfg.get('max_detail_pages_per_run',40)): report.append({'name':'详情上限','result':f'本轮仅处理前 {cfg["max_detail_pages_per_run"]} 个候选，其余未核实'})
    quality.monitor(state,'jobs',new,closed,day)
    old_count=len(state['jobs']); jobs=merge(state['jobs'],new)
    for x in jobs:
        if '结构化岗位数据' in x.get('note',''): x['note']=''
        if x.get('official') in closed:
            x['status']='已结束'
            x['note']='官网明确显示该职位已下线或关闭'
        x['date_note']=date_label(x)
        if x.get('deadline') and x['deadline']<now().date().isoformat(): x['status']='已结束'
    jobs.sort(key=lambda j:j.get('published',''),reverse=True)
    previous=state.get('history',{})
    history=quality.history(previous,new,closed,day)
    for name,log in state['watch']['evidence'].items():
        h=health.setdefault(name,{})
        if quality.proven(log) and max(h.get('level',0),state.get('depth',{}).get(name,{}).get('peak',0))>=4:
            h['level']=5
    for j in new:
        if j.get('official') and j['source'].startswith('官网') and j.get('location'):
            h=health.setdefault(j['company'],{})
            h['level']=max(4,h.get('level',0))
    retained={k:state[k] for k in ('graduates','graduate_new','depth','watch') if k in state}
    state={**retained,'health':health,'history':history,'jobs':jobs,'report':report,'last_attempt':now().strftime('%Y-%m-%d %H:%M:%S'),'last_success':now().strftime('%Y-%m-%d %H:%M:%S') if ok else state.get('last_success',''),'new_count':len(jobs)-old_count,'run_message':f'本轮解析 {len(new)} 条匹配记录（含重复）；新增 {len(jobs)-old_count} 条；{ok} 个页面解析出岗位。' if ok else '本轮未取得可识别结果；保留历史记录，不能视为没有岗位。'}
    preview='每日实习与校招复查，新增校招 '+str(state.get('graduate_new',0))+' 条，复核分页与详情。'
    if os.getenv('GITHUB_EVENT_NAME')=='push':
        preview=cfg.get('release',{}).get('version','')+' · '+cfg.get('release',{}).get('summary','')
    state['deployment']=state['last_attempt']+' 北京时间 · '+preview+' 实习新增 '+str(state['new_count'])+' 条。'
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8') as summary:
            print('## 芯职雷达更新说明',state['deployment'],sep='\n\n',file=summary)
            if os.getenv('GITHUB_EVENT_NAME')=='push':
                print(cfg.get('release',{}).get('summary',''),file=summary)
    save('data/state.json',state); render(state,cfg)
    return bool(ok)

def render(state=None,cfg=None):
    cfg=cfg or read('config/config.json',{}); state=state or read('data/state.json',{'jobs':read('data/seed.json',[]),'report':[],'run_message':'初始历史资料：2026-12-16；尚未执行云端采集。'})
    payload=json.dumps({'state':state,'sources':cfg['sources'],'release':cfg.get('release',{}),'directions':directions.GROUPS,'keywords':cfg.get('keywords',[]),'today':now().date().isoformat()},ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    atomic('dashboard.html',(ROOT/'web/template.html').read_text(encoding='utf-8').replace('__PAYLOAD__',payload))

def scheduled():
    n=now(); st=read('data/state.json',{})
    last=st.get('last_attempt','')
    if n.hour<12 or (last.startswith(n.date().isoformat()) and last[11:13]>='12'): return
    update()

def install():
    if os.name!='nt': raise RuntimeError('此安装入口仅适用 Windows')
    exe=Path(sys.executable); pyw=exe.with_name('pythonw.exe'); exe=pyw if pyw.exists() else exe
    cmd=subprocess.list2cmdline([str(exe),str(ROOT/'src/tracker.py'),'--scheduled'])
    subprocess.run(['schtasks','/Create','/TN','SZ_IC_Intern_Tracker','/SC','MINUTE','/MO','15','/ST','00:00','/TR',cmd,'/F'],check=True)
    print('已注册本地调度：北京时间12:00后每天检查一次，电脑关机时无法运行。')

def main():
    p=argparse.ArgumentParser(); g=p.add_mutually_exclusive_group(); g.add_argument('--update',action='store_true'); g.add_argument('--scheduled',action='store_true'); g.add_argument('--install',action='store_true'); g.add_argument('--remove',action='store_true'); g.add_argument('--render',action='store_true'); a=p.parse_args()
    if a.install: install(); return
    if a.remove: subprocess.run(['schtasks','/Delete','/TN','SZ_IC_Intern_Tracker','/F'],check=True); return
    if a.update or a.scheduled:
        # Prevent manual and scheduled updates running simultaneously. Stale lock recovers after 30 minutes.
        lock=ROOT/'update.lock'
        if lock.exists() and time.time()-lock.stat().st_mtime>1800: lock.unlink(missing_ok=True)
        try: fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY); os.close(fd)
        except FileExistsError: print('已有更新在运行'); return
        try:
            if a.scheduled: scheduled()
            else: update(); print(read('data/state.json',{}).get('run_message')); webbrowser.open((ROOT/'dashboard.html').as_uri())
        except Exception as exc:
            with (ROOT/'errors.log').open('a',encoding='utf-8') as f: f.write(f'{now().isoformat()} {type(exc).__name__}: {exc}\n')
            raise
        finally: lock.unlink(missing_ok=True)
    else:
        render()
        if not a.render: webbrowser.open((ROOT/'dashboard.html').as_uri())

if __name__=='__main__': main()
