"""Graduate jobs require an official campus signal AND role-specific location."""
import re
from urllib.parse import urlsplit
from hashlib import sha256
from src.collectors import boards
from src import tracker as t

CAMPUS=re.compile(r'校招|校园招聘|应届|(?:20)?2[6-9]届|new graduate|campus hire',re.I)
NON_GRAD=re.compile(r'实习|社招|社会招聘|兼职|劳务|intern(?:ship)?\b|校园大使',re.I)
LOC=re.compile(r'北京|上海|深圳|市|省|全国|香港|台湾|重庆|杭州|南京|西安|成都|广州|武汉|苏州|合肥|长沙|Shenzhen|Shanghai|Beijing|Singapore|London|China',re.I)
DATE=r'20\d\d-\d{1,2}-\d{1,2}'
DUTY=re.compile('工作职责|职位描述|岗位职责|任职资格|职位要求|岗位要求|工作内容')
EXCLUDE=re.compile(r'Compiler|Runtime|Middleware|GPU软件|芯片可靠性|推荐投递|芯片系统硬件|产品验证|GPU\s*基础设施|应用工程师|技术专家|管培|项目经理|Runtime|工具套件|GPU 基础设施|手机助手|调度优化|工艺器件|存算算法|硅光|模拟|电源|信号完整性|音视频算法|热设计|IT/CAD|硅后|电气|软件|编译|系统运维|工具链|运维|内核|应用开发|板级|云平台|图形渲染|优化算法|校招大使|AI应用|服务器开发|后端开发|嵌入式|测试开发|结构设计|时钟IC|算法研究|技术支持|仿真器软件|架构师助理|产品经理|机器学习|图像处理算法|数据库|算法开发|自动驾驶算法|大模型|工程效能|固件|驱动|封装|运筹|项目管理|计算库',re.I)

def beisen(text):
    part=text.split('分享列表全部')[-1].split('热招职位')[0]
    rx=r'(?m)^([^\n]{2,128})\n([^\n]{0,24}招聘)\n(?:(全职|兼职|实习)\n)?([^\n]+)(?:\n[^\n]{1,25}类)?(?:\n('+DATE+r') 发布)?'
    for m in re.finditer(rx,part):
        title,project,kind,city,pub=m.groups()
        if LOC.search(city):yield title,city,pub or '',project+(kind or '')

# Only accept an explicit terminal city list, never a department, footer or interview site.
CITY_SUFFIX=re.compile(r'(?:[-（(]\s*)(?:base\s*)?((?:深圳|上海|成都|广州|北京|武汉|南京|杭州|西安|合肥|苏州)(?:市)?(?:[/、或](?:深圳|上海|成都|广州|北京|武汉|南京|杭州|西安|合肥|苏州)市?)*)(?:[）)])?$',re.I)

def title_place(title):
    m=CITY_SUFFIX.search(title.strip())
    return m[1] if m else ''

def card(u,label):
    lines=[x.strip() for x in label.splitlines() if x.strip() not in ('','急','热','置顶','热招','急招')]
    if len(lines)<2:return
    title=lines[0]
    if '#/jobs/' in u and urlsplit(u).hostname=='recruit.inovance.com':
        m=re.search(r'工作地点\n([^\n]+)\n学历要求\n[^\n]+\n发布时间\n('+DATE+')',label)
        if m:return title,m[1],m[2],''
    if '/position/' in u:
        m=re.match(r'(.{1,80}?)(校招正式|正式|校招实习|日常实习|实习)',lines[1])
        if m:return title,m[1],'',lines[1]
    if '#/job/' in u:
        header=re.split(r'工作职责|岗位要求|职位描述|职位职责|任职资格|岗位职责|立即投递', '\n'.join(lines[1:]))[0]
        pub=re.search(r'发布于 ('+DATE+')',header)
        loc=next((x for x in header.splitlines() if LOC.search(x) and len(x)<85 and '招聘' not in x and '公司' not in x and '市场' not in x),'')
        if not loc:loc=title_place(title)
        if loc:return title,loc,pub[1] if pub else '',header
    if '/custom/xiangqing' in u and '|' in lines[1]:
        pub=re.search(r'发布时间：('+DATE+')',label)
        return title,lines[1].split('|')[-1],pub[1] if pub else '',lines[1]

def mobile_place(text,title):
    head,sep,rest=text.partition('职位描述')
    if not sep or title not in head.splitlines() or len(rest.strip())<45:return ''
    info=rest.partition('职位信息')[2].split('公司信息')[0].split('查看更多职位')[0]
    place=re.search(r'(?m)^工作地点\n([^\n]{2,120})$',info)
    if place and LOC.search(place[1]):return place[1]
    return ''

def detail(u,text):
    host=urlsplit(u).hostname
    if host=='careers.arm.com' and 'The Role' in text:
        m=re.search(r'(?m)^([^\n]+)\nJob ID\s+\S+\s+Date posted\s+[^\n]+\s+Location\s+([^\n]+)\s+Category\s+([^\n]+)',text)
        if m:return m[1],m[2],'',m[3]
    if host=='careers.synopsys.com' and 'Job Description' in text:
        m=re.search(r'Search Jobs\n+([^\n]+)\n *([^\n]+, China)\n',text)
        if m:return m[1],m[2],'',''
    if host=='recruit.inovance.com' and DUTY.search(text):
        m=re.search(r'返回职位列表\n([^\n]+)\n业务板块\n[^\n]+\n工作地点\n([^\n]+)\n学历要求\n[^\n]+\n发布时间\n('+DATE+')',text)
        if m:return m[1],m[2],m[3],''

    if not DUTY.search(text) or t.CLOSED.search(text[:220]): return
    head=DUTY.split(text,1)[0]
    if '/custom/xiangqing' in u:
        m=re.search(r'(?m)^([^\n]+)\n[^|\n]+\|([^|\n]+)\|([^\n]+)\n发布时间：('+DATE+')',head)
        if m:return m[1],m[3],m[4],m[2]
    if '#/job/' in u:
        m=re.search(r'(?m)^([^\n]+)\n分享\n(?:内推分享\n)?([^\n]+)',head)
        if not m:return
        loc=next((x for x in reversed(m[2].split('|')) if LOC.search(x)),'')
        alt=re.search(r'(?:工作地点\n)+([^\n]+)',text)
        if not LOC.search(loc) and alt:loc=alt[1]
        pub=re.search(r'发布于 ('+DATE+')',head)
        if not loc:
            loc=title_place(m[1])
        project=re.search(r'(?m)^([^\n]{0,30}(?:校园招聘|实习生招聘))允许投递',text)
        return m[1],loc,pub[1] if pub else '',m[2]+(project[1] if project else '')
    if '/position/' in u:
        split=re.search(r'(?m)^([^\n]+)\n([^\n]+)\n(正式|实习)\n',head)
        if split and LOC.search(split[2]):return split[1],split[2],'',head[split.start(3):]
        for m in re.finditer(r'(?m)^([^\n]+)\n(?:热招\n)?([^\n]{1,80}?)\n?(校招正式|正式|日常实习|校招实习|实习)',head):
            if LOC.search(m[2]):return m[1],m[2],'',head[m.start(3):]
        lines=head.strip().splitlines()
        if len(lines)>=2:
            m=re.match(r'(.+?)(校招正式|正式|日常实习|校招实习|实习)',lines[-1])
            if m and LOC.search(m[1]):return lines[-2],m[1],'',lines[-1]
    return next(beisen(head),None)

def graduate(url,fields):
    title,city,pub,kind=fields
    if NON_GRAD.search(title+kind) or re.search(r'20(?:1\d|2[0-5])届',title+kind):return False
    if CAMPUS.search(title+kind):return True
    path=urlsplit(url).path
    return bool(re.search(r'/campus[-_/]|/campus/|/xiaoyuan',path,re.I) and re.search('正式|全职',kind))

def role(name,url,fields,body='',direct=True):
    title,city,pub,kind=fields
    if not graduate(url,fields) or not t.CITY.search(city) or EXCLUDE.search(title):return
    if not t.category(title,'') and not re.search('AI建模|芯片|硬件|验证|电路|逻辑|处理器|ASIC|RTL|SoC|IC设计',title,re.I):return
    j=t.job(name,title,city,pub,'',url,'官网 · '+name,url if direct else '',
            note='官网校招详情' if direct else '官网校招列表，按职位名查找',body=body)
    if j:
        j['track']='graduate'
        j['id']=sha256((name+'|'+title+'|'+city).encode()).hexdigest()[:20]
        if re.search('物理设计|物理实现|后端|验证|建模|仿真|DFT|中端|FPGA',title,re.I) and not re.search('设计[/和与]验证',title):
            j['category']='相关方向'
    return j

# These sites publish full descriptions inline. Limit location evidence to a
# single role's block, excluding the office addresses in the footer.
INLINE={
 '深科技':r'^([^\n]+?\(\d+\))\s+立即申请\s+岗位类别:[^\n]+工作地点: *([^\n]+)',
 '爱协生':r'^([^\n]{2,55}) (?:若干|\d+[人名]) (\S+) ('+DATE+r')$',
 '昂瑞微':r'^[一二三四五六七八九十]+、([^\n]+)\s+工作地点：([^\n]+)',
 '中科蓝讯':r'^[ \u00a0]*([^\n]{2,35}工程师(?:（[^\n]+）)?)[ \u00a0]*$',
 '芯翼信息':r'^([^\n]+)\s+([^\n]+)\s+(?:专科|本科|硕士研究生)\s+(?=岗位职责)',
 '乐鑫科技':r'^([^\n]+实习生[^\n]*)\n日常实习\n[^\n]+\n([^\n]+)\n\d{4} 年',
 '一生一芯':r'^\d{2} ([^\n]+)\s+招聘人数',
 '中新赛克':r'^([^\n]{2,24}工程师[^\n]{0,12})\n[^\n]{1,12}?(南京|深圳|上海)(?:本科|硕士|博士)',
 '上海贝岭':r'^([^\n]+)\s+\d+\s+工作年限\s+([^\n]+)\s+工作地点',
}

def inline(name,text):
    matches=list(re.finditer(INLINE[name],text,re.M))
    for i,m in enumerate(matches):
        block=text[m.end():matches[i+1].start() if i+1<len(matches) else None]
        if m.lastindex==1:
            place=re.search(r'工作地点[:：\s]+([^\n]+)',block)
            city=place[1] if place else ''
        else:city=m[2].strip()
        if not re.search(r'珠海|南京|北京|上海|深圳|成都|苏州|杭州|西安|合肥|武汉|广州',city):continue
        kind='校招' if name in ('爱协生','昂瑞微','中科蓝讯') and '校园招聘' in text else ''
        yield (m[1].strip(),city,m[3] if name=='爱协生' else '',kind),bool(len(block.strip())>55 and re.search(r'岗位职责|工作职责|任职要求|岗位要求|职位描述|任职资格|1、',block))

def expansion(d):
    name=d['name']
    if not d.get('expanded'):return
    link,body=d['expanded']
    if urlsplit(link).hostname!=urlsplit(d['url']).hostname or t.CLOSED.search(body[:180]):return
    patterns={
        '歌尔股份':r'^([^\n]+)\n[^\n]*招聘(?:若干|\d+)人([^\n]+)\n'+DATE+r'更新\n工作职责',
        '地平线':r'^([^\n]+)\n([^\n]+?市)招聘[^\n]*\n[^\n]+更新\n工作职责',
        'TCL华星':r'^([^\n]+)\n[^\n]*?(惠州市|深圳市|上海市|武汉市|苏州市|广州市)[^\n]*\n[^\n]+更新\n工作职责',
        '芯网动力':r'^([^\n]+)\n(?:校招|社招)\n([^\n]+)\n(?:[^\n]*\n){4,6}岗位职责',
        '匠芯创科技':r'^([^\n]+)\n[^\n]+\n([^\n]+)\n职位描述',
        '赛昉科技':r'^([^\n]+)\n工作地点\n([^\n]+)\n收起\s+岗位职责',
        '裕太微电子':r'^([^\n]+)\n[^\n]+\n([^\n]+)\n[^\n]+\n发布时间：[^\n]+\n岗位职责',
    }
    if name=='华大九天':
        m=re.search(r'(?m)^([^\n]+)\s+说明：',body)
        if not m or len(body[m.end():])<70:return
        row=re.search(r'(?m)^('+re.escape(m[1])+r')\n([^\n]+)',d['text'])
    elif name in patterns:
        row=re.search(patterns[name],body,re.M)
        if not row or len(body[row.end():].strip())<70:return
    else:return
    if not row or row[1] not in d['text'] or not re.search('上海|深圳|北京|成都|南京|广州|惠州|武汉|济南|珠海',row[2]):return
    city=row[2]
    if name=='歌尔股份' and '数字设计/数字验证方向-上海' in body:city='上海'
    return row[1],city,'',''

def analyze(d):
    url=d['url'];name=d['name'];text=d.get('text','')
    cards=dict(d.get('cards',[]))
    rows=list(beisen(text)) if '分享列表全部' in text else []
    total=boards.total(text)
    count=len(rows) or len(cards) or (0 if total==0 else None)
    if name=='德州仪器' and not cards:total=None
    if '分享列表全部' in text:
        part=text.split('分享列表全部')[-1].split('热招职位')[0]
        # Count rows even when location is omitted or outside China.
        count=len(re.findall(r'(?m)^(?:校园招聘|社会招聘|实习生招聘|实习招聘)$',part)) or count
    elif name=='芯网动力':
        part=text.split('个职位')[-1]
        rows=[(title,city,'',project) for title,project,city in re.findall(r'(?m)^([^\n]+)\n(校招|社招)\n([^\n]+)',part)]
        count=len(rows) or None
    elif name=='汇川技术':
        rows=[(title,city,date,'校招') for title,city,date in re.findall(r'(?m)^(【[^\n]*校招[^\n]+)\n[\s\S]{0,110}?工作地点\n([^\n]+)\n学历要求\n[^\n]+\n发布时间\n('+DATE+')',text)]
        count=len(cards) or text.count('发布时间\n') or None
        if cards:rows=[]
    elif name=='赛昉科技':
        count=text.count('\n工作地点\n') or None
    elif name=='乐鑫科技':
        m=re.search(r'找到 (\d+) 个职位',text)
        total=int(m[1]) if m else None
        count=len(set(re.findall(r'(?m)^([^\n]+实习生[^\n]*)\n日常实习\n',text))) or None
    elif name in ('Arm','新思科技'):
        # Keep out the unrelated recommendations appended below the result list.
        count=len(cards) or None
        if name=='Arm':
            m=re.search(r'(\d+) results found',text)
            total=int(m[1]) if m else None
    embedded=list(inline(name,text)) if name in INLINE else []
    embedded=list(dict.fromkeys(embedded))
    if embedded:
        rows=[fields for fields,ok in embedded]
        count=len(rows)
    items={}
    def add(link,fields,body='',direct=True):
        j=role(name,link,fields,body,direct)
        if j:
            old=items.get(j['id'])
            if old and old['published'] and not j['published']:
                j.update(published=old['published'],date_note=old['date_note'])
            items[j['id']]=j
    for fields in rows:add(url,fields,direct=False)
    for u,l in cards.items():
        fields=card(u,l)
        if fields:add(u,fields)
    verified=sum(ok for fields,ok in embedded)
    if not cards and not rows and not d['details'] and ('/detail' in url or '#/job/' in url):
        fields=detail(url,text)
        if fields and LOC.search(fields[1]):
            verified=1
            count=1
            add(url,fields,text)
    examples=[]
    def evidence(link,title,city):
        if len(examples)<3:
            examples.append(dict(url=link,title=title[:100],location=city[:100]))
    if opened:=expansion(d):
        verified+=1
        link,body=d['expanded']
        evidence(link,*opened[:2])
        if name=='歌尔股份':
            add(link,opened,body.split('工作职责',1)[1].split('方向2')[0],link!=url)
    mobile=dict(d.get('mobile',[]))
    for u,body in d['details']:
        fields=detail(u,body)
        if u in cards and t.CLOSED.search(body[:220]):
            items={k:j for k,j in items.items() if j['url']!=u}
            continue
        if fields and u in mobile and u in cards and fields[0] in cards[u].splitlines():
            place=mobile_place(mobile[u],fields[0])
            if place:fields=(fields[0],place,fields[2],fields[3])
        if fields and not fields[1] and u in cards:
            brief=card(u,cards[u])
            if brief and brief[0]==fields[0]:fields=(fields[0],brief[1],fields[2],fields[3])
        if not fields or not (LOC.search(fields[1]) or (name=="Arm" and ", " in fields[1])):
            if '工作地点：' in body and '职位方向：' in body and len(body)>350:verified+=1
            continue
        verified+=1
        if mobile or name=='云天励飞':evidence(u,*fields[:2])
        if u in cards:
            items={k:j for k,j in items.items() if j['url']!=u}
            brief=card(u,cards[u])
            if brief: fields=(fields[0],fields[1],fields[2] or brief[2],fields[3]+' '+brief[3])
        add(u,fields,body.split('相关职位')[0],u!=url)
    level=4 if verified else 3 if count and d['pages']>1 else 2 if count else 1 if text and re.search('校招|招聘|职位|careers|openings|jobs',text,re.I) else 0
    if d.get('error') and not verified:level=0
    if '未找到页面' in text or '页面不存在' in text or '仅企业主页' in d.get('error',''):level=0
    if name=='睿思芯科' and not count:level=0
    stats=dict(level=level,read=count,total=total,pages=d['pages'],details=verified,
               checked=d['at'][:10],error=d.get('error','') or ('未核实招聘入口' if level==0 else ''))
    if examples:stats['examples']=examples
    return list(items.values()),stats
