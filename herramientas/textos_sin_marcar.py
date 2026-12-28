#!/usr/bin/env python3
"""Busca literales en inglés que llegan a pantalla sin pasar por gettext. Uso: sinmarcar.py <juego> [--todo]"""
import re,sys,glob,os,collections
R=sys.argv[1]
mk=open(R+'/src/Makefile.am').read()
comp=set(re.findall(r'[\w./]+\.cpp',mk))
GT={'_','N_','gettext','ngettext','pgettext','npgettext','gettext_noop'}
SINK=re.compile(r'^(font_\w+|fontPtr|font|fontptr|\w*[fF]ont\w*)(\.|->)(put|disp|center_put|right_put|put_paragraph|d3_put|field|put_field|update_field|put_to_buffer|center_put_to_buffer|text_width|use_max_height)$|^box\.|^(help|sys|vga_util|vga|game|news_array|video|info|mouse|tutor|talk_res|err)\.\w+$|\.(create_text|set_help_code|create_text_flag|ask|tell|msg|put_center|set_custom_help|disp_text|update_text|init_text)$|^(SDL_\w*(MessageBox|WindowTitle|CreateWindow)\w*)$')
STR=re.compile(r'^(strcpy|strcat|strncpy|sprintf|snprintf|vsnprintf|misc\.format|\w+(\.|->)(catf|format)|String)$')
def strip(src):
    out=[];i=0;n=len(src)
    while i<n:
        c=src[i]
        if src.startswith('//',i):
            j=src.find('\n',i); j=n if j<0 else j; i=j
        elif src.startswith('/*',i):
            j=src.find('*/',i+2); j=n if j<0 else j+2; out.append('\n'*src.count('\n',i,j)); i=j
        elif c in '"\'':
            j=i+1
            while j<n and src[j]!=c and src[j]!='\n':
                j+=2 if src[j]=='\\' else 1
            out.append(src[i:j+1]); i=j+1
        else: out.append(c); i+=1
    return ''.join(out)
LG=r'GERMAN|FRENCH|SPANISH'
OFF=re.compile(r'\b(DEBUG\w*|USE_WINDOWS|WIN32|IMAGICMP|DEMO|GERMAN|FRENCH|SPANISH|AI_DEBUG|ENABLE_INTRO_VIDEO)\b')
def muerta(d,a):
    """True si la rama no se compila, False si se compila seguro, None si no se sabe (se miran las dos)"""
    a=a.split('//')[0].strip()
    if d=='ifdef': return True if OFF.fullmatch(a) else None
    if d=='ifndef': return False if OFF.fullmatch(a) else None
    if a=='0': return True
    if 'defined' in a and '!' not in a and '||' not in re.sub(r'defined\(\s*('+LG+r')\s*\)','',a).replace('||','',a.count('||') if re.search(LG,a) else 0) and OFF.search(a): return True
    return None
def prep(src):
    st=[];out=[]
    for l in src.split('\n'):
        m=re.match(r'\s*#\s*(\w+)\s*(.*)',l)
        if m:
            d,a=m[1],m[2].strip()
            if d in('ifdef','ifndef','if'):
                k=muerta(d,a); st.append([k is True, k is False])          # [apagada ahora, ya hubo una rama segura]
            elif d=='elif' and st: k=muerta('if',a); st[-1][0]=st[-1][1] or k is True; st[-1][1]|=(k is False)
            elif d=='else' and st: st[-1][0]=st[-1][1]                       # viva salvo que una anterior ya fuera la segura
            elif d=='endif' and st: st.pop()
            out.append(''); continue
        out.append('' if any(x[0] for x in st) else l)
    return '\n'.join(out)
res=[]
for f in sorted(glob.glob(R+'/src/**/*.cpp',recursive=True)):
    rel=os.path.relpath(f,R+'/src')
    if rel not in comp and os.path.basename(rel) not in comp: continue
    s=prep(strip(open(f,encoding='latin-1').read()))
    stack=[];i=0;line=1;n=len(s);stmt=0
    while i<n:
        c=s[i]
        if c=='\n': line+=1;i+=1;continue
        if c=="'":
            j=i+1
            while j<n and s[j] not in "'\n": j+=2 if s[j]=='\\' else 1
            i=j+1;continue
        if c=='"':
            j=i+1
            while j<n and s[j]!='"' and s[j]!='\n': j+=2 if s[j]=='\\' else 1
            lit=s[i+1:j]; calls=[x for x in stack if x]
            pre=s[stmt:i]
            res.append((rel,line,lit,calls,' '.join(pre.split())[-90:])); i=j+1; continue
        if c=='(':
            m=re.search(r'([A-Za-z_][\w]*(?:\s*(?:\.|->|::)\s*[A-Za-z_]\w*)*)\s*$',s[max(0,i-80):i]); stack.append(re.sub(r'\s','',m[1]) if m else '')
        elif c==')': 
            if stack: stack.pop()
        elif c in ';{}': stmt=i+1; stack=[] if c==';' and not any(x=='for' for x in stack) else stack
        i+=1
def words(l):
    t=re.sub(r'%[-+0-9.*l]*[a-zA-Z]|\\.','  ',l)
    return re.search(r'[A-Za-z]{2,}',t) and not re.fullmatch(r'[A-Z0-9_.\\/:*-]+',l.strip()) 
FILEISH=re.compile(r'\.(RES|ICN|SPR|COL|WAV|SAV|TXT|DAT|SYS|SCN|SCT|TUT|BIN|SET|AVI|HAL|RPL|cpp|txt|bmp|sys|dat)\b|^[rwab]b?\+?$',re.I)
cat=collections.defaultdict(list)
for f,l,lit,calls,pre in res:
    if not words(lit) or (FILEISH.search(lit) and lit.count(' ')<3): continue
    if any(c in GT or c.split('.')[-1] in GT for c in calls): continue
    cs=[c for c in calls if c not in('if','while','for','switch','return','MIN','MAX')]
    k=None
    if any(re.match(r'^(err|err_when|err_now|err_here|err_if|err_else|MSG|DEBUG_LOG|debug\w*|ERR|assert|err_\w+)(\.|$)',c) or c.startswith('DEBUG') for c in cs): k='E-err'
    elif any(re.match(r'^(getenv|setlocale|setenv|strcmp|strncmp|stricmp|strcmpi|fopen|misc\.(is_file_exist|str_cmp\w*)|iconv_open|bindtextdomain|strftime|fprintf|printf|err\w*|m\.\w+)$',c) for c in cs): k='X-técnico'
    elif any(SINK.search(c) for c in cs): k='A-directo'
    elif any(STR.match(c) or c.endswith('.catf') for c in cs) or re.search(r'(\+?=)\s*(\(\w+\*?\)\s*)?$',pre) or re.search(r'[?:]\s*$|\bString\b',pre): k='B-armado'
    elif re.search(r'\breturn\s*$',pre): k='C-return'
    else: k='D-otros'
    cat[k].append((f,l,lit,cs,pre))
print({k:len(v) for k,v in sorted(cat.items())}, 'literales totales',len(res))
sel=sys.argv[2:] or ['A-directo','B-armado','C-return','D-otros']
for k in sel:
    print('=====',k)
    for f,l,lit,cs,pre in cat[k]: print(f'{f}:{l}\t{lit[:90]!r}\t{"/".join(cs)[-40:]}\t{pre[-50:]}')
