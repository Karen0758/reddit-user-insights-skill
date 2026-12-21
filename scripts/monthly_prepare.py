"""Prepare fixed-window monthly cohorts for decision_report.py."""
import argparse,json,re
from pathlib import Path
from datetime import datetime,timezone,timedelta
from decision_report import code,norm
from research import deleted,local
def run():
 a=argparse.ArgumentParser();a.add_argument('--source',required=True);a.add_argument('--raw',required=True);a.add_argument('--out',required=True);a.add_argument('--start',required=True);a.add_argument('--end',required=True);a.add_argument('--communities',nargs='+',required=True);x=a.parse_args()
 base=json.loads(Path(x.source).read_text());rules=json.loads((Path(__file__).parents[1]/'references/decision-taxonomy.json').read_text());out=Path(x.out);out.mkdir(parents=True,exist_ok=True)
 retained={p['id']:p for p in base['posts']};cohort=set();status={}
 for f in Path(x.raw).glob('*.json'):
  try:r=json.loads(f.read_text())
  except (ValueError,OSError):continue
  if not isinstance(r,dict) or not all(k in r for k in ('month','subreddit','data','complete')):continue
  if not x.start<=r['month']<=x.end or r['subreddit'] not in x.communities:continue
  status[(r['month'],r['subreddit'])]=r['complete']
  for p in r['data'].values():
   t=p.get('title','')+'\n'+p.get('selftext','')
   if deleted(p) or p.get('stickied') or p.get('title','').startswith(('[Workflow]','[TLDR]')):continue
   multi=re.search(r'multi[- ]agent|multiple agents|several agents|two agents|other agents|between agents|across agents|shared (memory|context)|cross[- ](agent|tool)|subagents?|handoff|hand.off',t,re.I)
   context=re.search(r'memor|context|state|handoff|hand.off|shar|coordinat',t,re.I)
   if not(multi and context):continue
   k=p['id'];cohort.add(k)
   if k not in retained:retained[k]=dict(id=k,subreddit=p['subreddit'],time=local(p['created_utc']),title=p.get('title',''),body=p.get('selftext',''),score=p.get('score',0),num_comments=p.get('num_comments',0),url='https://www.reddit.com/r/'+p['subreddit']+'/comments/'+k+'/',comment_coverage='未补采评论',relevance='统一观察窗内文本候选，待语义复核')
 seen=set()
 for k,p in list(retained.items()):
  n=norm(p['body'])
  if len(n)>100 and n in seen:retained.pop(k);cohort.discard(k)
  else:seen.add(n)
 months=[];m=datetime.strptime(x.start,'%Y-%m');end=datetime.strptime(x.end,'%Y-%m')
 while m<=end:
  month=m.strftime('%Y-%m');ps=[p for k,p in retained.items() if k in cohort and p['time'].startswith(month)];jobs={}
  for label in rules['jobs']:
   n=sum(any(h['label']==label for h in code(p['title']+'\n'+p['body'],{'jobs':rules['jobs']})['jobs']) for p in ps)
   jobs[label]=dict(count=n,share=n/len(ps) if ps else None)
  good=sum(status.get((month,s),False) for s in x.communities);months.append(dict(month=month,n=len(ps),success=good,expected=len(x.communities),complete=good==len(x.communities),partial_month=False,post_ids=[p['id'] for p in ps],jobs=jobs))
  m=datetime(m.year+(m.month==12),1 if m.month==12 else m.month+1,1)
 base['posts']=sorted(retained.values(),key=lambda p:(p['num_comments'],p['score']),reverse=True);base['meta']['config']['start']=x.start+'-01'
 (out/'source.json').write_text(json.dumps(base,ensure_ascii=False))
 (out/'monthly-analysis.json').write_text(json.dumps(dict(months=months,cohort_ids=sorted(cohort),definition='固定社区、固定月初窗口，本地规则筛选候选，非整月全量'),ensure_ascii=False))
 print(len(retained),'retained posts',len(cohort),'fixed-window candidates')
if __name__=='__main__':run()
