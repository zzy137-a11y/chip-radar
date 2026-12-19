"""Build a static site and persist the public job database. No local browser/scheduler."""
import argparse, json, shutil, os
from pathlib import Path
from src import tracker
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent

def build():
    state = tracker.read('data/state.json', {'jobs': tracker.read('data/seed.json', []), 'report': [], 'run_message': '初始历史资料；尚未执行云端采集。'})
    tracker.render(state)
    site = ROOT / 'site'
    site.mkdir(exist_ok=True)
    shutil.copyfile(ROOT/'dashboard.html', site/'index.html')
    shutil.copyfile(ROOT/'web/audit.html',site/'audit.html')
    (site/'.nojekyll').touch()
    helper = ROOT / 'edge-helper'
    if helper.is_dir():
        with ZipFile(site/'chip-radar-edge.zip','w',ZIP_DEFLATED) as package:
            for name in ('manifest.json','index.html','library.html','style.css','app.js','parser.js','icon.png','使用说明.txt'):
                package.write(helper/name, 'edge-helper/'+name)
    (site/'jobs.json').write_text(json.dumps({'jobs': state['jobs'], 'graduates': state.get('graduates',[]), 'last_attempt': state.get('last_attempt'), 'last_success': state.get('last_success')}, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Built website:', len(state['jobs']), 'records')

def publish_snapshot():
    """Publish reviewed changes immediately. Scheduled and manual runs still crawl."""
    from scripts.local_feed import import_jobs
    state=tracker.read('data/state.json',{'jobs':[]})
    rows=tracker.read('boss.json',[])
    before=len(state['jobs'])
    tracker.merge(state['jobs'],list(import_jobs(rows,tracker.job)))
    state['jobs'].sort(key=lambda j:j.get('published',''),reverse=True)
    release=tracker.read('config/config.json',{})['release']
    message=release['version']+' · '+release['summary']
    event=os.getenv('GITHUB_EVENT_PATH')
    if event:
        commit=json.loads(Path(event).read_text('utf8')).get('head_commit') or {}
        if commit.get('message','').startswith('同步 BOSS 直聘'):
            state['new_count']=len(state['jobs'])-before
            message='同步 BOSS 直聘本机核实记录，新增 '+str(state['new_count'])+' 条，保留历史。'
    state['deployment']=tracker.now().strftime('%Y-%m-%d %H:%M:%S')+' 北京时间 · '+message
    tracker.save('data/state.json',state)
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf8') as f:
            print('## 芯职雷达更新说明',state['deployment'],sep='\n\n',file=f)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--update', action='store_true', help='Read sources then build')
    args = p.parse_args()
    if args.update:
        if os.getenv('GITHUB_EVENT_NAME')=='push':
            publish_snapshot()
        else:
            if os.getenv('RADAR_BROWSER'):
                from src.monitoring import depth
                depth.refresh()
            tracker.update()
    build()
