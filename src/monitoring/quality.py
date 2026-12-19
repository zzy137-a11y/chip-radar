"""Daily source evidence. Empty or incomplete lists never close jobs."""
from hashlib import sha256
import re
from urllib.parse import urlsplit
from src.analysis import directions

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


def audit_channels(current,previous):
    """Compare like-for-like board scopes, retaining last successful count."""
    for name,row in current.items():
        old=previous.get(name,{})
        by_url={v.get('url'):v for v in old.get('channels',[old])}
        for channel in row.get('channels',[row]):
            prev=by_url.get(channel['url'],{})
            count=channel['read']
            total=channel['total']
            failed=bool(channel['error']) or (count is None and (prev.get('read') is not None or prev.get('audit',{}).get('failures')))
            info=dict(level=channel['level'],count=count,total=total)
            base=prev.get('audit',dict(count=prev.get('read') or 0))
            audit=check(base,channel['checked'],info,failed)
            if count is not None and total is not None and count>total:
                audit['alerts'].append('读取数超过标注总数，需复查重复或范围变化')
            if prev.get('details') and not channel['details'] and count:
                audit['alerts'].append('本次未能验证详情地点')
            channel['audit']=audit

def monitor(state,track,observed,closed,day):
    """Use stable official URLs. Initial imports are baselines, never openings."""
    watch=state.setdefault('watch',{})
    old=watch.setdefault(track,{})
    events=watch.setdefault('events',[])
    evidence=watch.setdefault('evidence',{})
    for j in state.get(track,[]):
        if j.get('official') and j.get('source','').startswith('官网'):
            old.setdefault(sha256(j['official'].encode()).hexdigest()[:20],snapshot(j))
    seen={}
    for j in observed:
        if j.get('official') and j.get('location') and j.get('source','').startswith('官网'):
            seen[sha256(j['official'].encode()).hexdigest()[:20]]=snapshot(j)
    ended={sha256(u.encode()).hexdigest()[:20] for u in closed}
    for key in ended & old.keys():
        seen[key]=old[key]
    for key,item in seen.items():
        prev=old.get(key)
        name=item['company']
        log=evidence.setdefault(name,dict(days=[],events=[]))
        log['days']=sorted(set(log['days']+[day]))[-30:]
        change=''
        if key in ended:
            if prev and not prev.get('ended'):change='下架'
            item=dict(item,ended=True)
        elif prev and prev.get('ended'):
            continue
        elif not prev:
            change='新增'
        else:
            for field in ('published','deadline'):
                if not item[field]:item[field]=prev[field]
            if item!=prev:change='变更'
        old[key]=item
        if change:
            log['events']=sorted(set(log['events']+[change]))
            fields={'title':'职位','location':'地点','published':'发布日期','deadline':'截止日期'}
            diff='，'.join(label+' '+(prev[k] or '未公开')+' → '+item[k] for k,label in fields.items() if prev[k]!=item[k]) if change=='变更' else ''
            events.append(dict(day=day,track=track,event=change,company=name,title=item['title'],diff=diff,url=item['url']))
    watch['events']=events[-200:]

def snapshot(j):
    return dict({k:j.get(k,'') for k in ('company','title','location','published','deadline')},
                url=j['official'],ended=j.get('status')=='已结束')

def proven(log):
    return len(log.get('days',[]))>=3 and {'新增','变更','下架'}<=set(log.get('events',[]))
