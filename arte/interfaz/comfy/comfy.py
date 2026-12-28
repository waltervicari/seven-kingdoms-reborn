import io,json,sys,time,urllib.request,urllib.parse
from PIL import Image
URL='http://127.0.0.1:18188'
def pedir(r,d=None,t='application/json'): return urllib.request.urlopen(urllib.request.Request(URL+r,d,{'Content-Type':t} if d else {}),timeout=60).read()
def subir(n,im):
    b=io.BytesIO(); im.convert('RGB').save(b,'PNG')
    c=(f'--7k\r\nContent-Disposition: form-data; name="image"; filename="{n}.png"\r\nContent-Type: image/png\r\n\r\n').encode()+b.getvalue()+b'\r\n--7k\r\nContent-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n--7k--\r\n'
    return json.loads(pedir('/upload/image',c,'multipart/form-data; boundary=7k'))['name']
def cola(nombre,im,pide,evita,semilla,fuerza,cfg=2.0,pasos=10,blur=0):
    n=lambda c,**e:{'class_type':c,'inputs':e}
    g={'1':n('CheckpointLoaderSimple',ckpt_name='RealVisXL_V5.0_Lightning_fp16.safetensors'),'2':n('CLIPTextEncode',clip=['1',1],text=pide),'3':n('CLIPTextEncode',clip=['1',1],text=evita),
       '4':n('LoadImage',image=subir('menu7k_'+nombre,im)),'6':n('VAEEncode',pixels=['4',0],vae=['1',2]),
       '7':n('KSampler',model=['1',0],positive=['2',0],negative=['3',0],latent_image=['6',0],seed=semilla,steps=pasos,cfg=cfg,sampler_name='dpmpp_sde',scheduler='karras',denoise=fuerza),
       '8':n('VAEDecode',samples=['7',0],vae=['1',2]),'9':n('SaveImage',images=['8',0],filename_prefix='menu7k/'+nombre)}
    return json.loads(pedir('/prompt',json.dumps({'prompt':g}).encode()))['prompt_id']
def traer(i,a):
    for _ in range(100):
        h=json.loads(pedir('/history/'+i)).get(i)
        if h:
            f=h['outputs']['9']['images'][0]; m=Image.open(io.BytesIO(pedir('/view?'+urllib.parse.urlencode({k:f[k] for k in('filename','subfolder','type')}|{'preview':'jpeg;93'})))).convert('RGB'); m.save(a,compress_level=1); return m
        time.sleep(1)
