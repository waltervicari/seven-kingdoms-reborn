#!/usr/bin/env python3
"""Saca siempre las mismas capturas de la propuesta (8 vistas x 2 luces) y muestra lo que costó cada una.
Uso: arte/terreno/tomas.py [--luz dorada] [--vista juego,costa] [--sin pasto,arboles] [--carpeta propuesta] [--repetir 2]
     arte/terreno/tomas.py --fijo --sin humo --carpeta antes      el viento y el agua en el mismo instante: dos corridas dan imágenes
                                                                  idénticas, y ./sk comparar muestra sólo lo que cambió
     arte/terreno/tomas.py --camaras "mar2=20,0,24,50,0;atras=-11.5,9.5,24,50,180"     otros lugares: x,z,ancho,grados,giro
Quedan en capturas/CARPETA/LUZ-VISTA.png; con --guardar, además, en docs/fotos. 7k-moderno, GPL-3.0-or-later"""
import argparse, json, os, pathlib, subprocess, sys

RAIZ = pathlib.Path(__file__).resolve().parents[2]
a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
a.add_argument("--luz"); a.add_argument("--vista"); a.add_argument("--sin", default="")
a.add_argument("--carpeta", default="propuesta"); a.add_argument("--repetir", type=int, default=1)
a.add_argument("--tamano", default="1920x1080"); a.add_argument("--importar", action="store_true")
a.add_argument("--costos", default="", help="partes a medir prendidas y apagadas, separadas por coma")
a.add_argument("--guardar", action="store_true", help="rehace los JPG de la bitácora (menos de 300 KB cada uno)")
a.add_argument("--camaras", default="", help='otras cámaras: "nombre=x,z,ancho,grados,giro;..."')
a.add_argument("--fijo", action="store_true", help="60 cuadros por segundo de reloj, tarde lo que tarde (el humo se sortea igual: --sin humo)")
a = a.parse_args()
destino = RAIZ / "capturas" / a.carpeta
e = dict(os.environ, SK_TOMAS=str(destino), SK_SIN=a.sin, SK_COSTOS=a.costos)
if a.vista: e["SK_VISTA"] = a.vista
if a.camaras: e["SK_CAMARAS"] = a.camaras
n = len(a.camaras.split(";")) if a.camaras else len(a.vista.split(",")) if a.vista else 8
todas = {}
for i in range(a.repetir):
    for luz in [a.luz] if a.luz else ["dorada", "mediodia"]:      # una corrida por luz: cada una entra en el límite de ./sk
        ajenos = subprocess.run(["pgrep", "-fc", "Godot_v4.8.*--path"], text=True, stdout=subprocess.PIPE).stdout.strip()
        r = subprocess.run([str(RAIZ / "sk"), "godot", "propuesta", "--nombre", f"{a.carpeta}-fin", "--tamano", a.tamano,
                            "--cuadros", str(70 + n * (62 + 222 * len([c for c in a.costos.split(",") if c])))]
                           + (["--importar"] if a.importar and not i else []) + (["--fijo", "60"] if a.fijo else []),
                           env=dict(e, SK_LUZ=luz), text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        avisos = [l for l in r.stdout.splitlines() if "wd.xic" not in l and "Mensajes de Godot" not in l and not l.startswith(("{", "capturas/"))]
        if avisos: print("\n".join(avisos))
        if r.returncode: sys.exit(r.returncode)
        print(f"{luz}: carga {os.getloadavg()[0]:.0f}, otros Godot al empezar: {ajenos}")
        for k, v in json.loads((destino / "medidas.json").read_text()).items():
            todas.setdefault(k, []).append(v)
for k, v in todas.items():
    m = min(v, key=lambda x: x["gpu_ms"])
    print(f"{k:18s} gpu {m['gpu_ms']:6.2f} ms (p95 {m['p95']:6.2f})  "
          f"{int(m['triangulos'])/1e3:6.0f} k tri  {int(m['dibujos'])} dibujos")
    for c in m.get("costos", {}):
        d = sorted(x["costos"][c] for x in v)
        print(f"    {c:14s} {d[len(d) // 2]:+6.2f} ms")
if a.guardar:
    from PIL import Image
    for k in todas:
        im = Image.open(destino / f"{k}.png").convert("RGB").resize((1600, 900), Image.LANCZOS)
        jpg = RAIZ / f"docs/fotos/terreno-{k}.jpg"
        for calidad in range(88, 40, -3):
            im.save(jpg, quality=calidad, optimize=True, progressive=True)
            if jpg.stat().st_size < 295_000: break
print(f"-> {destino.relative_to(RAIZ)}")
