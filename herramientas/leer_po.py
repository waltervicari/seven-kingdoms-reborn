import re,subprocess
def load(f):
    t=subprocess.run(['msgcat','--no-wrap','-t','UTF-8',f],capture_output=True).stdout.decode('utf-8')
    out=[]
    for b in t.split('\n\n'):
        if '\n#~' in '\n'+b: continue
        e={'ref':' '.join(re.findall(r'^#: (.*)$',b,re.M)),'fuzzy':bool(re.search(r'^#,.*fuzzy',b,re.M)),'fmt':bool(re.search(r'^#,.*[^-]c-format',b,re.M))}
        cur=None
        for l in b.split('\n'):
            m=re.match(r'^(msgctxt|msgid_plural|msgid|msgstr(?:\[\d\])?) "(.*)"$',l)
            if m: cur=m[1]; e[cur]=m[2]
            elif cur and re.match(r'^"(.*)"$',l): e[cur]+=l[1:-1]
        for k in list(e):
            if isinstance(e[k],str) and k.startswith('msg'): e[k]=e[k].replace('\\n','\n').replace('\\"','"').replace('\\\\','\\')
        if e.get('msgid'): out.append(e)
    return out
