#!/usr/bin/env python3
"""Los retratos que respiran: el mismo retrato quieto, vuelto un video corto que empieza en él (y con «vuelve», también termina en él), con Wan 2.2 (imagen a video, 14B, 4 pasos con lightx2v) en ComfyUI. La receta de
cada uno está en vivos.json: qué se mueve y sus partes: en la primera está casi quieto y pestañea; en la segunda respira hondo o gira la cabeza. Sólo librerías de Python y ffmpeg. Con ComfyUI abierto:

  arte/interfaz/retratos/vivos.py [--comfy http://127.0.0.1:8188] [--semilla N] [--a CARPETA] NOMBRE-1 NOMBRE-2...      sin nombres, todas las partes de todos

Deja CARPETA/NOMBRE-PARTE.mkv, de 33 a 81 cuadros sin pérdida a 736x608; después, vivos_video.py hace con ellos el video que usa el juego. GPL-3.0-or-later. Parte de 7k-moderno."""
import argparse
import json
import pathlib
import subprocess
import sys
import time
import urllib.parse
import urllib.request

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
a = argparse.ArgumentParser()
a.add_argument("--comfy", default="http://127.0.0.1:8188")
a.add_argument("--semilla", type=int)
a.add_argument("--a", type=pathlib.Path, default=RAIZ / ".sk/retratos-vivos")
a.add_argument("--retratos", type=pathlib.Path, default=RAIZ / "frente3d/arte/interfaz/retratos")
a.add_argument("--sigue", action="store_true", help="no repite las partes que ya están en la carpeta: para seguir una tanda cortada")
a.add_argument("--encola", type=int, metavar="VECES", help="sólo deja los pedidos en la cola de ComfyUI, cada uno con esa cantidad de semillas seguidas: sale NOMBRE-1_s7_00001_.png y así, y no hace falta quedarse")
a.add_argument("--junta", type=pathlib.Path, metavar="CARPETA", help="arma los videos con lo que dejó --encola en la carpeta de salida de ComfyUI (output/vivos7k): NOMBRE-1_s7.mkv")
a.add_argument("nombres", nargs="*")
a = a.parse_args()
RECETAS = json.loads((AQUI / "vivos.json").read_text())
ANCHO, ALTO, CUADROS = 736, 608, 81        # 5 segundos a 16 por segundo. La segunda parte no termina en el retrato: la vuelta la hace vivos_video.py, pasándola al revés. Obligadas a terminar en él, muchas caras casi no se mueven


def pedir(ruta, datos=None, tipo="application/json"):
    return urllib.request.urlopen(urllib.request.Request(a.comfy + ruta, datos, {"Content-Type": tipo} if datos else {}), timeout=120).read()


def subir(nombre):
    cuerpo = (f'--7k\r\nContent-Disposition: form-data; name="image"; filename="vivo7k_{nombre}.webp"\r\nContent-Type: image/webp\r\n\r\n').encode() + (a.retratos / f"{nombre}.webp").read_bytes()
    cuerpo += b'\r\n--7k\r\nContent-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n--7k--\r\n'
    return json.loads(pedir("/upload/image", cuerpo, "multipart/form-data; boundary=7k"))["name"]


def armar(clip, cuadros):
    a.a.mkdir(parents=True, exist_ok=True)
    f = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-c:v", "png", "-framerate", "16", "-i", "-", "-c:v", "ffv1", "-level", "3", "-g", "1", "-pix_fmt", "bgr0", "-f", "matroska", str(a.a / f".{clip}.parcial")],
                         stdin=subprocess.PIPE)
    for x in cuadros:
        f.stdin.write(x)
    f.stdin.close()
    if f.wait():
        sys.exit(f"{clip}: ffmpeg no pudo")
    (a.a / f".{clip}.parcial").rename(a.a / f"{clip}.mkv")      # con su nombre, sólo si está entero


def hacer(clip, mas=0):
    nombre, cual = clip.rsplit("-", 1)
    r = RECETAS["cada_uno"][nombre]
    parte = r["partes"][int(cual) - 1]
    semilla = a.semilla if a.semilla is not None else parte.get("semilla", RECETAS["semilla"])
    semilla += mas
    n = lambda clase, **e: {"class_type": clase, "inputs": e}
    g = {"1": n("CLIPLoader", clip_name="umt5_xxl_fp8_e4m3fn_scaled.safetensors", type="wan"),
         "2": n("CLIPTextEncode", clip=["1", 0], text=RECETAS["pide_quieto" if parte["cabeza"] == "quieta" else "pide"].replace("QUIEN", r["quien"]).replace("MUEVE", parte.get("mueve", r["mueve"])).replace("CABEZA", RECETAS["cabeza"].get(parte["cabeza"], ""))),
         "3": n("CLIPTextEncode", clip=["1", 0], text=RECETAS["evita"]), "4": n("VAELoader", vae_name="wan_2.1_vae.safetensors"), "5": n("LoadImage", image=subir(nombre)),
         "6": n("WanFirstLastFrameToVideo" if parte.get("vuelve") else "WanImageToVideo", positive=["2", 0], negative=["3", 0], vae=["4", 0], width=ANCHO, height=ALTO, length=parte.get("cuadros", CUADROS), batch_size=1, start_image=["5", 0], **({"end_image": ["5", 0]} if parte.get("vuelve") else {}))}
    for cual, k in (("high", 10), ("low", 20)):
        g[str(k)] = n("UNETLoader", unet_name=f"wan2.2_i2v_{cual}_noise_14B_fp8_scaled.safetensors", weight_dtype="default")
        g[str(k + 1)] = n("LoraLoaderModelOnly", model=[str(k), 0], lora_name=f"wan2.2_i2v_lightx2v_4steps_lora_v1_{cual}_noise.safetensors", strength_model=1.0)
        g[str(k + 2)] = n("ModelSamplingSD3", model=[str(k + 1), 0], shift=5.0)
    comun = dict(positive=["6", 0], negative=["6", 1], noise_seed=semilla, steps=4, cfg=1.0, sampler_name="euler", scheduler="simple")
    g["30"] = n("KSamplerAdvanced", model=["12", 0], latent_image=["6", 2], add_noise="enable", start_at_step=0, end_at_step=2, return_with_leftover_noise="enable", **comun)
    g["31"] = n("KSamplerAdvanced", model=["22", 0], latent_image=["30", 0], add_noise="disable", start_at_step=2, end_at_step=10000, return_with_leftover_noise="disable", **comun)
    g["32"] = n("VAEDecode", samples=["31", 0], vae=["4", 0])
    g["33"] = n("SaveImage", images=["32", 0], filename_prefix=f"vivos7k/{clip}" + (f"_s{semilla}" if a.encola else ""))
    desde = time.time()
    pedido = json.loads(pedir("/prompt", json.dumps({"prompt": g}).encode()))["prompt_id"]
    print("PEDIDO", clip, pedido, "semilla", semilla, flush=True)
    if a.encola:
        return
    while not (h := json.loads(pedir(f"/history/{pedido}")).get(pedido)):
        time.sleep(2)
    if h["status"]["status_str"] != "success":
        sys.exit(f"{clip}: {json.dumps(h['status'])[-900:]}")
    armar(clip, [pedir("/view?" + urllib.parse.urlencode({k: x[k] for k in ("filename", "subfolder", "type")})) for x in h["outputs"]["33"]["images"]])
    print("LISTO", clip, "semilla", semilla, round(time.time() - desde), "s", flush=True)


if a.junta:
    for clip in sorted({x.name.rsplit("_", 2)[0] for x in a.junta.glob("*_s*_*_.png")}):
        nombre, cual = clip.rsplit("_s", 1)[0].rsplit("-", 1)
        cuadros = sorted(a.junta.glob(f"{clip}_[0-9]*_.png"))
        faltan = RECETAS["cada_uno"][nombre]["partes"][int(cual) - 1].get("cuadros", CUADROS) - len(cuadros)
        if faltan or (a.a / f"{clip}.mkv").exists():
            print(clip, "ya estaba" if not faltan else f"no: tiene {len(cuadros)} cuadros, y la diferencia es {faltan}")
            continue
        armar(clip, [x.read_bytes() for x in cuadros])
        print("LISTO", clip, flush=True)
    sys.exit()
for clip in a.nombres or [f"{n}-{k + 1}" for n, r in RECETAS["cada_uno"].items() for k in range(len(r["partes"]))]:
    if not (a.sigue and (a.a / f"{clip}.mkv").exists()):
        for mas in range(a.encola or 1):
            hacer(clip, mas)
