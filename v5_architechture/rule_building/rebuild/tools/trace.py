import re,glob,os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
mm=open('module_map.md').read().split('## 3.')[1].split('## 4.')[0]
own={};void=set()
def expand(s):
    out=[]
    for m in re.finditer(r'F(\d+)\.(\d+)(?:–F?(?:\d+\.)?(\d+))?',s):
        a=int(m.group(2));b=int(m.group(3) or a)
        out+= [f'F{m.group(1)}.{i}' for i in range(a,b+1)]
    return out
for l in mm.splitlines():
    if not l.startswith('|') or 'fact ids' in l or '---' in l: continue
    c=l.split('|');name=c[1].strip();ids=c[2]
    if name.startswith('void'):
        ids=ids.split('F4.128')[0]; 
        for i in expand(ids): void.add(i)
        continue
    name=name.strip()
    for i in expand(ids): own.setdefault(i,name)
facts=[]
for f in sorted(glob.glob('facts/*.md')):
    for l in open(f):
        m=re.match(r'- (F\d+\.\d+)\b',l)
        if m and m.group(1) not in facts: facts.append(m.group(1))
facts.sort(key=lambda x:tuple(map(int,x[1:].split('.'))))
rows=[];nm=0;nv=0;no=0
for fid in facts:
    mod=own.get(fid)
    if fid in void: mod='void';nv+=1;rows.append(f'| {fid} | void | | | |');continue
    if not mod: mod='UNOWNED'
    else: no+=1
    txt=open(f'contracts/{mod}.md').read() if mod!='UNOWNED' else ''
    pat=re.escape(fid)+r'(?!\d)'
    bl=[];ot=[]
    for l in txt.splitlines():
        m=re.match(r'^[\s|\-*]*(B\d+)\s*[.|:]',l)
        if m and re.search(r'(?<![\w.])'+pat,l): bl.append(m.group(1))
        elif not m and l.startswith('|') and re.search(r'(?<![\w.])'+pat,l):
            ot.append(l.split('|')[1].strip()[:20])
    oth=', '.join(ot)
    if bl: b=', '.join(bl)
    else:
        ctx=re.search(r'context only:(.*)',txt)
        b='context' if ctx and re.search(r'(?<![\w.])'+pat,ctx.group(1)) else 'MISSING'
        if b=='MISSING' and ot: b='none'
        if b=='MISSING': nm+=1; print(fid,mod)
    rows.append(f'| {fid} | {mod} | {b} | {oth} | |')
o='# Trace: fact to module to B lines\n\n| fact | module | B lines | other rows | case ids |\n|---|---|---|---|---|\n'+'\n'.join(rows)
o+=f'\n\ncount: facts {len(facts)}, owned {no}, void {nv}, MISSING {nm}\n'
open('trace.md','w').write(o)
