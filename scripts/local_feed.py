"""Validate the only fields allowed to leave the personal browser."""
import re
from src.collectors import platforms

FIELDS = ('company','title','location','published','url','first_seen','last_seen','status')


def public_row(j):
    row = {k:j.get(k,'') for k in FIELDS}
    if not all(isinstance(v,str) for v in row.values()):
        return
    if not platforms.boss_detail(row['url']) or row['location'] not in ('深圳','上海'):
        return
    if '实习' not in row['title'] or not row['company'] or row['company']=='未标明公司':
        return
    if any(len(row[k])>90 or re.search(r'[@<>:\r\n]|\d{7}|微信|电话|https?',row[k],re.I)
           for k in ('title','company')):
        return
    if row['status'] not in ('已结束','待核实'):
        return
    if any(not re.fullmatch(r'\d{4}-\d\d-\d\d',row[k])
           for k in ('first_seen','last_seen','published') if k!='published' or row[k]):
        return
    return row


def import_jobs(rows,job):
    for item in rows:
        row=public_row(item)
        if not row:
            continue
        obj=job(row['company'],row['title'],row['location'],row['published'],'',
                row['url'],'BOSS直聘',status=row['status'])
        if obj:
            obj.update(first_seen=row['first_seen'],last_seen=row['last_seen'])
            yield obj
