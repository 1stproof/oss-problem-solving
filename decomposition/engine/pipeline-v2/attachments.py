"""Deterministic source attachment, with explicit unresolved evidence.

No recovery manifests or model receipts supply attachment decisions. Existing
semantic nodes/definitions remain available as cached upstream structure.
"""
import re,hashlib
RESULTS={'theorem','lemma','proposition','corollary','claim','observation','fact'}
REF=re.compile(r'\\(?:[cC]ref|[aA]utoref|ref|eqref)\*?\s*\{([^}]+)\}')
def mask(text):
 from legacy_document import mask as upstream_mask
 return upstream_mask(text)
def cut(d,s):return d['files'][s['file']]['text'][s['start']:s['end']]
def argument(s,i,left='{',right='}'):
 while i<len(s) and s[i].isspace():i+=1
 if i>=len(s) or s[i]!=left:return '',i
 start=i+1;depth=1;i+=1
 while i<len(s):
  if s[i]==left and (i==0 or s[i-1]!='\\'):depth+=1
  if s[i]==right and s[i-1]!='\\':
   depth-=1
   if depth==0:return s[start:i],i+1
  i+=1
 return '',start-1

def union(spans):
 out=[]
 for s in sorted(spans,key=lambda s:(s['file'],s['start'],s['end'])):
  s={k:s[k] for k in ('file','start','end')}
  if out and out[-1]['file']==s['file'] and s['start']<=out[-1]['end']:out[-1]['end']=max(out[-1]['end'],s['end'])
  else:out.append(s)
 return out

def resolve(header,nodes):
 labels={v.strip() for m in REF.finditer(header) for v in m.group(1).split(',')}
 # Custom reference commands in an explicitly named title can still supply an
 # exact literal label. Never apply this inference to the proof body.
 known_labels={v for n in nodes for v in n.get('labels',[])}
 labels.update(m.group(1).strip() for m in re.finditer(r'\\[A-Za-z@]+\s*\{([^{}]+)\}',header) if m.group(1).strip() in known_labels)
 if labels:
  hits={n['id'] for n in nodes if labels&set(n.get('labels',[]))}
  # Unresolved labels or duplicate labels cannot silently become proximity.
  known={v for n in nodes for v in n.get('labels',[]) if v in labels}
  return hits,known==labels
 hits={n['id'] for n in nodes if n.get('number') and re.search(r'\b'+n['kind']+r's?\s*[~\s{]*'+re.escape(str(n['number']))+r'(?![\d.])',header,re.I)}
 return hits,bool(hits)

# A proof titled "X implies Y" proves Y from X: it belongs to Y only (X is cited by Y's proof).
# The one implication resolver for every proof title: environment options, styled run-in headers,
# declared Subproof environments and the mechanical prepass.
IMPLIES=re.compile(r'\bimpl(?:y|ies)\b|\\(?:Longrightarrow|Rightarrow|implies)\b|=>')
# The consequent names a result when it carries a reference (not \eqref) or a result word with a number.
# '(ii) implies (iii)' names parts of one result: the whole title then names that result, as before.
NAMES_RESULT=re.compile(r'\\(?!eqref)[A-Za-z]*ref\*?\s*\{|\b(?:theorems?|thms?|lemmas?|lems?|propositions?|props?|corollar(?:y|ies)|cors?|claims?)\.?[\s~]*\d',re.I)
def consequent(title):
 """The text after the last implication when it names a result, else None."""
 cuts=[m.end() for m in IMPLIES.finditer(title or '')]
 if cuts and NAMES_RESULT.search(title[cuts[-1]:]):return title[cuts[-1]:]
 return None
def proved_part(title,known_labels=()):
 """The part of title that names what the proof proves: the consequent of an implication between
 results ('Theorem A implies Theorem 2' -> 'Theorem 2'), otherwise the whole title. The consequent
 is resolved on its own: a printed number or an unknown label never hands the proof to the premise."""
 c=consequent(title)
 return title if c is None else c
def title_targets(header,nodes):
 """resolve(), with an implication title resolved on its consequent alone; an unresolved
 consequent stays incomplete (pending) and never falls back to the premise."""
 c=consequent(header)
 if c is None:return resolve(header,nodes)
 proved,ok=resolve(c,nodes)
 return proved,ok and bool(proved)

def extract(d):
 nodes=[n for n in d['nodes'] if n['kind'] in RESULTS];byid={n['id']:n for n in nodes};found={n['id']:[] for n in nodes};pending=[];corrections=[]
 def add(target,s,method,header=''):
  if any(s['file']==a['file'] and max(a['start'],s['start'])<min(a['end'],s['end']) for a in byid[target]['spans']):
   pending.append({'targets':[target],'span':s,'reason':'proof overlaps statement'});return
  found[target].append({'span':s,'method':method,'header':header})
 for file in d.get('active_files',d['files']):
  raw=d['files'][file]['text'];src=mask(raw);units=[];envs={'proof','pf','pr','claimproof'}
  # Custom environments qualify only by a proof implementation, not by name alone.
  for m in re.finditer(r'\\(?:newenvironment|renewenvironment)\*?\s*\{([^}]+)\}',src):
   begin,end=argument(src,m.end());finish,_=argument(src,end)
   if re.search(r'\\(?:proof|begin\s*\{proof\})',begin) and re.search(r'\\(?:endproof|end\s*\{proof\})',finish):envs.add(m.group(1))
  stack=[]
  for m in re.finditer(r'\\(begin|end)\s*\{([^}]+)\}',src):
   name=m.group(2)
   if name not in envs:continue
   if m.group(1)=='begin':stack.append((name,m.start(),m.end()))
   elif stack and stack[-1][0]==name:
    _,a,b=stack.pop();units.append((a,m.end(),b,'environment'))
  for name,a,b in stack:pending.append({'targets':[],'span':{'file':file,'start':a,'end':b},'reason':'unterminated proof environment'})
  # Primitive proof/endproof pairs; declarations in preamble are excluded.
  body=src.find(r'\begin{document}');body=body+16 if body>=0 else 0
  for m in re.finditer(r'\\proof\b',src[body:]):
   a=body+m.start();b=body+m.end()
   if any(x<=a<y for x,y,_,_ in units):continue
   end=re.search(r'\\endproof\b',src[b:])
   if end and not re.search(r'\\proof\b',src[b:b+end.start()]):
    qed=re.search(r'\\(?:qedhere|qed)\b',src[b:b+end.start()])
    units.append((a,b+(qed.end() if qed else end.end()),b,'macro'))
  for a,b,opening,kind in sorted(units):
   s={'file':file,'start':a,'end':b};header,hend=argument(src,opening,'[',']');hits,complete=title_targets(header,nodes)
   named=bool(header and re.search(r'proof|theorem|lemma|corollary|proposition|claim|ref',header,re.I))
   if named:
    if len(hits)==1 and complete:add(next(iter(hits)),s,'explicit-title',header)
    else:pending.append({'targets':sorted(hits),'span':s,'reason':'ambiguous or unresolved title','header':header})
    continue
   # Retain existing edges only for this exact source extent; named titles dominate.
   old=[p for p in d['nodes'] if p['kind']=='proof' and any(z['file']==file and z['start']==a and z['end']==b for z in p.get('spans',[]))]
   targets={p.get('proof_of') for p in old if p.get('proof_of') in byid}
   targets.update(e['target'] for p in old for e in p.get('dependencies',[]) if e.get('relation')=='scope' and e.get('target') in byid)
   if len(targets)==1:add(next(iter(targets)),s,'existing-edge',header);continue
   prior=[(z['end'],n) for n in nodes for z in n.get('spans',[]) if z['file']==file and z['end']<=a]
   if prior:
    end,n=max(prior,key=lambda x:x[0]);gap=src[end:a]
    if not gap.strip() or re.fullmatch(r'\s*(?:\\(?:par|noindent)\s*)*',gap):add(n['id'],s,'adjacent-custom',header);continue
   pending.append({'targets':sorted(targets),'span':s,'reason':'unattached proof unit'})
  # Explicit prose title followed by QED, bounded before any new result/proof/heading.
  for m in re.finditer(r'(?m)^[ \t]*(?:\\(?:noindent|textbf|textit|emph)\s*\{?\s*)?Proof\s+of\b[^\n]*',src):
   if any(a<=m.start()<b for a,b,_,_ in units):continue
   header=m.group();hits,complete=resolve(header,nodes)
   if len(hits)!=1 or not complete:continue
   tail=src[m.end():];end=re.search(r'\\(?:qedhere|qed|endproof)\b|\\hfill\s*\$?\\(?:Box|square)\b',tail)
   stop=re.search(r'\\(?:begin\s*\{(?:proof|theorem|lemma|proposition|corollary)|(?:sub)*section\b)|(?m:^\s*Proof\s+of\b)',tail)
   if end and (not stop or end.start()<stop.start()) and not re.search(r'without\s+proof|proof\s+(?:is\s+)?(?:omitted|deferred)',header+tail[:end.start()],re.I):add(next(iter(hits)),{'file':file,'start':m.start(),'end':m.end()+end.end()},'explicit-prose-qed',header)
   else:pending.append({'targets':sorted(hits),'reason':'prose proof lacks safe complete endpoint','header':header})
  headings=[]
  for m in re.finditer(r'\\(chapter|section|subsection|subsubsection|paragraph)\*?\s*(?=\{)',src):
   title,end=argument(src,m.end());headings.append((m.start(),end,m.group(1),title))
  for a,b,level,title in headings:
   if not re.search(r'\bproofs?\b',title,re.I):continue
   hits,_=resolve(title,nodes)
   if hits:pending.append({'targets':sorted(hits),'span':{'file':file,'start':a,'end':b},'reason':'section scope requires completeness judgment','header':title})
 # Retain upstream semantic proof spans not recognized lexically, but quarantine them
 # rather than silently losing them or using unverified entire sections.
 for p in d['nodes']:
  if p['kind']!='proof':continue
  for s in p.get('spans',[]):
   txt=mask(cut(d,s));m=re.match(r'\\begin\s*\{[^}]+\}',txt);title,_=argument(txt,m.end(),'[',']') if m else ('',0)
   hits,complete=resolve(title,nodes)
   old=p.get('proof_of')
   if hits and (old not in hits):corrections.append({'proof':p['id'],'old':old,'new':sorted(hits)})
   if old in byid and not any(x['span']['file']==s['file'] and x['span']['start']<=s['start'] and s['end']<=x['span']['end'] for v in found.values() for x in v):pending.append({'targets':[old],'span':s,'reason':'upstream nonstandard proof extent requires scope judgment'})
 return found,pending,corrections
