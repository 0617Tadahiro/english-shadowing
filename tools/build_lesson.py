"""Build lessons/<slug>.json from src/<slug>.py and register it in lessons.json.
Markup in src:
  body: [[word|meaning|ipa]]
  gram: {{key:text}} grammar point, ［］noun clause, 〈〉relative clause, （）adverb clause,
        «antecedent» before 〈 for arrows, " / " meaning chunks
"""
import re, html, json, sys, importlib.util, pathlib
ROOT=pathlib.Path(__file__).resolve().parent.parent
def load(slug):
    spec=importlib.util.spec_from_file_location(slug,ROOT/'src'/f'{slug}.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
def plain_body(b): return re.sub(r"\[\[(.+?)\|.+?\]\]",r"\1",b)
def plain_gram(g):
    g=re.sub(r"\{\{\w+:(.+?)\}\}",r"\1",g); g=g.replace(" / "," ")
    return re.sub(r"[［］〈〉（）«»]","",g)
def body_html(b):
    out=[];pos=0;voc=[]
    for m in re.finditer(r"\[\[(.+?)\|(.+?)\|(.+?)\]\]",b):
        out.append(html.escape(b[pos:m.start()])); w,mn,ipa=m.groups(); voc.append([w,mn,ipa])
        out.append(f'<span class="w" data-m="{html.escape(mn)}">{html.escape(w)}</span>'); pos=m.end()
    out.append(html.escape(b[pos:])); return "".join(out),voc
def main(slug):
    S=load(slug); num={}; acnt=[0]; paras=[]
    for t,sents in zip(S.TIMES,S.PARAS):
        out=[]
        for s in sents:
            s.setdefault('gram',plain_body(s['body']))
            pb,pg=plain_body(s['body']).strip(),plain_gram(s['gram']).strip()
            pg=re.sub(r"\s+"," ",pg); pb=re.sub(r"\s+"," ",pb)
            if pb!=pg: sys.exit(f"TEXT MISMATCH\n body: {pb}\n gram: {pg}")
            newk=[]
            def rep(m):
                k,tx=m.group(1),m.group(2)
                if k not in S.NOTES: sys.exit(f"missing note {k}")
                if k not in num: num[k]=len(num)+1; newk.append(k)
                return f'<span class="g">{html.escape(tx)}<sup>{num[k]}</sup></span>'
            g=""
            for part in re.split(r"(\{\{.+?\}\})",s['gram']):
                g+= re.sub(r"\{\{(\w+):(.+?)\}\}",rep,part) if part.startswith("{{") else html.escape(part)
            g=g.replace(" / ",' <span class="sl">/</span> ')
            def pair(m):
                acnt[0]+=1; k=f"a{acnt[0]}"
                return f'<span class="ante" data-a="{k}">{m.group(1)}</span>{m.group(2)}〈@{k}@'
            g=re.sub(r"«(.+?)»(.*?)〈",pair,g)
            g=re.sub(r"〈@(a\d+)@",r'<span class="b1 rel" data-a="\1">〈</span>',g)
            for a,c in (("〈","b1"),("〉","b1"),("（","b2"),("）","b2"),("［","b3"),("］","b3")): g=g.replace(a,f'<span class="{c}">{a}</span>')
            bh,voc=body_html(s['body'])
            notes=[dict(no=num[k],title=S.NOTES[k][0],expl=S.NOTES[k][1],pattern=S.NOTES[k][2],example=S.NOTES[k][3]) for k in newk]
            out.append(dict(body=bh,gram=g,ja=s['ja'],voc=voc,notes=notes,len=len(pb)))
        paras.append(dict(t=t,sents=out))
    L=dict(id=S.YOUTUBE,title=S.TITLE,source=S.SOURCE,duration=S.DURATION,ted=S.TED,linkLabel=getattr(S,'LINK_LABEL','TEDで見る'),slug=slug,added=S.ADDED,minutes=S.MINUTES,paras=paras)
    (ROOT/'lessons'/f'{slug}.json').write_text(json.dumps(L,ensure_ascii=False,indent=1))
    idxp=ROOT/'lessons.json'; idx=json.loads(idxp.read_text())
    words=sum(len(s['voc']) for p in paras for s in p['sents'])
    entry=dict(slug=slug,title=S.TITLE,source=S.SOURCE,minutes=S.MINUTES,id=S.YOUTUBE,added=S.ADDED,words=words,sents=sum(len(p['sents']) for p in paras))
    idx['lessons']=[e for e in idx['lessons'] if e['slug']!=slug]+[entry]; idx['current']=slug
    idxp.write_text(json.dumps(idx,ensure_ascii=False,indent=1))
    print(f"{slug}: {len(paras)} paras, {entry['sents']} sents, {words} words, {len(num)} notes")
if __name__=="__main__": main(sys.argv[1])
