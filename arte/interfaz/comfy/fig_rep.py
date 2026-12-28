import sys,io,urllib.parse,json,time; sys.path.insert(0,'.')
exec(open('fig.py').read().split('J=[')[0])
def pintado(n):
    a=Image.open(F+f'figura_{n}.webp').convert('RGBA'); al=a.getchannel('A'); W,H=a.size
    g=ImageOps.grayscale(a.convert('RGB'))
    def t(c): return Image.merge('RGB',[g.point(lambda v,k=k:min(255,int(v*k/180))) for k in c])
    base_=t((150,55,40))
    for c,(x0,x1,y0,y1) in (((225,170,130),(0,1,0,.27)),((60,70,95),(0,1,.62,1))):
        base_.paste(t(c).crop((0,int(H*y0),W,int(H*y1))),(0,int(H*y0)))
    if n=='al_fuerte': base_.paste(t((150,148,140)).crop((W//2,0,W,H)),(W//2,0))
    f=Image.new('RGB',a.size,(206,196,172)); f.paste(base_,(0,0),al); return f.resize((W*6,H*6),1)
q={'al_fuerte':'a painted miniature of a medieval peasant in a red tunic and blue trousers walking to a grey stone castle tower',
 'recluta':'a painted miniature of two medieval villagers with faces and hair, red tunics and blue trousers, shaking hands over a wooden table',
 'salen':'a painted miniature of a medieval villager with face and hair, red tunic and blue trousers, walking beside a wooden arrow sign',
 'entrena':'a painted miniature of a medieval captain with a red cape pointing, drilling three young recruits in red tunics'}
for n,t in q.items(): cola('g_'+n,pintado(n),base.format(t),no,1777,.66)
for _ in range(20):
    time.sleep(3); h=json.loads(pedir('/history')); got={}
    for v in h.values():
        for o in v['outputs'].values():
            for f in o.get('images',[]):
                if f['filename'].startswith('g_'): got[f['filename'][2:].rsplit('_',2)[0]]=f
    if len(got)==4: break
for n,f in got.items():
    Image.open(io.BytesIO(pedir('/view?'+urllib.parse.urlencode({k:f[k] for k in('filename','subfolder','type')})))).convert('RGB').save(f'm/f_{n}.png')
print(len(got))
