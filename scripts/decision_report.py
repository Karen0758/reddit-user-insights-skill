"""Evidence-backed exploratory coding. Text mentions are not verified adoption or personas."""
import argparse,json,re,html,hashlib,csv,gzip
from collections import Counter
from pathlib import Path
from research import write_csv
DIMS=['materials','jobs','solutions','boundaries','pain']
def norm(t):return re.sub(r'[^\w]+','',html.unescape(t).casefold())
def evidence(text,term):
 pattern=(term if any(x in term for x in ['.*','.{','|','(']) else re.escape(term))
 if term in ['RAG','MCP','git','ebook','kindle','epub','repo','commit','github','diary']:pattern=r'\b'+pattern+r'\b'
 m=re.search(pattern,text,re.I)
 if not m:return None
 a=max(0,text.rfind('\n',0,m.start()),text.rfind('. ',0,m.start())+1)
 b=text.find('\n',m.end());b=b if b!=-1 else min(len(text),m.end()+160)
 return text[max(a,m.start()-160):min(b,m.end()+200)].strip()
def code(text,rules):
 out={}
 for dim,labels in rules.items():
  out[dim]=[]
  for label,terms in labels.items():
   hits=[evidence(text,t) for t in terms];hits=[x for x in hits if x]
   if hits:
    q=hits[0]
    stance=('自述自建' if re.search(r"\bI (built|made|created|developed)|\bwe (built|made)|I.ve built",q,re.I) else
            '自述使用语境' if re.search(r"\bI (use|run|keep|store|tried)|\bwe (use|run|keep)|my (setup|workflow)|I.ve been using|we.ve been using",q,re.I) else
            '建议或设想语境' if re.search(r"\bshould|\bcould|\bwould|\btry |\bwhat if|\bconsider",q,re.I) else '未说明采用')
    out[dim].append(dict(label=label,quote=q,stance=stance,method='文本明确提及，待语义复核'))
 if 'jobs' in out:
  tool_names=set(x.casefold() for x in re.findall(r'\b(claude|codex|cursor|chatgpt|gemini|opencode|openclaw|grok|cline|copilot)\b',text,re.I))
  explicit=re.search(r'cross[- ]tool|across (different )?(tools|assistants)|between (different )?(tools|assistants)|switch(ing)? (AI )?tools|another (AI )?tool',text,re.I)
  if len(tool_names)<2 and not explicit:
   out['jobs']=[h for h in out['jobs'] if h['label']!='跨工具续接任务']
 return out
def build(source,out,taxonomy,raw=None):
 d=json.loads(Path(source).read_text());rules=json.loads(Path(taxonomy).read_text());out=Path(out);out.mkdir(parents=True,exist_ok=True)
 removed=[];posts=[];seen=set();comment_raw={}
 d['label_help']=json.loads((Path(__file__).parents[1]/'references/label-help.json').read_text())
 if raw:
  for f in Path(raw).glob('c_*.json'):
   for k,v in json.loads(f.read_text())[0].items():comment_raw[k]=v
 for p in d['posts']:
  n=norm(p['body'])
  if p['title'].startswith('[Workflow]') or (len(n)>100 and n in seen):
   removed.append(dict(id=p['id'],title=p['title'],reason='自动Workflow摘要' if p['title'].startswith('[Workflow]') else '格式归一后重复正文'));continue
  seen.add(n);p=dict(p);p['coding']=code(p['title']+'\n'+p['body'],rules)
  text=p['body'];p['disclosure']='作者介绍自己的方案' if re.search(r"I (built|made|created|develop)|I'm (one of the|the) (developer|founder)|disclosure|we.ve been (building|working on)",text,re.I) else '未识别到自荐声明'
  posts.append(p)
 ids={p['id'] for p in posts};comments=[];bots=[]
 for c in d['comments']:
  if c['post_id'] not in ids:continue
  r=comment_raw.get(c['id'],{});c=dict(c);c['author']=r.get('author',c.get('author','未知'))
  if c['author'].lower()=='automoderator' or 'I am a bot, and this action was performed automatically' in c['body']:
   bots.append(dict(id=c['id'],post_id=c['post_id'],reason='自动版务'));continue
  c['coding']=code(c['body'],rules);c['disclosure']='可能含自荐' if re.search(r'I (built|made|created)|my (tool|project|app|server)',c['body'],re.I) else '未识别自荐'
  comments.append(c)
 for i,p in enumerate(posts,1):p['rank']=i
 d.update(posts=posts,comments=comments,taxonomy=rules,revision=dict(removed=removed,bots=bots,old_posts=len(d['posts'])))
 if raw and (Path(raw)/'monthly-analysis.json').exists():
  d['monthly_analysis']=json.loads((Path(raw)/'monthly-analysis.json').read_text())
 d['meta']['analysis_note']='按文本证据初步编码，标签可重叠，不代表真实用户画像或产品采用。未提及不等于无需求。当前采样针对多Agent，无法比较全部知识管理市场。互动权重为命中帖子归档评论数占比，不代表对应分类评论的真实占比。'
 (out/'decision-data.json').write_text(json.dumps(d,ensure_ascii=False,indent=2))
 records=[]
 for kind,items in [('原帖',posts),('评论',comments)]:
  for x in items:
   for dim,hits in x['coding'].items():
    for h in hits:records.append(dict(unit=kind,id=x['id'],post_id=x.get('post_id',x['id']),dimension=dim,label=h['label'],evidence=h['quote'],url=x['url'],status=h['method'],stance=h['stance']))
 write_csv(out/'coding-evidence.csv',records)
 write_csv(out/'revision-excluded.csv',removed+bots)
 summaries=[]
 for dim,labels in rules.items():
  for label in labels:
   a=[p for p in posts if any(h['label']==label for h in p['coding'][dim])];total=sum(p['num_comments'] for p in posts)
   summaries.append(dict(dimension=dim,label=label,post_count=len(a),post_share=len(a)/len(posts),archive_comment_weight=sum(p['num_comments'] for p in a)/total if total else 0,self_reported_use_posts=sum(any(h['label']==label and h['stance'] in ('自述自建','自述使用语境') for h in p['coding'][dim]) for p in posts),comment_count=sum(any(h['label']==label for h in c['coding'][dim]) for c in comments)))
 write_csv(out/'decision-summary.csv',summaries)
 template=Path(__file__).with_name('decision.html').read_text();(out/'report.html').write_text(template.replace('__DATA__',json.dumps(d,ensure_ascii=False).replace('<','\\u003c')))
 print('posts',len(posts),'comments',len(comments),'excluded',len(removed),'bots',len(bots),'evidence',len(records))
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--source',required=True);a.add_argument('--out',required=True);a.add_argument('--taxonomy',default=str(Path(__file__).parents[1]/'references/decision-taxonomy.json'));a.add_argument('--raw');x=a.parse_args();build(x.source,x.out,x.taxonomy,x.raw)
