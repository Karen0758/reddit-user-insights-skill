#!/usr/bin/env python3
"""Collect a fixed opening-days observation window each month, with local caching."""
import argparse,json
from pathlib import Path
from datetime import datetime,timezone,timedelta
from archive import Client,scan
def run():
 a=argparse.ArgumentParser();a.add_argument('--start',required=True,help='YYYY-MM');a.add_argument('--end',required=True,help='YYYY-MM');a.add_argument('--days',type=int,default=7);a.add_argument('--communities',nargs='+',required=True);a.add_argument('--cache',required=True);a.add_argument('--raw',required=True);a.add_argument('--page-size',default='auto');a.add_argument('--pages',type=int,default=0);a.add_argument('--retries',type=int,default=2);a.add_argument('--offline',action='store_true');x=a.parse_args()
 if not 1<=x.days<=28:raise ValueError('days must be 1–28')
 start=datetime.strptime(x.start,'%Y-%m');end=datetime.strptime(x.end,'%Y-%m')
 if start>end:raise ValueError('start after end')
 out=Path(x.raw);out.mkdir(parents=True,exist_ok=True);tz=timezone(timedelta(hours=8));c=Client(x.cache,mode='offline' if x.offline else 'normal',retries=x.retries)
 size=x.page_size if x.page_size=='auto' else int(x.page_size)
 current=start
 while current<=end:
  lo=int(current.replace(tzinfo=tz).timestamp());hi=min(lo+x.days*86400,int(datetime.now(tz).timestamp()))
  if hi<=lo:break
  for sub in x.communities:
   p=out/(current.strftime('%Y-%m')+'_'+sub+'.json')
   if p.exists() and json.loads(p.read_text()).get('complete'):continue
   rows,issues,windows,ok=scan(c,'posts',sub,lo,hi,size,x.pages,x.days)
   p.write_text(json.dumps(dict(month=current.strftime('%Y-%m'),subreddit=sub,start=lo,end=hi,days=x.days,data=rows,issues=issues,windows=windows,complete=ok),ensure_ascii=False))
   print(current.strftime('%Y-%m'),sub,len(rows),ok,issues,flush=True)
   if c.halt:break
  if c.halt:break
  current=datetime(current.year+(current.month==12),1 if current.month==12 else current.month+1,1)
 (out/'requests.json').write_text(json.dumps(c.audit,ensure_ascii=False))
if __name__=='__main__':run()
