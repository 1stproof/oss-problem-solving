"""Source-bound mathematical document. Standard library only; never executes TeX."""
from __future__ import annotations
import copy
import hashlib
import json
import re
from pathlib import Path
from difflib import SequenceMatcher
from functools import lru_cache

SCHEMA_VERSION = 'math21.document.v1'


def title_kind(title, kinds):
    """Theorem-title classifier: round7/extraction/source.title_kind (explicit precedence, no set order)."""
    global _SOURCE
    if _SOURCE is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location('_title_source', Path(__file__).resolve().parents[1] / 'round7/extraction/source.py')
        _SOURCE = importlib.util.module_from_spec(spec); spec.loader.exec_module(_SOURCE)
    return _SOURCE.title_kind(title, kinds)
_SOURCE = None
KINDS = {'parameter','conjecture','theorem','lemma','proposition','corollary','claim','fact','observation','definition','remark','example','proof','proof_step','notation','convention','context','bibliography','equation'}
ALIASES = {'thm':'theorem','lem':'lemma','prop':'proposition','cor':'corollary','def':'definition','defn':'definition','defi':'definition','rem':'remark','ex':'example','pf':'proof'}
ENV = re.compile(r'\\(begin|end)\s*\{([^}]+)\}')
LABEL = re.compile(r'\\label\s*\{([^}]+)\}')
REF = re.compile(r'\\(?:eqref|[cC]ref|[aA]utoref|ref)\*?\s*\{([^}]+)\}')
LAYOUT = set('begin end label ref eqref cref Cref autoref left right big Big bigg Bigg quad qquad text textrm textbf mathrm mathbf mathcal mathbb operatorname frac dfrac tfrac sqrt over under overline underline hat bar tilde vec sum prod int lim limits nolimits displaystyle textstyle scriptstyle scriptscriptstyle tag nonumber notag hspace vspace mbox mathop mathbin mathrel mathord mathopen mathclose mathpunct mathinner substack atop choose xymatrix'.split())
OPERATORS = set(r'\in \notin \to \mapsto \le \leq \ge \geq \ne \neq \subset \subseteq \supset \supseteq \cup \cap \times \cdot \ldots \cdots \dots \forall \exists \implies \iff \pm \mp \infty \emptyset \varnothing \sin \cos \log \exp \min \max \det \dim \ker'.split())

# Delimiters and common accents are layout, their arguments remain scanned.
LAYOUT.update('lVert rVert lvert rvert Vert vert ol widehat widetilde phantom hphantom vphantom'.split())
LAYOUT.update('mathsf mathit mathtt mathnormal mathfrak mathscr boldsymbol bm bf it rm sf tt cal frak boldmath unboldmath dot ddot breve check acute grave mathring'.split())

EXTRA_PRIMITIVES = set(r'\lfloor \rfloor \lceil \rceil \binom \dbinom \tbinom \gcd \lcm \deg \sup \inf \limsup \liminf \arg \Pr \ln \lg \tan \cot \sec \csc \arcsin \arccos \arctan \sinh \cosh \tanh \coth \mod \bmod \pmod \equiv \cong \approx \sim \simeq \propto \mid \nmid \parallel \nparallel \perp \oplus \otimes \land \lor \neg \lnot \setminus \backslash \uplus \vee \wedge \bigcup \bigcap \rightarrow \longrightarrow \leftarrow \longleftarrow \leftrightarrow \longleftrightarrow \Rightarrow \Leftarrow \Leftrightarrow \Longrightarrow \Longleftarrow \Longleftrightarrow \hookrightarrow \twoheadrightarrow \longmapsto'.split())

PROSE_WORDS=set('authors author the and or if then otherwise for all there exists where such that let we have by see proof end with without some any every therefore hence this these those is are was were be being been not thus as at to from into on of it its their them our ours which whose when whenever while also both either neither respectively since because using used denote denotes defined definition equal equals'.split())
PRIMITIVE_NAMES={token[1:] for token in OPERATORS|EXTRA_PRIMITIVES}
PRIMITIVE_GLYPHS=set('=+-*/<>≤≥≠∈∉→↦⇒⇔∪∩×·∀∃∞∅±')

def ordinary_symbol(symbol):
    return symbol in OPERATORS or symbol in EXTRA_PRIMITIVES or symbol in PRIMITIVE_NAMES or symbol in PRIMITIVE_GLYPHS or (symbol.startswith('\\') and symbol[1:] in LAYOUT) or symbol.lower() in PROSE_WORDS

def distinct(records):
    return list({json.dumps(x,sort_keys=True):x for x in records}.values())

MATHENV = {'equation','equation*','align','align*','alignat','alignat*','gather','gather*','multline','multline*','displaymath','math','eqnarray','eqnarray*'}

def sha(value):
    return hashlib.sha256(value if isinstance(value,bytes) else value.encode('utf-8','surrogateescape')).hexdigest()

def mask(text,stop_at_end=True):
    chars=list(text)
    # `\\` and `\%` are consumed as escapes first: a comment starts at a `%` after an even run of backslashes.
    for m in re.finditer(r'(?m)(?P<esc>\\[\\%])|%[^\r\n]*|\\begin\{comment\}.*?\\end\{comment\}|\\verb(?P<sep>[^A-Za-z\s]).*?(?P=sep)|\\begin\{verbatim\*?\}.*?\\end\{verbatim\*?\}',text,re.S):
        if m.group('esc'):continue
        chars[m.start():m.end()]=['\n' if c=='\n' else ' ' for c in m.group()]
    clean=''.join(chars)
    # TeX never reads past the document terminator. Preserve offsets and hashes.
    for m in re.finditer(r'\\iffalse\b.*?\\fi\b',clean,re.S):
        chars[m.start():m.end()]=['\n' if c=='\n' else ' ' for c in m.group()]
    clean=''.join(chars)
    end=re.search(r'\\end\s*\{document\}',clean)
    if end and stop_at_end:chars[end.start():]=['\n' if c=='\n' else ' ' for c in text[end.start():]]
    return ''.join(chars)

@lru_cache(maxsize=64)
def lexical_metadata(text):
    clean=mask(text)
    return clean,tuple((m.start(),m.end()) for m in re.finditer(r'\\[A-Za-z@]+',clean))

def span(doc,file,start,end):
    record=doc['files'][file];text=record['text']
    if not (0<=start<end<=len(text)):raise ValueError('invalid span')
    # Original byte offsets are exact because decoding uses surrogateescape.
    return {'file':file,'start':start,'end':end,'line_start':text.count('\n',0,start)+1,'line_end':text.count('\n',0,end-1)+1,'byte_start':len(text[:start].encode('utf-8','surrogateescape')),'byte_end':len(text[:end].encode('utf-8','surrogateescape')),'sha256':sha(text[start:end])}

def cut(doc,s):
    return doc['files'][s['file']]['text'][s['start']:s['end']]

@lru_cache(maxsize=64)
def math_ranges(text):
    """Conservative literal math inventory; unsupported syntax remains an audit issue."""
    clean=mask(text);out=[]
    pattern=r'(?<!\\)\$\$.*?(?<!\\)\$\$|(?<!\\)\$(?!\$).*?(?<!\\)\$|(?<!\\)\\\(.*?(?<!\\)\\\)|(?<!\\)\\\[.*?(?<!\\)\\\]'
    out.extend((m.start(),m.end()) for m in re.finditer(pattern,clean,re.S))
    for env in MATHENV:
        out.extend((m.start(),m.end()) for m in re.finditer(r'\\begin\{'+re.escape(env)+r'\}.*?\\end\{'+re.escape(env)+r'\}',clean,re.S))
    return sorted(set(out))

def candidates(doc,node):
    out=[]
    for s in node['spans']:
        text=cut(doc,s);clean=mask(text)
        ranges=[(max(a,s['start'])-s['start'],min(b,s['end'])-s['start']) for a,b in math_ranges(doc['files'][s['file']]['text']) if max(a,s['start'])<min(b,s['end'])]
        # Whole equation nodes may be nested in a display.
        if node['kind']=='equation':ranges=[(0,len(clean))]
        for a,b in ranges:
            part=clean[a:b];chars=list(part)
            for m in re.finditer(r'\\(?:text|textrm|textbf|mbox|operatorname|label|ref|eqref|cite|begin|end)\s*\{[^{}]*\}|\\ar(?:\x27)?(?:@(?:\{[^{}]*\}|[\w<>^_]+))?(?:\[[A-Za-z]+\])+',part):chars[m.start():m.end()]=' '*(m.end()-m.start())
            part=''.join(chars)
            # Adjacent capital letters with a script form one notation head
            # (e.g. SK_{a,b}); neither fragment is an independent symbol.
            for composite in re.finditer(r'(?<![A-Za-z\\])[A-Z]{2,}(?=\s*[_^])',part):
                start=s['start']+a+composite.start();end=s['start']+a+composite.end()
                out.append({'symbol':composite.group(),'evidence':span(doc,s['file'],start,end)})
                chars[composite.start():composite.end()]=' '*(composite.end()-composite.start())
            part=''.join(chars)
            for m in re.finditer(r'\\[A-Za-z@]+|[A-Za-z]',part):
                token=m.group()
                if token in OPERATORS or (token.startswith('\\') and token[1:] in LAYOUT):continue
                start=s['start']+a+m.start();end=s['start']+a+m.end()
                out.append({'symbol':token,'evidence':span(doc,s['file'],start,end)})
    unique={(x['symbol'],x['evidence']['file'],x['evidence']['start']):x for x in out}
    return list(unique.values())

def segment_proof(text,start,end):
    """v1: end sentence at .!? followed by whitespace outside math; each displayed
    source line ends a step. Keep every byte, including whitespace and TeX wrappers.
    Inline math and braces suppress sentence boundaries. No linguistic inference.
    """
    clean=mask(text);math=math_ranges(clean)
    inline={(a,b) for a,b in math if clean[a:a+2] not in ('$$',r'\[') and not clean.startswith('\\begin',a)}
    display=[(a,b) for a,b in math if (a,b) not in inline]
    boundaries={start,end}
    for a,b in display:
        if start<a<end:boundaries.add(a)
        if start<b<end:boundaries.add(b)
        for m in re.finditer('\n',clean[a:b]):
            if start<a+m.end()<end:boundaries.add(a+m.end())
    depth=0;math_index=0;math_end=-1
    for i in range(start,end):
        # Intervals are sorted and may overlap (e.g. a display containing an
        # equation). Track their union without rescanning the whole paper for
        # every character of every proof.
        while math_index<len(math) and math[math_index][0]<=i:
            math_end=max(math_end,math[math_index][1]);math_index+=1
        if i<math_end:continue
        if clean[i]=='{' and (i==0 or clean[i-1]!='\\'):depth+=1
        if clean[i]=='}' and (i==0 or clean[i-1]!='\\'):depth=max(0,depth-1)
        if clean[i] in '.!?' and not depth and (i+1==end or clean[i+1].isspace()):
            prefix=clean[start:i+1]
            if clean[i]=='.' and re.search(r'(?i)(?<![A-Za-z])(?:lem|thm|prop|cor|def|fig|eq|cf|etc|i\.e|e\.g)\.$',prefix):continue
            boundaries.add(i+1)
    points=sorted(boundaries)
    return [(a,b) for a,b in zip(points,points[1:]) if a<b]

def prepare(source_dir,paper_id='',version=''):
    root=Path(source_dir).resolve();files={}
    for p in sorted(root.rglob('*')):
        if p.is_file() and not p.is_symlink() and p.suffix.lower() in {'.tex','.ltx','.inc','.sty','.cls','.bbl','.bib','.txt'}:
            raw=p.read_bytes();text=raw.decode('utf-8','surrogateescape')
            files[p.relative_to(root).as_posix()]={'text':text,'sha256':sha(raw),'decoded_sha256':sha(text),'bytes':len(raw),'characters':len(text)}
    if not files:raise ValueError('no source files')
    doc={'schema_version':SCHEMA_VERSION,'paper_id':paper_id,'version':version,'files':files,'nodes':[],'issues':[],'segmentation_rule':'sentence-display-source-line-v1','semantics_complete':False,'alignment':[]}
    envkind={k:k for k in KINDS}|ALIASES
    for rec in files.values():
        for m in re.finditer(r'\\newtheorem\*?\s*\{([^}]+)\}(?:\s*\[[^]]+\])?\s*\{([^}]+)\}',mask(rec['text'])):
            kind=title_kind(m.group(2),KINDS)
            if kind:envkind[m.group(1)]=kind
    def add(file,a,b,kind,parent=None):
        node={'id':f'n{len(doc["nodes"])+1:05d}','kind':kind,'spans':[span(doc,file,a,b)],'labels':LABEL.findall(mask(files[file]['text'][a:b])),'dependencies':[],'provides':[],'uses':[],'ignored_symbols':[],'reviewed':False,'parent':parent}
        node['symbol_candidates']=candidates(doc,node);doc['nodes'].append(node);return node
    roots=[name for name,rec in files.items() if r'\begin{document}' in mask(rec['text'])]
    main=max(roots,key=lambda name:len(files[name]['text'])) if roots else next(iter(files))
    active=[];include_issues=[]
    def visit(name,chain=()):
        if name in chain:
            include_issues.append({'cause':'include_cycle','files':list(chain)+( [name])});return
        if name in active:return
        active.append(name)
        for m in re.finditer(r'\\(?:input|include)(?![A-Za-z@])\s*(?:\{([^}]+)\}|([^\s{}]+))',mask(files[name]['text'])):
            target=(m.group(1) or m.group(2)).strip()
            options=[str(Path(name).parent/target),str(Path(name).parent/(target+'.tex')),target,target+'.tex']
            child=next((x for x in options if x in files),None)
            if child:visit(child,chain+(name,))
            else:
                figure=Path(target).suffix.lower() in {'.pstex_t','.pdf_tex','.eps','.pdf','.png','.jpg','.ps'}
                include_issues.append({'cause':'figure_unavailable' if figure else 'include_unresolved','file':name,'target':target,**({'availability':'unavailable'} if figure else {})})
    visit(main)
    # Bibliography entries remain eligible semantic evidence even without input.
    active.extend(name for name in files if name not in active and Path(name).suffix.lower() in {'.bbl','.bib'})
    doc['main_file']=main;doc['active_files']=active;doc['issues'].extend(include_issues)
    for file in active:
        rec=files[file]
        text=rec['text'];clean=mask(text);limit=len(clean.rstrip());stack=[];units=[]
        for m in ENV.finditer(clean):
            name=m.group(2)
            if m.group(1)=='begin':stack.append((name,m.start(),m.end()))
            elif stack:
                ix=next((i for i in range(len(stack)-1,-1,-1) if stack[i][0]==name),None)
                if ix is None:continue
                _,a,body_start=stack.pop(ix);kind=envkind.get(name.rstrip('*'))
                if kind:units.append((a,m.end(),kind,body_start,m.start()))
                elif name in MATHENV:units.append((a,m.end(),'equation',body_start,m.start()))
        stack=[x for x in stack if x[0]!='document']
        if stack:doc['issues'].append({'cause':'unmatched_environment','file':file,'names':[x[0] for x in stack]})
        units.sort();occupied=[];previous=None
        for a,b,kind,body_a,body_b in units:
            # Nested units retained and linked; proof steps cover full proof body.
            parent=next((n['id'] for n in reversed(doc['nodes']) if n['spans'][0]['file']==file and n['spans'][0]['start']<=a and b<=n['spans'][0]['end']),None)
            node=add(file,a,b,kind,parent);occupied.append((a,b))
            if kind=='proof':
                node['proof_of']=previous
                for index,(x,y) in enumerate(segment_proof(text,body_a,body_b),1):
                    step=add(file,x,y,'proof_step',node['id']);step['step_number']=index
                node['body_span']=span(doc,file,body_a,body_b) if body_a<body_b else None
            elif kind in {'theorem','lemma','proposition','corollary','claim','fact','observation','example','remark'}:previous=node['id']
        # Every remaining source paragraph is a context node, including preamble.
        boundaries=sorted({0,limit,*[x for pair in occupied for x in pair]})
        for a,b in zip(boundaries,boundaries[1:]):
            if any(x<=a and b<=y for x,y in occupied):continue
            cursor=a
            for m in re.finditer(r'\n\s*\n',text[a:b]):
                end=a+m.end()
                if clean[cursor:end].strip():add(file,cursor,end,'context')
                cursor=end
            if clean[cursor:b].strip():add(file,cursor,b,'context')
    # Explicit result references resolve to the smallest labelled node. Unresolved
    # references remain first-class records rather than disappearing in prose.
    labels={}
    for node in doc['nodes']:
        for label in node['labels']:
            labels.setdefault(label,[]).append(node)
    doc['references']=[]
    for node in doc['nodes']:
        for s in node['spans']:
            for m in REF.finditer(mask(cut(doc,s))):
                for label in m.group(1).split(','):
                    choices=labels.get(label.strip(),[])
                    choices=sorted(choices,key=lambda x:sum(z['end']-z['start'] for z in x['spans']))
                    target=choices[0]['id'] if choices else None
                    evidence=span(doc,s['file'],s['start']+m.start(),s['start']+m.end())
                    doc['references'].append({'node':node['id'],'label':label.strip(),'target':target,'evidence':evidence})
                    if target and target!=node['id']:node['dependencies'].append({'target':target,'relation':'reference','evidence':evidence})
    doc['source_sha256']=sha(json.dumps({k:v['sha256'] for k,v in files.items()},sort_keys=True))
    return doc

def apply_reference_corrections(doc):
    """Apply unambiguous, exact-command label corrections as derived data."""
    for ref in doc.get('references',[]):
        if ref.get('resolution')=='source_correction':
            ref['label']=ref.pop('original_label');ref['target']=ref.pop('original_target')
            ref.pop('source_correction',None);ref.pop('resolution',None)
    for node in doc['nodes']:
        for edge in node['dependencies']:
            if edge.get('correction_kind')=='reference_label':
                edge['target']=edge.pop('original_target');edge.pop('source_correction',None);edge.pop('correction_kind',None)
    corrections={}
    for correction in doc.get('source_corrections',[]):
        e=correction.get('evidence',{})
        try:
            checked=span(doc,e['file'],e['start'],e['end'])
            if not typeset_evidence(doc,checked):continue
            original=REF.fullmatch(cut(doc,checked).strip());replacement=REF.fullmatch(correction['replacement'].strip())
        except (KeyError,TypeError,ValueError):continue
        if not original or not replacement or ',' in original.group(1) or ',' in replacement.group(1):continue
        key=(e['file'],e['start'],e['end']);label=replacement.group(1).strip()
        corrections.setdefault(key,{}).setdefault(label,[]).append(correction)
    labels={}
    for node in doc['nodes']:
        for label in node.get('labels',[]):labels.setdefault(label,[]).append(node)
    applied=0
    for ref in doc.get('references',[]):
        e=ref['evidence'];key=(e['file'],e['start'],e['end']);choices=corrections.get(key,{})
        if len(choices)!=1:continue
        label,records=next(iter(choices.items()));targets=labels.get(label,[])
        if not targets:continue
        size=min(sum(s['end']-s['start'] for s in n['spans']) for n in targets)
        targets=[n for n in targets if sum(s['end']-s['start'] for s in n['spans'])==size]
        if len(targets)!=1:continue
        target=targets[0]['id'];digest=sha(json.dumps(records[0],sort_keys=True));old=ref['target']
        ref.update(original_label=ref['label'],original_target=old,label=label,target=target,resolution='source_correction',source_correction=digest)
        for node in doc['nodes']:
            for edge in node['dependencies']:
                ee=edge.get('evidence',{})
                if edge.get('relation') in {'reference','navigation'} and edge.get('target')==old and (ee.get('file'),ee.get('start'),ee.get('end'))==key:
                    edge.update(original_target=old,target=target,correction_kind='reference_label',source_correction=digest)
        applied+=1
    return applied

def ensure_proof_steps(doc):
    """Number source-bound proof units discovered by semantic extraction too."""
    byid={n['id']:n for n in doc['nodes']};created=[];references=list(doc.get('references',[]))
    for child in doc['nodes']:
        if child.get('generated_by')=='proof-layout-v2':
            parent=byid.get(child.get('parent'),{})
            child['kind']='proof_step' if parent.get('kind')=='proof' else 'context'
    for proof in list(doc['nodes']):
        if proof['kind']!='proof' or 'body_span' in proof or 'body_spans' in proof:continue
        bodies=copy.deepcopy(proof['spans']);proof['body_spans']=bodies
        proof['body_span']=bodies[0] if len(bodies)==1 else None
        proof['proof_extent']='source_unit'
        index=0
        for body in bodies:
            text=doc['files'][body['file']]['text']
            for start,end in segment_proof(text,body['start'],body['end']):
                index+=1;nid=proof['id']+'.step'+str(index).zfill(4)
                if nid in byid:raise ValueError('derived proof-step id collision: '+nid)
                node={'id':nid,'kind':'proof_step','spans':[span(doc,body['file'],start,end)],'labels':[],'dependencies':[],'provides':[],'uses':[],'ignored_symbols':[],'reviewed':False,'parent':proof['id'],'step_number':index,'generated_by':'proof-layout-v2'}
                node['symbol_candidates']=candidates(doc,node)
                for ref in references:
                    e=ref['evidence']
                    if ref['node']==proof['id'] and e['file']==body['file'] and start<=e['start']<e['end']<=end:
                        doc.setdefault('references',[]).append(dict(ref,node=nid))
                        if ref.get('target') and ref['target']!=nid:
                            edge={'target':ref['target'],'relation':'reference','evidence':copy.deepcopy(e)}
                            if ref.get('resolution')=='source_correction':edge.update(original_target=ref['original_target'],correction_kind='reference_label',source_correction=ref['source_correction'])
                            node['dependencies'].append(edge)
                doc['nodes'].append(node);byid[nid]=node;created.append(nid)
    if created:doc['semantics_complete']=False
    return created

def apply_semantics(doc,overlay):
    doc=copy.deepcopy(doc);byid={n['id']:n for n in doc['nodes']}
    for record in overlay.get('additional_nodes',[]):
        node={'id':record.get('id',f's{len(byid)+1:05d}'),'kind':record['kind'],'spans':[span(doc,s['file'],s['start'],s['end']) for s in record['spans']],'labels':[],'dependencies':[],'provides':[],'uses':[],'ignored_symbols':[],'reviewed':False,'parent':None}
        if node['id'] in byid:raise ValueError('duplicate additional id')
        node['symbol_candidates']=candidates(doc,node);doc['nodes'].append(node);byid[node['id']]=node
        record={**record,'id':node['id']}
        overlay={**overlay,'nodes':overlay.get('nodes',[])+[record]}
    for patch in overlay.get('nodes',[]):
        if patch['id'] not in byid:raise ValueError('unknown node: '+patch['id'])
        node=byid[patch['id']]
        for key in ('kind','title','number','proof_of','provides','uses','dependencies','ignored_symbols','reviewed'):
            if key in patch:node[key]=copy.deepcopy(patch[key])
        for use in node['uses']:
            target=use.get('provider')
            if not ordinary_symbol(use['symbol']) and target and target!=node['id'] and not any(e['target']==target and e['relation']=='symbol' for e in node['dependencies']):node['dependencies'].append({'target':target,'relation':'symbol','symbol':use['symbol'],'evidence':use['evidence']})
    # Compact model-approved bindings fan out to candidate occurrences only.
    # Scope must be explicit node ids: no silent nearest-definition inference.
    for nid in overlay.get('reviewed_nodes',[]):byid[nid]['reviewed']=True
    for ignored in overlay.get('ignores',[]):
        for nid in ignored['nodes']:
            for candidate in byid[nid]['symbol_candidates']:
                if candidate['symbol']==ignored['symbol']:
                    entry={'symbol':ignored['symbol'],'reason':ignored['reason'],'evidence':candidate['evidence']}
                    if entry not in byid[nid]['ignored_symbols']:byid[nid]['ignored_symbols'].append(entry)
    # An explicit scoped repair can replace a known bad binding. Additive
    # extraction bindings still preserve competing annotations for auditing.
    for binding in overlay.get('rebindings',[]):
        symbol=binding['symbol'];provider=binding['provider']
        if provider not in byid:raise ValueError('unknown replacement provider')
        for nid in binding['nodes']:
            node=byid[nid]
            uses=[u for u in node['uses'] if u['symbol']==symbol]
            locations={(u['evidence']['file'],u['evidence']['start'],u['evidence']['end']) for u in uses}
            for candidate in node['symbol_candidates']:
                e=candidate['evidence'];key=(e['file'],e['start'],e['end'])
                if candidate['symbol']==symbol and key not in locations:
                    uses.append({'symbol':symbol,'role':binding.get('role','notation'),'evidence':e});locations.add(key)
            if not uses:raise ValueError('replacement binding has no matching occurrence: '+nid)
            node['uses']=[u for u in node['uses'] if u['symbol']!=symbol]
            node['dependencies']=[e for e in node['dependencies'] if not (e.get('relation')=='symbol' and e.get('symbol')==symbol)]
            for use in uses:
                revised=dict(use,provider=provider)
                if revised not in node['uses']:node['uses'].append(revised)
                if provider!=nid:
                    edge={'target':provider,'relation':'symbol','symbol':symbol,'evidence':copy.deepcopy(use['evidence'])}
                    if edge not in node['dependencies']:node['dependencies'].append(edge)
    for binding in overlay.get('bindings',[]):
        for nid in binding['nodes']:
            node=byid[nid]
            for candidate in node['symbol_candidates']:
                if candidate['symbol']!=binding['symbol']:continue
                use={'symbol':binding['symbol'],'provider':binding['provider'],'role':binding.get('role','notation'),'evidence':candidate['evidence']}
                if use not in node['uses']:node['uses'].append(use)
                if binding['provider']!=nid:
                    edge={'target':binding['provider'],'relation':'symbol','symbol':binding['symbol'],'evidence':candidate['evidence']}
                    if edge not in node['dependencies']:node['dependencies'].append(edge)
    for node in doc['nodes']:
        node['dependencies']=[e for e in node['dependencies'] if not (e.get('relation')=='symbol' and ordinary_symbol(e.get('symbol','')))]
    doc['issues'].extend({k:v for k,v in issue.items() if k not in RESOLUTION_FIELDS} for issue in overlay.get('issues',[]));apply_reference_corrections(doc);ensure_proof_steps(doc);doc['semantics_complete']=all(n['reviewed'] for n in doc['nodes'])
    return doc

def validate(doc):
    errors=[];ids=[n['id'] for n in doc['nodes']];byid={n['id']:n for n in doc['nodes']}
    if len(ids)!=len(set(ids)):errors.append('duplicate_node_ids')
    for file,rec in doc['files'].items():
        if sha(rec['text'].encode('utf-8','surrogateescape'))!=rec['sha256']:errors.append('file_hash:'+file)
    for n in doc['nodes']:
        for s in n['spans']:
            try:
                if s!=span(doc,s['file'],s['start'],s['end']):errors.append('span_mismatch:'+n['id'])
                text,commands=lexical_metadata(doc['files'][s['file']]['text']);a,b=s['start'],s['end']
                if a and text[a-1].isalnum() and text[a].isalnum():errors.append('span_starts_inside_word:'+n['id'])
                if b<len(text) and text[b-1].isalnum() and text[b].isalnum():errors.append('span_ends_inside_word:'+n['id'])
                for command_start,command_end in commands:
                    if command_start<a<command_end or command_start<b<command_end:errors.append('span_splits_control_word:'+n['id']);break
            except (KeyError,ValueError,TypeError):errors.append('invalid_span:'+n['id'])
        if n['kind'] not in KINDS:errors.append('unknown_kind:'+n['id'])
        for e in n['dependencies']:
            if e.get('target') not in byid:errors.append('unresolved_dependency:'+n['id'])
        for field in ('uses','provides','ignored_symbols','dependencies'):
            for x in n[field]:
                s=x.get('evidence')
                if not s:errors.append('missing_evidence:'+n['id']+':'+field);continue
                try:
                    span(doc,s['file'],s['start'],s['end'])
                    if not any(z['file']==s['file'] and z['start']<=s['start']<s['end']<=z['end'] for z in n['spans']):errors.append('evidence_outside_node:'+n['id'])
                except (KeyError,ValueError,TypeError):errors.append('invalid_evidence:'+n['id'])
        if n['kind']=='proof':
            if n.get('proof_of') not in byid:errors.append('unattached_proof:'+n['id'])
            if 'body_span' not in n and 'body_spans' not in n:errors.append('proof_body_missing:'+n['id'])
            bodies=n.get('body_spans') if 'body_spans' in n else [n['body_span']] if n.get('body_span') else []
            steps=sorted([x for x in doc['nodes'] if x.get('parent')==n['id'] and x['kind']=='proof_step'],key=lambda x:x.get('step_number',0))
            try:
                expected=[(body['file'],a,b) for body in bodies for a,b in segment_proof(doc['files'][body['file']]['text'],body['start'],body['end'])]
                actual=[(x['spans'][0]['file'],x['spans'][0]['start'],x['spans'][0]['end']) for x in steps]
                if expected!=actual or [x.get('step_number') for x in steps]!=list(range(1,len(steps)+1)):errors.append('proof_segmentation:'+n['id'])
            except (KeyError,ValueError,TypeError):errors.append('invalid_proof_body:'+n['id'])
        if candidates(doc,n)!=n['symbol_candidates']:errors.append('candidate_inventory_changed:'+n['id'])
    return errors

RESOLUTION_FIELDS={'resolved','resolution','resolved_by','audit_verdict','audit_evidence'}
AUDIT_MODEL='openai/gpt-6.1-sol'

def issue_core(issue):return {k:v for k,v in issue.items() if k not in RESOLUTION_FIELDS}

@lru_cache(maxsize=64)
def parsed_evidence_json(raw):
    # Hashes are still checked against freshly read bytes on every verification.
    # Only the expensive JSON decoding of identical immutable evidence is cached.
    return json.loads(raw)

def verify_issue_resolution(issue):
    """A model assertion cannot substitute for the independent persisted audit."""
    if not (issue.get('resolved') is True and issue.get('resolution') and issue.get('resolved_by')==AUDIT_MODEL and issue.get('audit_verdict')=='pass'):return False
    certificate=issue.get('audit_evidence')
    if not isinstance(certificate,dict):return False
    try:
        path=Path(certificate['path'])
        if not path.exists() and certificate.get('relative_path'):
            path=Path(__file__).resolve().parent/certificate['relative_path']
        raw=path.read_bytes();result=parsed_evidence_json(raw);request=json.loads((path.parent/'request.json').read_text())
        if sha(raw)!=certificate['result_sha256'] or request.get('model')!=AUDIT_MODEL or result.get('binding')!=request.get('binding'):return False
        if result.get('model') not in (None,'gpt-6.1-sol'):return False
        bound=(path.parent/'input-snapshot/document-view.json').read_bytes()
        if sha(bound)!=certificate['input_sha256'] or sha(bound)!=request['inputs']['document-view.json']['sha256']:return False
        if certificate.get('item_decision'):
            decision=certificate['item_decision']
            if decision not in result['output'].get('items',[]) or decision.get('status') not in {'resolved_extraction','resolved_minor'}:return False
            if decision.get('reason')!=issue['resolution'] or not decision.get('evidence'):return False
            snapshot=path.parent/'input-snapshot/items.json'
            if sha(snapshot.read_bytes())!=request['inputs']['items.json']['sha256']:return False
            item=next(i for i in parsed_evidence_json(snapshot.read_bytes())['items'] if i['item_id']==decision['item_id'])
            if item['kind']!='document_issue' or item['record']!=issue_core(issue):return False
            original=parsed_evidence_json(bound)['issues'][item['issue_index']]
        else:
            resolution=certificate['resolution']
            if resolution not in result['output'].get('issue_resolutions',[]) or resolution.get('resolved') is not True:return False
            if resolution.get('reason')!=issue['resolution']:return False
            original=parsed_evidence_json(bound)['issues'][resolution['issue_index']]
        return issue_core(original)==issue_core(issue)
    except (OSError,ValueError,KeyError,TypeError,IndexError,StopIteration):return False

def propagate_issue_resolutions(doc):
    """Identical issue records share the same authenticated model resolution."""
    verified={json.dumps(issue_core(i),sort_keys=True):i for i in doc.get('issues',[]) if verify_issue_resolution(i)}
    changed=0
    for issue in doc.get('issues',[]):
        source=verified.get(json.dumps(issue_core(issue),sort_keys=True))
        if source is None:continue
        values={k:copy.deepcopy(v) for k,v in source.items() if k in RESOLUTION_FIELDS}
        if any(issue.get(k)!=v for k,v in values.items()):issue.update(values);changed+=1
    return changed

@lru_cache(maxsize=64)
def typeset_metadata(text):
    clean=mask(text,stop_at_end=False);end=re.search(r'\\end\s*\{document\}',clean)
    return clean,end.start() if end else len(text)

def typeset_evidence(doc,evidence):
    try:
        if evidence['file'] not in doc.get('active_files',doc['files']):return False
        text=doc['files'][evidence['file']]['text'];clean,limit=typeset_metadata(text)
        return 0<=evidence['start']<evidence['end']<=limit and bool(clean[evidence['start']:evidence['end']].strip())
    except (KeyError,TypeError):return False

def verify_textual_item_exclusion(doc,record):
    """Verify the source-bound independent confirmation used by the corrected run."""
    try:
        cert=record['audit_evidence'];path=Path(cert['path'])
        if not path.exists():path=Path(__file__).resolve().parent/cert['relative_path']
        raw=path.read_bytes();receipt=parsed_evidence_json(raw);request=json.loads((path.parent/'request.json').read_text())
        if sha(raw)!=cert['sha256'] or request.get('model')!=AUDIT_MODEL or receipt.get('model') not in (None,'gpt-6.1-sol') or request.get('binding')!=receipt.get('binding'):return False
        source=path.parent/'input-snapshot/source.json';focus=path.parent/'input-snapshot/focus.json'
        if sha(source.read_bytes())!=request['inputs']['source.json']['sha256'] or sha(focus.read_bytes())!=request['inputs']['focus.json']['sha256']:return False
        original=parsed_evidence_json(source.read_bytes());inventory=parsed_evidence_json(focus.read_bytes())
        if any(f not in doc['files'] or rec['text']!=mask(doc['files'][f]['text']) for f,rec in original['files'].items()):return False
        item=next(i for i in inventory['major_items'] if i['item_id']==record['item_id'])
        decision=next(d for d in receipt['output']['major_items'] if d['item_id']==record['item_id'])
        if decision.get('confirmed_major') is not True or len(inventory['repair_rounds'].get(record['item_id'],[]))<2:return False
        if item['node']!=record['node'] or item['quote']!=cut(doc,item['evidence']) or not typeset_evidence(doc,item['evidence']):return False
        node=next(n for n in doc['nodes'] if n['id']==record['node'])
        if not any(s['file']==item['evidence']['file'] and s['start']<=item['evidence']['start']<item['evidence']['end']<=s['end'] for s in node['spans']):return False
        return True
    except (OSError,ValueError,KeyError,TypeError,StopIteration):return False

def verified_item_exclusions(doc):
    """Only independent persisted model decisions can remove individual nodes."""
    verified=[]
    for record in doc.get('item_exclusions',[]):
        if record.get('audit_evidence',{}).get('protocol')=='textual-definition-item-review-v1':
            if verify_textual_item_exclusion(doc,record):verified.append(record)
            continue
        try:
            cert=record['audit_evidence'];path=Path(cert['path'])
            if not path.exists():path=Path(__file__).resolve().parent/cert['relative_path']
            raw=path.read_bytes();receipt=parsed_evidence_json(raw);request=json.loads((path.parent/'request.json').read_text())
            decision=cert['decision']
            if sha(raw)!=cert['sha256'] or request.get('model')!=AUDIT_MODEL or receipt.get('model') not in (None,'gpt-6.1-sol') or receipt.get('binding')!=request.get('binding'):continue
            if not typeset_evidence(doc,decision.get('evidence',{})):continue
            if decision.get('item_id')!=record['item_id'] or decision not in receipt['output']['items'] or decision.get('status')!='confirmed_major' or decision.get('node')!=record['node']:continue
            snapshot=path.parent/'input-snapshot/items.json'
            if sha(snapshot.read_bytes())!=request['inputs']['items.json']['sha256']:continue
            item=next(i for i in parsed_evidence_json(snapshot.read_bytes())['items'] if i['item_id']==record['item_id'])
            if len(item['repair_rounds'])<2:continue
            if record.get('issue_core') is not None and (item.get('kind')!='document_issue' or record['issue_core']!=item['record']):continue
            # The decision is bound to this source snapshot, not a different paper.
            bound=path.parent/'input-snapshot/document-view.json'
            original=parsed_evidence_json(bound.read_bytes())
            if sha(bound.read_bytes())!=request['inputs']['document-view.json']['sha256'] or original['source_sha256']!=doc['source_sha256']:continue
            oldnode=next(n for n in original['nodes'] if n['id']==record['node'])
            live=next(n for n in doc['nodes'] if n['id']==record['node'])
            if oldnode['spans']!=live['spans']:continue
            verified.append(record)
        except (OSError,ValueError,KeyError,TypeError,StopIteration):continue
    return verified

def verified_exclusion_spans(doc,records):
    """Recover source locations from authenticated original per-item decisions."""
    evidence=[]
    for record in records:
        try:
            cert=record['audit_evidence'];path=Path(cert['path'])
            if not path.exists():path=Path(__file__).resolve().parent/cert['relative_path']
            if cert.get('protocol')=='textual-definition-item-review-v1':
                focus=parsed_evidence_json((path.parent/'input-snapshot/focus.json').read_bytes())
                item=next(x for x in focus['major_items'] if x['item_id']==record['item_id']);e=item['evidence']
            else:e=cert['decision']['evidence']
            if typeset_evidence(doc,e):evidence.append(e)
        except (KeyError,OSError,ValueError,TypeError,StopIteration):continue
    return evidence


def confirmed_exclusions(doc):
    records=verified_item_exclusions(doc)
    excluded={record['node'] for record in records}
    evidence=verified_exclusion_spans(doc,records)
    # Source completion cannot reintroduce the same confirmed defective item
    # under a new context id. Partial overlap does not condemn unrelated text.
    for n in doc['nodes']:
        if n.get('generated_by') not in {'complete-source-sentences-v1','source-quote-completion-v1'}:continue
        if any(s['file']==e['file'] and s['start']<=e['start'] and e['end']<=s['end'] for s in n['spans'] for e in evidence):excluded.add(n['id'])
    # A supplied conclusion containing a confirmed error cannot serve consumers.
    changed=True
    while changed:
        changed=False
        for node in doc['nodes']:
            if node['id'] in excluded:continue
            if node.get('parent') in excluded or node.get('proof_of') in excluded or any(e.get('target') in excluded and e.get('relation') not in {'reference','navigation'} for e in node['dependencies']):
                excluded.add(node['id']);changed=True
    return excluded

def check_legacy_dependencies(doc):
    excluded=confirmed_exclusions(doc)
    byid={n['id']:n for n in doc['nodes'] if n['id'] not in excluded};failures=[]
    excluded_issues={json.dumps(r['issue_core'],sort_keys=True) for r in verified_item_exclusions(doc) if r.get('issue_core')}
    resolved_issues={json.dumps(issue_core(i),sort_keys=True) for i in doc.get('issues',[]) if verify_issue_resolution(i)}
    for issue in doc.get('issues',[]):
        if issue.get('node') in excluded or json.dumps(issue_core(issue),sort_keys=True) in excluded_issues:continue
        # Attribution explains a failure; it never silently turns it into a pass.
        resolved=json.dumps(issue_core(issue),sort_keys=True) in resolved_issues
        if issue.get('cause')=='figure_unavailable' and issue.get('availability')=='unavailable':continue
        if not resolved:failures.append({'cause':'document_issue','issue':issue_core(issue)})
    for reference in doc.get('references',[]):
        if reference['node'] in excluded:continue
        if reference.get('target') not in {n['id'] for n in doc['nodes']} and not re.search(r'#[1-9]',reference.get('label','')):
            failures.append({'node':reference['node'],'cause':'unresolved_reference','label':reference['label'],'evidence':reference['evidence']})
    for alignment in doc.get('alignment',[]):
        side='old' if alignment.get('old_version')==doc['version'] else 'new' if alignment.get('new_version')==doc['version'] else None
        if side:
            covered={p.get(side) for p in alignment.get('pairs',[]) if p.get(side)}
            if covered!={n['id'] for n in doc['nodes']}:failures.append({'cause':'alignment_coverage','nodes':sorted(set(byid)-covered),'unknown_nodes':sorted(covered-set(byid))})
    # A topological walk rejects all directed dependency cycles, including self
    # result assumptions. Local symbol declarations have no self graph edge.
    indegree={nid:0 for nid in byid};outgoing={nid:set() for nid in byid}
    for node in byid.values():
        for edge in node['dependencies']:
            if edge.get('relation') in {'reference','navigation'}:continue  # navigation is not an assumption
            target=edge.get('target')
            if target not in byid:continue
            if target not in outgoing[node['id']]:
                outgoing[node['id']].add(target);indegree[target]+=1
            supplier=byid[target]
            if supplier['kind']=='conjecture' and edge.get('relation')=='result':failures.append({'node':node['id'],'cause':'unproved_result_dependency','target':target})
            if edge.get('relation') in {'result','assumption'} and supplier['kind'] in {'theorem','lemma','proposition','corollary','claim','fact','observation'}:
                for here in node['spans']:
                    for there in supplier['spans']:
                        if here['file']==there['file'] and there['start']>=here['end']:
                            failures.append({'node':node['id'],'cause':'future_result_dependency','target':target})
                            break
    ready=[nid for nid,count in indegree.items() if not count];visited=set()
    while ready:
        nid=ready.pop();visited.add(nid)
        for target in outgoing[nid]:
            indegree[target]-=1
            if not indegree[target]:ready.append(target)
    if len(visited)!=len(byid):failures.append({'cause':'dependency_cycle','nodes':sorted(set(byid)-visited)})
    for node in byid.values():
        nid=node['id'];closure=set();todo=[nid]
        while todo:
            current=todo.pop()
            if current in closure:continue
            closure.add(current)
            todo.extend(e['target'] for e in byid.get(current,{}).get('dependencies',[]) if e.get('target') in byid and e.get('relation') not in {'reference','navigation'})
        if not node['reviewed']:failures.append({'node':nid,'cause':'semantic_review_missing'})
        accounted={x['symbol'] for field in ('provides','uses','ignored_symbols') for x in node[field]}
        for symbol in sorted(s for s in {x['symbol'] for x in node['symbol_candidates']}-accounted if not ordinary_symbol(s)):failures.append({'node':nid,'cause':'unclassified_symbol','symbol':symbol})
        for ignored in node['ignored_symbols']:
            if not ignored.get('reason'):failures.append({'node':nid,'cause':'unjustified_ignore','symbol':ignored['symbol']})
        for use in node['uses']:
            if ordinary_symbol(use['symbol']):continue
            provider=use.get('provider');symbol=use['symbol']
            supplied=[p for p in byid.get(provider,{}).get('provides',[]) if p['symbol']==symbol]
            if provider not in closure or not supplied:failures.append({'node':nid,'cause':'undefined_symbol','symbol':symbol,'provider':provider})
            if supplied and any(not p.get('role') for p in supplied):failures.append({'node':nid,'cause':'provider_role_missing','symbol':symbol})
        for p in node['provides']:
            if ordinary_symbol(p['symbol']):continue
            if p.get('role') in {'parameter','variable','function','set'} and not p.get('domain'):failures.append({'node':nid,'cause':'provider_domain_missing','symbol':p['symbol']})
    mechanical=validate(doc)
    failures.extend({'cause':'mechanical','detail':x} for x in mechanical)
    failures=distinct(failures)
    return {'passed':not failures,'nodes_checked':len(byid),'excluded_nodes':sorted(excluded),'primitive_symbols':sorted({x['symbol'] for n in byid.values() for x in n['symbol_candidates']+n['uses'] if ordinary_symbol(x['symbol'])}),'failures':failures}

def check_definition_links(doc):
    """Check source structure and asserted matches. Absent definitions are normal."""
    import definition_matching
    definitions=doc.get('definitions',[])
    uses=doc.get('definition_uses')
    if uses is None:uses=definition_matching.link_uses(doc,definitions)
    failures=definition_matching.validate(doc,definitions,uses)
    failures.extend({'cause':'mechanical','detail':e} for e in validate(doc))
    byid={n['id']:n for n in doc['nodes']}
    for n in doc['nodes']:
        for edge in n['dependencies']:
            if edge.get('relation') not in {'result','assumption'}:continue
            supplier=byid.get(edge.get('target'))
            if not supplier:continue
            if supplier['kind'] not in {'theorem','lemma','proposition','corollary','claim','fact','observation'}:continue
            if any(a['file']==b['file'] and b['start']>=a['end'] for a in n['spans'] for b in supplier['spans']):
                failures.append({'node':n['id'],'cause':'future_result_dependency','target':supplier['id']})
    for issue in doc.get('issues',[]):
        if issue.get('cause') in {'include_unresolved','include_cycle','unmatched_environment'} and not verify_issue_resolution(issue):
            failures.append({'cause':'document_issue','issue':issue_core(issue)})
    failures=distinct(failures)
    return {'passed':not failures,'criterion':'definition_matching','definitions_extracted':'definitions' in doc,'nodes_checked':len(byid),'definitions_checked':len(definitions),'uses_checked':len(uses),'no_definition_found':sum(u['status']=='no_definition_found' for u in uses),'failures':failures}

def check_closure(doc):
    """Compatibility entry point; closure is no longer an acceptance criterion."""
    return check_definition_links(doc)

def align_versions(old,new):
    """Mutual unique label first; otherwise conservative reciprocal text similarity.
    All nodes appear as matched, ambiguous, or unmatched. No correctness verdict.
    """
    def signature(doc,node):return re.sub(r'\s+',' ',''.join(cut(doc,s) for s in node['spans'])).strip()
    old_signatures={n['id']:signature(old,n) for n in old['nodes']}
    new_signatures={n['id']:signature(new,n) for n in new['nodes']}
    similarity_cache={}
    def similarity(a,b):
        key=(a['id'],b['id'])
        if key in similarity_cache:return similarity_cache[key]
        left=old_signatures[a['id']];right=new_signatures[b['id']]
        matcher=SequenceMatcher(None,left,right,autojunk=False)
        if matcher.real_quick_ratio()<.85 or matcher.quick_ratio()<.85:return 0.
        similarity_cache[key]=matcher.ratio()
        return similarity_cache[key]
    used=set();pairs=[]
    for a in old['nodes']:
        choices=[b for b in new['nodes'] if b['kind']==a['kind'] and b['id'] not in used]
        labels=[b for b in choices if set(a['labels'])&set(b['labels'])]
        if len(labels)==1 and sum(bool(set(x['labels'])&set(labels[0]['labels'])) for x in old['nodes'])==1:
            b=labels[0];score=1.;method='unique_label'
        elif len([b for b in choices if new_signatures[b['id']]==old_signatures[a['id']]])==1 and sum(old_signatures[x['id']]==old_signatures[a['id']] for x in old['nodes'] if x['kind']==a['kind'])==1:
            b=next(b for b in choices if new_signatures[b['id']]==old_signatures[a['id']]);score=1.;method='unique_exact_text'
        else:
            ranked=sorted([(similarity(a,b),b['id'],b) for b in choices],reverse=True,key=lambda x:x[:2])
            if not ranked or ranked[0][0]<.85:
                pairs.append({'old':a['id'],'new':None,'status':'unmatched','confidence':0.,'method':'no_candidate'});continue
            score,_,b=ranked[0];reverse=sorted((similarity(x,b),x['id']) for x in old['nodes'] if x['kind']==b['kind'])
            if (len(ranked)>1 and score-ranked[1][0]<.08) or reverse[-1][1]!=a['id']:
                pairs.append({'old':a['id'],'new':None,'status':'ambiguous','confidence':score,'method':'similarity','candidates':[{'id':x[1],'score':x[0]} for x in ranked[:3]]});continue
            method='reciprocal_similarity'
        used.add(b['id']);pairs.append({'old':a['id'],'new':b['id'],'status':'matched','confidence':score,'method':method,'changed':signature(old,a)!=signature(new,b),'old_spans':a['spans'],'new_spans':b['spans']})
    pairs.extend({'old':None,'new':b['id'],'status':'unmatched','confidence':0.,'method':'new_node'} for b in new['nodes'] if b['id'] not in used)
    return {'paper_id':old['paper_id'],'old_version':old['version'],'new_version':new['version'],'version_sources':{old['version']:old['files'],new['version']:new['files']},'pairs':pairs}
