#!/usr/bin/env python3
"""Configurable archive collection and auditable local reporting, Python stdlib only."""
import argparse,csv,html,json,math,re,statistics
from collections import Counter
from datetime import datetime,timedelta,timezone
from pathlib import Path
from archive import Client,scan,ident
TZ=timezone(timedelta(hours=8))
def stamp(s,end=False):
 d=datetime.fromisoformat(s)
 if len(s)==10 and end:d+=timedelta(days=1)
 if d.tzinfo is None:d=d.replace(tzinfo=TZ)
 return int(d.timestamp())
def deleted(p):
 return bool(p.get('removed_by_category') or p.get('author')=='[deleted]' or p.get('selftext',p.get('body','')) in ('[deleted]','[removed]'))
def local(t):return datetime.fromtimestamp(t,TZ).isoformat()
def write_csv(p,rows,fields=None):
 fields=fields or (list(rows[0]) if rows else ['id'])
 with Path(p).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader()
  for r in rows:w.writerow({k:("'"+str(v) if str(v).startswith(('=','+','-','@','\t','\r')) else v) for k,v in r.items()})
def classify(text,rules):
 return [name for name,terms in rules.items() if any(re.search(t,text,re.I) for t in terms)] or ['待人工分类']
def report(out,posts,comments,baseline,meta):
 out=Path(out);out.mkdir(parents=True,exist_ok=True)
 for name,rows in [('posts',posts),('comments',comments),('baseline',baseline)]:
  write_csv(out/(name+'.csv'),rows)
 payload=dict(posts=posts,comments=comments,baseline=baseline,meta=meta)
 (out/'data.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2))
 template=Path(__file__).with_name('report.html').read_text()
 (out/'report.html').write_text(template.replace('__DATA__',json.dumps(payload,ensure_ascii=False).replace('<','\\u003c')))
def run():
 a=argparse.ArgumentParser();a.add_argument('--config',required=True);a.add_argument('--out',required=True);a.add_argument('--cache',required=True);a.add_argument('--offline',action='store_true');a.add_argument('--refresh',action='store_true');args=a.parse_args()
 cfg=json.loads(Path(args.config).read_text());start=stamp(cfg['start']);end=min(stamp(cfg['end'],True),int(datetime.now(TZ).timestamp()))
 if start>=end:raise ValueError('日期区间无效')
 c=Client(args.cache,mode='offline' if args.offline else 'refresh' if args.refresh else 'normal',retries=cfg.get('retries',3))
 posts=[];comments=[];baseline=[]
 for sub in cfg['subreddits']:
  d,issues,h,ok=scan(c,'posts',sub.removeprefix('r/'),start,end,cfg.get('page_size',100),cfg.get('post_pages',0))
  ordinary=[p for p in d.values() if not deleted(p) and not p.get('stickied')]
  nums=[p['num_comments'] for p in ordinary if isinstance(p.get('num_comments'),(int,float))]
  baseline.append(dict(subreddit=sub,window_start=local(start),window_end=local(end),posts=len(ordinary),comments_median=statistics.median(nums) if nums else '',posts_per_day=len(ordinary)/((end-start)/86400),coverage='归档分页完成，Reddit覆盖率未知' if ok else '不足，'+','.join(issues),missing_comment_counts=len(ordinary)-len(nums)))
  for p in ordinary:
   text=p.get('title','')+' '+p.get('selftext','')
   hits=[k for k in cfg['keywords'] if k.casefold() in text.casefold()]
   if not hits:continue
   posts.append(dict(id=p['id'],subreddit=sub,time=local(p['created_utc']),title=p.get('title',''),score=p.get('score',0),num_comments=p.get('num_comments',''),heat=p.get('num_comments',0),keywords=' | '.join(hits),themes=' | '.join(classify(text,cfg.get('themes',{}))),relevance='关键词候选，待语义审核',source='Arctic Shift',url='https://www.reddit.com/r/'+sub+'/comments/'+p['id']+'/',body=p.get('selftext','')))
 posts.sort(key=lambda p:(p['heat'],p['score']),reverse=True)
 for p in posts[:cfg.get('comment_top',30)]:
  d,issues,h,ok=scan(c,'comments',p['id'],start,end,cfg.get('page_size',100),cfg.get('comment_pages',0))
  p['comment_coverage']='归档区间分页完成' if ok else '不足，'+','.join(issues)
  for x in d.values():
   if deleted(x):continue
   comments.append(dict(id=ident(x['id'],'comments'),post_id=p['id'],subreddit=p['subreddit'],time=local(x['created_utc']),score=x.get('score',0),categories=' | '.join(classify(x.get('body',''),cfg.get('comment_categories',{}))),body=x.get('body',''),source='Arctic Shift',url=p['url']+'_/'+ident(x['id'],'comments')+'/'))
 report(args.out,posts,comments,baseline,dict(config=cfg,cutoff=local(end),generated=local(datetime.now(TZ).timestamp()),notes='热度按归档评论数降序，同数按归档分数。关键词候选须人工语义审核。评论仅统计截止时间以前。归档互动数未必等于截止时数值。'))
 write_csv(Path(args.out)/'requests.csv',c.audit)
if __name__=='__main__':run()
