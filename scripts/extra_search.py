#!/usr/bin/env python3
"""Append optional third-party search candidates to an existing research report."""
import argparse, json, os, re, urllib.parse, urllib.request, urllib.error
from datetime import datetime, timezone
from pathlib import Path
from research import report

PROVIDERS = {'scrapecreators': ('SCRAPECREATORS_API_KEY', 'https://api.scrapecreators.com/v1/reddit/search'), 'reddapi': ('REDDAPI_KEY', 'https://reddapi.dev/api/v1/search')}
def safe_url(item):
    u = item.get('permalink') or item.get('url') or ''
    if u.startswith('/r/'): u = 'https://www.reddit.com' + u
    x = urllib.parse.urlparse(u)
    if x.scheme == 'https' and x.hostname in ('reddit.com','www.reddit.com','old.reddit.com') and re.search(r'/comments/[a-z0-9]+', x.path): return 'https://www.reddit.com' + x.path
    return ''
def execute(provider, query, key):
    _, endpoint = PROVIDERS[provider]
    if provider == 'scrapecreators':
        req = urllib.request.Request(endpoint + '?' + urllib.parse.urlencode({'query':query,'filter':'posts','sort':'relevance','timeframe':'year'}), headers={'x-api-key':key,'Accept':'application/json'})
    else:
        req = urllib.request.Request(endpoint, data=json.dumps({'query':query,'limit':25}).encode(), headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=30) as res: data=json.load(res)
    if not isinstance(data,dict) or data.get('success') is False: raise ValueError('provider returned an unsuccessful response')
    rows = data.get('posts') if provider == 'scrapecreators' else (data.get('data') or {}).get('results')
    if not isinstance(rows,list): raise ValueError('unexpected response schema')
    return rows, data.get('credits_charged')
def main():
    p=argparse.ArgumentParser(); p.add_argument('--source',required=True); p.add_argument('--out',required=True); p.add_argument('--provider',choices=PROVIDERS,required=True); p.add_argument('--query',required=True); p.add_argument('--allow-paid-request',action='store_true'); a=p.parse_args()
    key=os.environ.get(PROVIDERS[a.provider][0]);
    if not key: p.error('set '+PROVIDERS[a.provider][0]+' locally before running')
    if not a.allow_paid_request: p.error('use --allow-paid-request to authorize one potentially billable request')
    payload=json.loads(Path(a.source).read_text()); rows,charged=execute(a.provider,a.query,key); existing={str(x['id']):x for x in payload['posts']}; added=0
    for row in rows:
        if not isinstance(row,dict): continue
        url=safe_url(row); match=re.search(r'/comments/([a-z0-9]+)',url)
        if not match: continue
        ident=match.group(1); prior=existing.get(ident)
        if prior:
            prior['source'] = ' | '.join(dict.fromkeys((prior.get('source','Arctic Shift')+' | '+a.provider).split(' | '))); continue
        timestamp=row.get('created_utc') or row.get('created')
        if isinstance(timestamp,(int,float)): timestamp=datetime.fromtimestamp(timestamp,timezone.utc).isoformat()
        elif not isinstance(timestamp,str): timestamp='未知'
        x=dict(id=ident,subreddit=str(row.get('subreddit','')).removeprefix('r/'),time=timestamp,title=row.get('title',''),body=row.get('selftext') or row.get('content') or '',score=row.get('score',row.get('upvotes',0)) or 0,num_comments=row.get('num_comments',row.get('comments','')),heat=0,keywords=a.query,themes='待人工分类',relevance='搜索候选，待核对正文与时间',url=url,source=a.provider,comment_coverage='未采集')
        payload['posts'].append(x);existing[ident]=x;added+=1
    meta=payload['meta'];meta.setdefault('supplemental_sources',[]).append({'provider':a.provider,'query':a.query,'retrieved_at':datetime.now(timezone.utc).isoformat(),'returned':len(rows),'added':added,'credits_charged':charged,'coverage':'单次搜索，未分页；不属于社区基线；时间范围待审核'})
    meta['notes'] += ' 补充来源为单次搜索候选，未分页，日期与相关性需审核，不纳入社区基线。'
    report(a.out,payload['posts'],payload['comments'],payload['baseline'],meta)
    print(json.dumps({'provider':a.provider,'returned':len(rows),'added':added,'credits_charged':charged},ensure_ascii=False))
if __name__=='__main__': main()
