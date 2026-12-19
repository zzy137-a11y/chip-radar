"""Windows login task. Browser data and failure reports stay under LocalAppData."""
import json
import os
from pathlib import Path
import re

import subprocess
import sys
import time
import socket
from src import tracker as t
from scripts.local_feed import public_row
from src.collectors.platforms import boss_detail, links, Restricted

HOME=Path(os.environ.get('LOCALAPPDATA','.'))/'ChipRadar'
REMOTE='https://github.com/zzy137-a11y/chip-radar.git'
LIST='https://www.zhipin.com/web/geek/jobs'
SEEDS=['https://www.zhipin.com/job_detail/'+code+'.html' for code in
       ('90e5e4f71e990b210nx63t2-FFNU','cb4158125343905f0nxy3tS0EVFY')]


def write(name, obj):
    tmp=HOME/(name+'.tmp')
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2),'utf8')
    tmp.replace(HOME/name)


def git(*args, data=None):
    env=dict(os.environ,GCM_INTERACTIVE='never',GIT_TERMINAL_PROMPT='0')
    proc=subprocess.run([(HOME/'git-path.txt').read_text('utf-8-sig').strip(),*args],input=data,
                        capture_output=True,cwd=HOME/'sync.git',env=env,timeout=90,
                        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if proc.returncode:
        raise RuntimeError('Git '+args[0])
    return proc.stdout.decode('utf8').strip()


def publish(rows):
    # Bare repository. Never check out or execute remote code, or stage local files.
    path=HOME/'sync.git'
    path.mkdir(exist_ok=True)
    if not (path/'HEAD').exists():
        git('init','--bare')
    git('fetch','--depth=1',REMOTE,'refs/heads/main')
    base=git('rev-parse','FETCH_HEAD')
    old=json.loads(git('show',base+':boss.json')) if git('ls-tree',base,'boss.json') else []
    merged={r['url']:r for r in old if public_row(r)}
    for item in rows:
        r=public_row(item)
        if not r:
            continue
        prev=merged.get(r['url'],{})
        if prev.get('last_seen','')>r['last_seen']:
            continue
        r['first_seen']=prev.get('first_seen',r['first_seen'])
        r['published']=r['published'] or prev.get('published','')
        merged[r['url']]=r
    if list(merged.values())==old:
        return
    blob=git('hash-object','-w','--stdin',data=(json.dumps(list(merged.values()),ensure_ascii=False,indent=2)+'\n').encode())
    git('read-tree',base)
    git('update-index','--add','--cacheinfo','100644',blob,'boss.json')
    commit=git('-c','user.name=Chip Radar','-c','user.email=zzy137-a11y@users.noreply.github.com',
               'commit-tree',git('write-tree'),'-p',base,'-m',f'同步 BOSS 直聘 · 复核 {len(rows)} 条两地实习记录')
    git('push',REMOTE,commit+':refs/heads/main')


def visit(page,url):
    if not (url==LIST or boss_detail(url)) or not t.allowed(url):
        raise ValueError('访问规则未确认')
    resp=page.goto(url,wait_until='domcontentloaded',timeout=35000)
    if not resp or resp.status in (403,429):
        raise Restricted('访问受限')
    if resp.status>=400:
        return False
    page.wait_for_timeout(5000)
    text=page.locator('body').inner_text(timeout=5000)[:650]
    if re.search('安全验证|访问过于频繁|请完成验证|滑动验证|扫码登录|请先登录|登录/注册',text) or re.search('verify|passport|login|security-check',page.url):
        raise Restricted('需要登录或验证')
    return bool(text.strip()) and page.url.split('?')[0]==url


def collect():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        context=pw.chromium.launch_persistent_context(HOME/'Edge',channel='msedge',headless=True)
        try:
            page=context.new_page()
            found=[]
            if visit(page,LIST):
                cards=page.locator('a[href*="/job_detail/"]').evaluate_all(
                    'els=>els.map(a=>[a.href,a.innerText])')
                found=links(LIST,cards,t.category)
            known=(HOME/'links.txt')
            extra=known.read_text('utf-8-sig').splitlines() if known.exists() else []
            urls=[u for u in dict.fromkeys(found+extra+SEEDS) if boss_detail(u)]
            rows=[]
            for url in urls[:10]:
                if not visit(page,url):
                    continue
                jobs=t.parse_jobs(t.Page(page.content()),url,'BOSS直聘')
                for j in jobs:
                    if len(t.cities(j))!=1 or j['url']!=url:
                        continue
                    j['location']=next(iter(t.cities(j)))
                    row=public_row(j)
                    if row:
                        rows.append(row)
            return rows
        finally:
            context.close()


def notify():
    # Windows notification, no modal prompts.
    script="""Add-Type -AssemblyName System.Windows.Forms
    $n=New-Object System.Windows.Forms.NotifyIcon
    $n.Icon=[System.Drawing.SystemIcons]::Information
    $n.Visible=$true
    $n.ShowBalloonTip(8000,'芯职雷达','请打开 %LOCALAPPDATA%\\ChipRadar\\BOSS.lnk 检查登录或验证，关闭专用窗口后重试。','Info')
    Start-Sleep 10
    $n.Dispose()"""
    subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],
                   creationflags=subprocess.CREATE_NO_WINDOW,timeout=25)


def run():
    HOME.mkdir(parents=True,exist_ok=True)
    today=t.now().date().isoformat()
    done=HOME/'success.json'
    if done.exists() and json.loads(done.read_text('utf8'))==today:
        return 0
    pending=HOME/'pending.json'
    report={'time':t.now().isoformat(),'count':0}
    try:
        for attempt in range(4):
            try:
                with socket.create_connection(('www.zhipin.com',443),timeout=8):
                    break
            except OSError:
                if attempt==3:
                    raise
                time.sleep(15)
        if pending.exists():
            publish(json.loads(pending.read_text('utf8')))
            pending.unlink()
        rows=collect()
        if not rows:
            report['result']='未获取可核实详情，原有记录不变'
            return 2
        report['count']=len(rows)
        write('pending.json',rows)
        publish(rows)
        pending.unlink()
        write('success.json',today)
        report['result']='已同步'
        return 0
    except Restricted as e:
        report['result']=str(e)
        if '--test' not in sys.argv:
            notify()
        return 3
    except Exception as e:
        if type(e).__name__=='TargetClosedError':
            report['result']='专用浏览器被占用或已关闭'
            return 1
        report['result']=str(e) if type(e) is RuntimeError else type(e).__name__
        return 1
    finally:
        write('status.json',report)


if __name__=='__main__':
    if '--delay' in sys.argv:
        time.sleep(180)
    sys.exit(run())
