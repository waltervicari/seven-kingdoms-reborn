#!/usr/bin/env python3
"""Las miniaturas de los monstruos y los dioses, del ícono de 1997 (I_UNIT*.RES), y las de la gente, de la foto de su personaje: vueltas foto por ComfyUI con RealVisXL V5.0 Lightning. La receta de cada
una está en caras.json: qué se pide, qué se evita, la semilla y cuánto se le deja cambiar. Con «base» parte de esa imagen y no del ícono ni del busto. Para rehacer una, cambiar su receta y correr, con ComfyUI abierto:

  arte/interfaz/retratos/caras.py [--comfy http://127.0.0.1:8188] NOMBRE...      sin nombres, las 23 del ícono

Las que llevan «busto» (ETNIA:CARGO) no salen del ícono sino de la foto del personaje del mapa, que deja bustos.py en capturas/. Hay que nombrarlas: unidad1 es el soldado normando; unidad1_minero, el minero. Con --a CARPETA se guardan ahí y no se pisa nada.

Quedan en frente3d/arte/interfaz/retratos/, a 736x608 y sin marco, que lo pone el panel; después hay que importarlas en Godot. GPL-3.0-or-later. Parte de 7k-moderno."""
import argparse
import io
import json
import pathlib
import sys
import time
import urllib.parse
import urllib.request

sys.dont_write_bytecode = True
RAIZ = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "herramientas"))
import recursos as R          # noqa: E402
from PIL import Image         # noqa: E402

a = argparse.ArgumentParser()
a.add_argument("--comfy", default="http://127.0.0.1:8188")
a.add_argument("--a", default=str(RAIZ / "frente3d/arte/interfaz/retratos"))
a.add_argument("--semillas", type=int, default=1, help="para elegir: tantas de cada una, con semillas seguidas (NOMBRE.1, NOMBRE.2...)")
a.add_argument("--sigue", action="store_true", help="no repite las que ya están en la carpeta de --a: para seguir una tanda cortada")
a.add_argument("nombres", nargs="*")
a = a.parse_args()
RECETAS = json.loads(pathlib.Path(__file__).with_name("caras.json").read_text())


def pedir(ruta, datos=None, tipo="application/json"):
    return urllib.request.urlopen(urllib.request.Request(a.comfy + ruta, datos, {"Content-Type": tipo} if datos else {}), timeout=60).read()


def icono(archivo, nombre):
    ruta = str(RAIZ / "juego/data/RESOURCE" / f"I_UNIT{archivo}.RES")
    im = next(i for i in R.Recurso(ruta).imagenes() if i.nombre == nombre)
    return R.a_pil(im, R.paleta_de(ruta)[0], None, True).convert("RGB").crop((2, 2, 44, 36))      # sin el filete dorado


def subir(nombre, im):
    b = io.BytesIO()
    im.save(b, "PNG")
    cuerpo = (f'--7k\r\nContent-Disposition: form-data; name="image"; filename="cara7k_{nombre}.png"\r\nContent-Type: image/png\r\n\r\n').encode() + b.getvalue()
    cuerpo += b'\r\n--7k\r\nContent-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n--7k--\r\n'
    return json.loads(pedir("/upload/image", cuerpo, "multipart/form-data; boundary=7k"))["name"]


def base(r):
    if "busto" in r and "base" not in r:
        return Image.open(RAIZ / f"capturas/busto_{r['busto'].replace(':', '_')}.png").convert("RGB")
    return Image.open(pathlib.Path(__file__).with_name(r["base"])).convert("RGB") if "base" in r else icono(*r["icono"])


def hacer(nombre, r, veces=4):
    foto = "base" in r or "busto" in r
    n = lambda clase, **e: {"class_type": clase, "inputs": e}
    g = {"1": n("CheckpointLoaderSimple", ckpt_name="RealVisXL_V5.0_Lightning_fp16.safetensors"),
         "2": n("CLIPTextEncode", clip=["1", 1], text=r["pide"]), "3": n("CLIPTextEncode", clip=["1", 1], text=r["evita"]),
         "4": n("LoadImage", image=subir(nombre, base(r))),
         "5": n("ImageScale", image=["4", 0], upscale_method="bicubic", width=1088 if foto else 1104, height=896, crop="disabled"),
         "b": n("ImageBlur", image=["5", 0], blur_radius=1 if foto else 16, sigma=0.3 if foto else 8.0), "6": n("VAEEncode", pixels=["b", 0], vae=["1", 2]),
         "7": n("KSampler", model=["1", 0], positive=["2", 0], negative=["3", 0], latent_image=["6", 0], seed=r["semilla"], steps=r["pasos"], cfg=r["cfg"],
                sampler_name="dpmpp_sde", scheduler="karras", denoise=r["fuerza"]),
         "8": n("VAEDecode", samples=["7", 0], vae=["1", 2]), "9": n("SaveImage", images=["8", 0], filename_prefix=f"caras7k/{nombre}")}
    cual = json.loads(pedir("/prompt", json.dumps({"prompt": g}).encode()))["prompt_id"]
    for _ in range(300):
        h = json.loads(pedir(f"/history/{cual}")).get(cual)
        if h and "9" not in h["outputs"]:      # falló, casi siempre por falta de memoria de la placa
            if veces == 1:
                sys.exit(f"{nombre}: ComfyUI no pudo hacerla")
            print("OTRA VEZ", nombre, flush=True)
            time.sleep(20)
            return hacer(nombre, r, veces - 1)
        if h:
            f = h["outputs"]["9"]["images"][0]
            im = Image.open(io.BytesIO(pedir("/view?" + urllib.parse.urlencode({k: f[k] for k in ("filename", "subfolder", "type")})))).convert("RGB")
            w = round(im.height * 736 / 608)
            x = (im.width - w) // 2
            im.crop((x, 0, x + w, im.height)).resize((736, 608), Image.LANCZOS).save(pathlib.Path(a.a) / f"{nombre}.webp", quality=90, method=6)
            return print("LISTA", nombre, flush=True)
        time.sleep(1)
    sys.exit(f"{nombre}: ComfyUI no contestó en cinco minutos")


for nombre in a.nombres or [k for k, r in RECETAS.items() if "busto" not in r]:
    r = RECETAS[nombre]
    for i in range(a.semillas):
        cual = nombre if a.semillas == 1 else f"{nombre}.{i + 1}"
        if not (a.sigue and (pathlib.Path(a.a) / f"{cual}.webp").exists()):
            hacer(cual, {**r, "semilla": r["semilla"] + i})
