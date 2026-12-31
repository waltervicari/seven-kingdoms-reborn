#!/usr/bin/env python3
"""Mide los catálogos: formatos rotos, textos iguales al inglés, ancho de etiquetas con las fuentes reales y caracteres que la fuente no tiene.

  medir_po.py                               los ocho catálogos
  medir_po.py ancho FUENTE IDIOMA TEXTO...   píxeles que ocupa cada texto, los mismos que Font::text_width del juego

FUENTE: STD (lecciones, escenarios), SAN (casi todo), MID (barra de arriba), SMAL, NEWS, CASA (títulos), BARD (CASA sin separación).
"""
import pathlib,re,struct,sys
from leer_po import load
P=str(pathlib.Path(__file__).resolve().parent.parent/'juego')+'/'
# separación entre letras y cuánto se le saca a cada una (cursiva), como en Sys::init_fonts (src/OSYS.cpp);
# el segundo par es el de las fuentes _8859x
ESPACIOS={'STD':((2,0),(1,0)),'SAN':((0,0),(0,0)),'MID':((1,0),(1,0)),'SMAL':((1,0),(1,0)),'NEWS':((1,0),(1,0)),'CASA':((1,3),(1,1)),'BARD':((0,0),(0,0))}
def font(n):
    """(primer carácter, [ancho de cada uno], separación). n: SAN, MID_88592..."""
    base,_,juego=n.partition('_'); esp,cursiva=ESPACIOS[base][bool(juego)]
    d=open(P+f"data/RESOURCE/FNT_{n.replace('BARD','CASA')}.RES",'rb').read(); mw,mh,sh,fc,lc=struct.unpack('<5H',d[:10])
    return fc,[(d[11+i*7]-cursiva)&255 for i in range(lc-fc+1)],esp
def width(F,b):
    """Font::text_width de un texto ya convertido a la codificación de la fuente."""
    fc,anchos,esp=F; espacio=anchos[ord('t')-fc]; x=mayor=i=0
    while i<len(b):
        c=b[i]
        if c==10: mayor=max(mayor,x); x=0
        elif b[i:i+4]==b'@COL': x+=13; i+=4
        elif c==32 or not 0<=c-fc<len(anchos): x+=espacio
        else: x+=anchos[c-fc]
        x+=esp; i+=1
    return max(mayor,x)
_reemplazos={}
def convertir(t,codif):
    """conv_text (src/CharConv.cpp): lo que la fuente no tiene se cambia por algo parecido. Las tablas se leen del código."""
    if not _reemplazos:
        c=open(P+'src/CharConv.cpp',encoding='utf-8').read()
        for cod,txt in re.findall(r'\{(0x[0-9a-f]+), "((?:[^"\\]|\\.)*)"\}',c): _reemplazos[int(cod,16)]=txt.replace('\\"','"')
        letras=''.join(re.findall(r'"([^"]*)"',c.split('base_letter_array[] =')[1].split(';')[0]))
        for i,l in enumerate(letras): _reemplazos.setdefault(0xc0+i,l)
    sal=b''
    for c in t:
        try: sal+=c.encode(codif)
        except UnicodeEncodeError: sal+=_reemplazos.get(ord(c),'' if 0x300<=ord(c)<0x370 else '?').encode()
    return sal
def ancho(fuente,idioma,texto):
    return width(font(fuente+suf.get(idioma,'')),convertir(texto,enc.get(idioma,'latin-1')))
enc={'es':'latin-1','de':'latin-1','fr':'latin-1','pt_BR':'latin-1','ru':'iso8859-5','pl':'iso8859-2','eo':'iso8859-3','it':'latin-1'}
suf={'ru':'_88595','pl':'_88592','eo':'_88593'}
if __name__=='__main__' and sys.argv[1:2]==['ancho']:
    for t in sys.argv[4:]: print(ancho(sys.argv[2],sys.argv[3],t),t)
    sys.exit(0)
E0=font('SAN')
for l in enc:
    F=font('SAN'+suf.get(l,'')); en=load(P+f'po/{l}.po'); src=[e for e in en if 'src/' in e['ref']]
    n200=[];lab=0;o15=0;o2=0;noenc={};igual=0;tr=0
    for e in en:
        for k in e:
            if not k.startswith('msgstr') or not e[k] or e['fuzzy']: continue
            tr+=1
            for c in e[k]:
                try: c.encode(enc[l])
                except UnicodeEncodeError: noenc[c]=noenc.get(c,0)+1
    for e in src:
        s=e.get('msgstr',e.get('msgstr[0]',''))
        if not s or e['fuzzy']: continue
        if len(s.encode())>200 and ('ONEWSENG' in e['ref'] or 'OTALKENG' in e['ref'] or e['fmt']): n200.append((len(s.encode()),e['ref'][:40]))
        if len(e['msgid'])<=22 and '%' not in e['msgid']:
            lab+=1; a=width(E0,e['msgid'].encode('latin-1','replace')); b=width(F,s.encode(enc[l],'replace')); r=b/max(a,1)
            o15+=r>1.3; o2+=r>1.6
    print(f"{l:6} etiquetas<=22c: {lab} | ancho>1.3x: {o15} ({100*o15//max(lab,1)}%) | >1.6x: {o2} | mensajes de código >200 bytes: {len(n200)} | no codificables: {dict(sorted(noenc.items(),key=lambda x:-x[1])[:12])}")
    if n200[:3]: print('      ',n200[:4])

print("\n--- calidad ---")
for l in ['es','de','fr','pt_BR','ru','pl','eo','it']:
    en=[e for e in load(P+'po/'+l+'.po') if not e['fuzzy']]; bad=[];mx=[];same=[];ex=[]
    for e in en:
        for k in e:
            if k.startswith('msgstr') and e[k]:
                s=e[k]
                if re.search(r'%\d+s',s) and not re.search(r'%\d+s',e['msgid']): bad.append((e['ref'].split()[0] if e['ref'] else '',s[:110]))
                if e['ref'].startswith('src/') and e['fmt']: mx.append((len(s.encode()),e['ref'].split()[0]))
                if s==e['msgid'] and re.search('[a-z]{3}',s): same.append(s)
    mx.sort(reverse=True)
    print(l,'| %Ns en vez de %N$s:',len(bad),'| máx bytes con formato:',mx[:3],'| >150B:',sum(m[0]>150 for m in mx),'| idénticos al inglés:',len(same))
    for b in bad[:20]: print('     ',b)
    if l=='es': print('   iguales:',[s[:30] for s in same][:60])
