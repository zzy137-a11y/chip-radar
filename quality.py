"""Daily source evidence. Empty or incomplete lists never close jobs."""
from hashlib import sha256
import re
from urllib.parse import urlsplit
import directions

def measure(url,text,cards,total,multi):
    host=urlsplit(url).hostname
    titles={}
    if '分享列表全部' in text:
        part=text.split('分享列表全部',1)[1].split('热招职位')[0]
        for i,m in enumerate(re.finditer(r'(?m)^([^\n]+)\n[^\n]*招聘\n([^\n]+)\n([^\n]+)',part)):
            titles[i]=m.groups()
    else:
        for u,label in cards:
            if urlsplit(u).hostname!=host or not re.search(r'#/job/|/position/[^/]+/detail',u): continue
            lines=[x.strip() for x in label.splitlines() if x.strip() not in ('急','热','急招','热招','置顶','')]
            if lines: titles[u]=lines[:3]
    projects={sha256(u.encode()).hexdigest()[:12] for u,l in cards
              if urlsplit(u).hostname==host and re.search(r'intern/|/jobs\?project=',u) and '实习' in l}
    review=sum(1 for lines in titles.values() if '实习' in ''.join(lines) and
               re.search(r'硬件|芯片|半导体|处理器|集成电路',lines[0]) and not directions.candidate(lines[0]))
    return dict(level=3 if multi and titles else 2 if titles else 1,count=len(titles) if titles or total==0 else None,
                total=total,projects=sorted(projects),review=review)

def check(previous,day,info,failed):
    old=previous or {}
    current=dict(old)
    current.update(day=day,alerts=[])
    alerts=current['alerts']
    last=old.get('day')
    current['failures']=((old.get('failures',0)+int(last!=day)) or 1) if failed else 0
    if current['failures']>=3: alerts.append('连续至少三次跨日采集失败')
    if failed:
        alerts.append('本轮读取失败')
        return current
    if not info: return current
    current['level']=max(old.get('level',0),info['level'])
    count=info.get('count')
    total=info.get('total')
    if count is not None:
        if old.get('count',0)>=10 and count*2<=old['count']: alerts.append('可读职位数下降至少一半')
        current['count']=count
    if total is not None and (count or 0)<total: alerts.append(f'疑似漏页，读取 {count or 0}/{total}')
    if 'projects' in info:
        if 'projects' in old and set(info['projects'])-set(old['projects']): alerts.append('发现新实习项目链接')
        current['projects']=sorted(set(old.get('projects',[]))|set(info['projects']))
    if info.get('review'): alerts.append(f"{info['review']} 条宽泛实习标题需复核关键词")
    return current

def history(old,jobs,closed,day):
    """Only positive sightings and explicit closures count as evidence."""
    result=dict(old)
    closed_keys={sha256(u.encode()).hexdigest()[:20] for u in closed}
    for k,entry in old.items():
        if k in closed_keys and not entry['ended']:
            result[k]=dict(entry,event='下架',day=day,ended=True)
    for j in jobs:
        if not j.get('official') or not j.get('location') or not j.get('source','').startswith('官网'): continue
        key=sha256(j['official'].encode()).hexdigest()[:20]
        prev=old.get(key,{})
        sig=sha256(str([j.get(k) for k in ('title','location','deadline','published')]).encode()).hexdigest()[:16]
        ended=j['official'] in closed or j.get('status')=='已结束'
        event='复查' if ended and prev.get('ended') else '下架' if ended else '新增' if not prev else '变更' if sig!=prev['sig'] or prev['ended'] else '复查'
        result[key]=dict(day=day,sig=sig,ended=ended,event=event,company=j['company'])
    return result
