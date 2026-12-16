"""Build a static site and persist the public job database. No local browser/scheduler."""
import argparse, json, shutil
from pathlib import Path
import tracker

ROOT = Path(__file__).resolve().parent

def build():
    state = tracker.read('state.json', {'jobs': tracker.read('seed.json', []), 'report': [], 'run_message': '初始历史资料；尚未执行云端采集。'})
    tracker.render(state)
    site = ROOT / 'site'
    site.mkdir(exist_ok=True)
    shutil.copyfile(ROOT/'dashboard.html', site/'index.html')
    (site/'.nojekyll').touch()
    (site/'jobs.json').write_text(json.dumps({'jobs': state['jobs'], 'last_attempt': state.get('last_attempt'), 'last_success': state.get('last_success')}, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Built website:', len(state['jobs']), 'records')

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--update', action='store_true', help='Read sources then build')
    args = p.parse_args()
    if args.update:
        tracker.update()
    build()
