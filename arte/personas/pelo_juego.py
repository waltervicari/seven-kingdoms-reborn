"""El pelo y la barba, del taller a la partida: dos maneras, para elegir mirándolas.

    laminas   mechones con recorte de transparencia: la geometría que da la ficha, con su dibujo de hebras. Suelto en los bordes; cuesta más triángulos
    macizo    una sola piel que envuelve a las láminas, sin transparencia, con las hebras en el relieve. El borde es de casco

Se eligieron las láminas (25-12-2026), mirándolas en el juego a 9 y a 24 casilleros, sin MSAA, con 2x y con 4x: de cerca el macizo es un casco, y a la cámara de
juego se ven igual, también sin MSAA. armar.py --macizo hace el otro, para comparar.

La textura es de 512 por persona, y armar.py pone la de las tres una debajo de la otra en ETNIA_pelo_{color,normal}.webp: R cuánta luz le toca a la hebra, G qué mechón es, B si es una cana, A el recorte.
El color lo pone el sombreador, así cada individuo tiene el suyo. 7k-moderno. GPL-3.0-or-later.
"""
import bpy
import numpy as np

import cuerpo as C
import malla as M
import prendas as R
from piel import lineal, srgb

TAM = 512


class Pelo:
    def __init__(self, malla, tris, clase=0, opaco=False, juego=None):
        self.malla, self.tris, self.clase, self.opaco = malla, tris, clase, opaco
        self.juego = juego                                       # el que hizo aparte quien peinó, para la cámara de juego. Si no hay, sale de achicar el otro


def preparar(c, tupido=False):
    """Junta todo lo que lleva la cabeza en una textura. Devuelve ([(malla con UV en ella)], imágenes, las del nivel de juego). tupido: para el macizo, un solo dibujo sin recorte."""
    if not c.pelos:
        return [], None, []
    distintas = []
    if tupido:                                                  # sólo para la comparación
        c.pelos = [(c.pelos[0][0], m, c.pelos[0][2]) for _, m, _ in c.pelos]
    for n, m, a in c.pelos:
        if n not in [d[0] for d in distintas]:
            distintas.append((n, a))
    k = len(distintas)
    col = int(np.ceil(np.sqrt(k)))
    lado = 1 / col
    out = np.zeros((TAM, TAM, 4))
    lugar = {}
    for i, (n, a) in enumerate(distintas):
        x, y = i % col, i // col
        t = TAM // col
        lugar[n] = (x / col, y / col)
        if a is None or a.ndim == 1:
            im = np.concatenate([np.full((t, t, 2), .5), np.zeros((t, t, 1)), np.ones((t, t, 1))], -1)
        else:
            f = max(a.shape[0] // t, 1)
            b = a[:t * f, :t * f].reshape(t, f, t, f, -1).mean((1, 3)) if a.shape[0] >= t else M.muestra(a, np.stack(np.meshgrid((np.arange(t) + .5) / t, (np.arange(t) + .5) / t), -1))
            al = b[..., 3:4] if b.shape[-1] == 4 else np.ones(b.shape[:2] + (1,))
            luz = lineal(b[..., :3]) @ [.2126, .7152, .0722]
            medio = np.average(luz, weights=al[..., 0] + 1e-6)
            luz = np.clip(luz / max(medio, 1e-5) * .5, 0, 1)[..., None]
            luz = M.rellenar(luz, al[..., 0] > .25, 12)
            if not n.startswith("pelo_"):                        # los de los paquetes se dibujan mezclando, no recortando: hay que tupirlos
                al = np.clip(al * 1.9, 0, 1)
            cana = np.zeros_like(luz)
            if c.q.get("canas", 0) or c.q.get("canas_barba", 0):
                sat = lambda x: (x.max(-1, keepdims=True) - x.min(-1, keepdims=True)) / np.maximum(x.max(-1, keepdims=True), 1e-4)
                propia = sat(np.asarray([lineal(int(c.q.get("pelo_color", "#1a1512")[i:i + 2], 16) / 255) for i in (1, 3, 5)]))
                cana = np.clip(1 - (sat(lineal(b[..., :3])) - .08) / max(float(propia[0]) - .08, .05), 0, 1)
            im = np.concatenate([luz, M.difuminar(luz, 3), cana, al], -1)
        out[y * t:(y + 1) * t, x * t:(x + 1) * t] = im if not tupido else np.concatenate([M.rellenar(im[..., :3], al[..., 0] > .5, t), im[..., 3:] * 0 + 1], -1)
    def con_lugar(n, m):
        uv = m["UV"]
        if np.ptp(uv.reshape(-1, 2), 0).max() > 1.001:           # las que se repiten a lo ancho: cada triángulo, al primer dibujo
            uv = uv - np.floor(uv.min(1, keepdims=True) + 1e-6)
            uv = np.where(uv.max(1, keepdims=True) > 1, uv / np.maximum(uv.max(1, keepdims=True), 1), uv)
        return dict(m, UV=np.asarray(lugar[n]) + (np.clip(uv, 0, 1) * .98 + .01) * lado)
    ms = [con_lugar(n, m) for n, m, _ in c.pelos]
    ms_juego = [con_lugar(n, m) for n, m, _ in c.pelos_juego if n in lugar] if not tupido else []
    g = out[..., 0]
    gy, gx = np.gradient(M.difuminar(g, 1))
    nor = M.unidad(np.stack([-gx * 5, -gy * 5, np.ones_like(g)], -1)) * .5 + .5
    return ms, {"color": out, "normal": nor}, ms_juego


def bien_peinado(c, m, cuanto=.65):
    """Las normales de las láminas miran como las de la cabeza que tienen debajo: se iluminan como una cabellera y no como papelitos."""
    ce = np.array([0, .005, .930])
    n = M.unidad(m["V"] - ce)
    fuera = np.where((m["N"] * n).sum(1, keepdims=True) < 0, -1, 1) * m["N"]
    return dict(m, N=M.unidad(n * cuanto + fuera * (1 - cuanto)))


def laminas(c, ms, juego=(), tris=(2200, 420, 100)):
    una = lambda x: bien_peinado(c, M.juntar([{k: m[k] for k in ("V", "T", "UV", "N", "W")} for m in x]))
    return [Pelo(una(ms), tris, juego=una(juego) if juego else None)] if ms else []


def macizo(c, ms, juego=(), tris=(1100, 260, 90), voxel=.0045):
    """La cáscara que envuelve todos los mechones."""
    if not ms:
        return []
    m = M.juntar([{k: m[k] for k in ("V", "T", "UV")} for m in ms])
    ob = C.a_objeto("cascara", m)
    s = ob.modifiers.new("s", "SOLIDIFY")
    s.thickness, s.offset = .007, 0
    r = ob.modifiers.new("r", "REMESH")
    r.mode, r.voxel_size = "VOXEL", voxel
    a = ob.modifiers.new("a", "SMOOTH")
    a.iterations, a.factor = 4, .5
    R._aplicar(ob)
    h = C.de_objeto(ob)
    bpy.data.objects.remove(ob)
    # las hebras corren de la coronilla para afuera
    d = h["V"] - [0, .015, .975]
    ang, baja = np.arctan2(d[:, 0], -d[:, 1]) / (2 * np.pi) + .5, np.linalg.norm(d, axis=1) / .18
    uv = np.stack([ang[h["T"]] * 3, np.clip(baja[h["T"]], 0, 1)], -1)
    h["UV"] = uv
    h["W"] = np.zeros((len(h["V"]), len(C.NOMBRES)))
    k = np.clip((.90 - h["V"][:, 2]) / .07, 0, 1) * (h["V"][:, 1] > 0)
    h["W"][:, C.NOMBRES.index("cabeza")], h["W"][:, C.NOMBRES.index("pelo")] = 1 - k, k
    return [Pelo(h, tris, opaco=True)]
