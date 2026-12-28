"""La piel de una persona: cabeza, manos, pies y lo que la ropa deje a la vista, en una textura de 1024 que comparten todos sus aspectos.

    p = piel.Piel(c, a_la_vista)     # c = cuerpo.hacer(ficha); a_la_vista: por triángulo del cuerpo, si algún aspecto lo muestra
    p.uv(m)                          # las UV de MakeHuman pasadas a las de esta textura
    p.hornear(carpeta, nombre)       # NOMBRE_piel_{color,normal,orm}.png

Reparto (de 1024): la cabeza ocupa media textura, y las dos manos y los dos pies usan el mismo lugar, espejados. Lo que nadie muestra no se escribe.
  color    la piel fotográfica de MakeHuman, las cejas, el cuero cabelludo del color del pelo y la barba de un día
  normal   la forma del cuerpo grande (26.000 triángulos) sobre el chico, y poros y arrugas sacados del claroscuro de la foto
  orm      R oclusión, G rugosidad, B cuánta luz deja pasar (orejas, nariz, dedos)
7k-moderno. GPL-3.0-or-later.
"""
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import base
import cuerpo as C
import malla as M

TAM = 1024
# isla de MakeHuman: rectángulo (x0, y0, x1, y1) de sus UV, dónde cae acá (en 1024) y si va espejada
_R = {"cabeza": (.6405, .1480, .9945, .8190), "cuerpo": (.0085, .1375, .7525, .9745), "mano_d": (.3605, .0115, .5545, .1975), "mano_i": (.5695, .0105, .7635, .1965),
      "pie_d": (.0225, .0095, .1915, .1695), "pie_i": (.1975, .0095, .3665, .1695), "cuenca_d": (.0115, .5465, .0775, .6335), "cuenca_i": (.0855, .5465, .1515, .6335)}
_LUGAR = {"cabeza": (6, 6, .70), "cuerpo": (524, 6, .32), "mano_d": (524, 566, .66), "mano_i": (524, 566, .66), "pie_d": (796, 566, .55), "pie_i": (796, 566, .55), "cuenca_d": (950, 760, .36), "cuenca_i": (950, 760, .36)}
OJO = (796, 760, 140)                                            # el globo del ojo entero, en un cuadrado
_ESPEJO = {"mano_i", "pie_i", "cuenca_i"}


def R_suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lineal(c):
    c = np.asarray(c, float)
    return np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92)


def srgb(c):
    c = np.clip(np.asarray(c, float), 0, 1)
    return np.where(c > .0031308, 1.055 * c ** (1 / 2.4) - .055, c * 12.92)


def imagen(ruta):
    """RGBA en sRGB, de 0 a 1, con la fila 0 abajo."""
    im = bpy.data.images.load(str(ruta), check_existing=False)
    im.colorspace_settings.name = "Non-Color"
    a = np.empty(len(im.pixels), np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(im.size[1], im.size[0], im.channels).astype(np.float64)
    bpy.data.images.remove(im)
    return a


def guardar(ruta, a):
    """PNG de 8 bits, sin nada que cambie de una vez a otra. a: fila 0 abajo."""
    import struct
    import zlib
    a = (np.clip(a, 0, 1)[::-1] * 255 + .5).astype(np.uint8)
    h, w, k = a.shape
    filas = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, -1)], 1)
    trozo = lambda n, d: struct.pack(">I", len(d)) + n + d + struct.pack(">I", zlib.crc32(n + d))
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {3: 2, 4: 6}[k], 0, 0, 0)) + trozo(b"IDAT", zlib.compress(filas.tobytes(), 1)) + trozo(b"IEND", b""))


# ---------------------------------------------------------------- rayos
def arbol(ms):
    m = M.juntar([{"V": x["V"], "T": x["T"]} for x in ms])
    return BVHTree.FromPolygons(m["V"].tolist(), m["T"].tolist())


def _direcciones(n):
    """n direcciones de media esfera, repartidas parejo y más tupidas hacia arriba (coseno)."""
    i = np.arange(n) + .5
    r, a = np.sqrt(i / n), np.pi * (1 + 5 ** .5) * i
    return np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1 - i / n)], 1)


def oclusion(P, N, bvh, rayos=48, lejos=.35, sale=.002):
    """Por punto, cuánto cielo ve (0 a 1). Lo que tapa de lejos oscurece menos."""
    D = _direcciones(rayos)
    r = np.zeros(len(P))
    a = np.where(np.abs(N[:, 2:3]) < .9, [[0, 0, 1.0]], [[1.0, 0, 0]])
    t = M.unidad(np.cross(a, N))
    b = np.cross(N, t)
    for i in range(len(P)):
        o = Vector(P[i] + N[i] * sale)
        s = 0.0
        for d in D[:, :1] * t[i] + D[:, 1:2] * b[i] + D[:, 2:] * N[i]:
            h = bvh.ray_cast(o, Vector(d), lejos)
            s += 1.0 if h[0] is None else min(h[3] / lejos, 1) ** .6 * .8
        r[i] = s / rayos
    return r


def grosor(P, N, bvh, tope=.05):
    """Cuánto hay de carne detrás de cada punto."""
    r = np.full(len(P), tope)
    for i in range(len(P)):
        d = tope
        for g in ((0, 0, 0), (.35, .1, 0), (-.35, .1, 0)):
            v = Vector(M.unidad(-N[i] + np.array(g)))
            h = bvh.ray_cast(Vector(P[i] - N[i] * .0006), v, tope)
            if h[0] is not None and h[1].dot(v) > 0:
                d = min(d, h[3])
        r[i] = d
    return r


def _pecho(foto):
    """El color del pecho en una de esas fotos, en luz lineal."""
    return np.median(lineal(foto[1000:1400, 200:500].reshape(-1, 3)), 0)


def _foto(piel):
    """Cómo se llama la imagen de esa piel: lo dice su .mhmat (no todas terminan en «diffuse»)."""
    return next(l.split()[1].split("/")[-1] for l in open(base.uno(f"skins/{piel}/*.mhmat")) if l.startswith("diffuseTexture"))


# ---------------------------------------------------------------- la textura
class Piel:
    def __init__(self, c, a_la_vista=None, tam=TAM):
        self.c, self.tam = c, tam
        m = c.malla
        self.ve = np.ones(len(m["T"]), bool) if a_la_vista is None else a_la_vista
        self.ve = self.ve & (m["region"] != C.REGIONES.index("cadera"))

    def uv(self, m):
        r = np.zeros_like(m["UV"])
        for i, n in enumerate(C.ISLAS):
            k = m["isla"] == i
            if not k.any():
                continue
            x0, y0, x1, y1 = _R[n]
            x, y, s = _LUGAR[n]
            u = m["UV"][k]
            a = (x1 - u[..., 0]) if n in _ESPEJO else (u[..., 0] - x0)
            r[k] = np.stack([x + a * 2048 * s, y + (u[..., 1] - y0) * 2048 * s], -1) / 1024
        return r

    def uv_ojo(self, uv):
        x, y, l = OJO
        return (uv * l + [x, y]) / 1024

    def hornear(self, chica, pelo=None, color_pelo=(.10, .07, .05), encima=()):
        """chica: la malla del juego de cerca (con UV de MakeHuman, N, isla), contra la que se hornea el relieve. encima: pelo y barba, para oscurecer debajo."""
        c, m = self.c, self.c.malla
        SS = 2
        G = self.tam * SS
        k = self.ve & ~np.isin(m["isla"], [list(C.ISLAS).index(n) for n in _ESPEJO])     # del par, se hornea el derecho
        q = M.quedan(m, k)
        uv = self.uv(dict(UV=q["UV"], isla=m["isla"][k]))
        bvh = arbol([m, c.ojos])
        ao = oclusion(q["V"], q["N"], bvh, 48, .20)
        gr = grosor(q["V"], q["N"], arbol([m]))
        T = q["T"]
        attr = np.concatenate([q["V"][T], q["N"][T], q["UV"], ao[T][..., None], gr[T][..., None]], -1)
        A, hay = M.raster(uv, attr, G)
        A = M.rellenar(A, hay, 16 * SS)
        cerca = M.rellenar(np.where(hay, 1.0, 0)[..., None], hay, 16 * SS)[..., 0] > 0
        P, N, S = A[..., :3], M.unidad(A[..., 3:6]), A[..., 6:8]
        foto = imagen(base.uno(c.q.get("piel_imagen") or f"skins/{c.q['piel']}/{_foto(c.q['piel'])}"))[..., :3]
        if c.cara:                                               # del mismo tono que la cabeza
            foto = srgb(lineal(foto) * c.cara.tono())
            if "cuerpo_de" in c.q:                               # otra foto para el cuerpo (hay pieles con un calzón pintado), llevada al color de la suya
                otra = imagen(base.uno(f"skins/{c.q['cuerpo_de']}/{_foto(c.q['cuerpo_de'])}"))[..., :3]
                foto = srgb(lineal(otra) * _pecho(foto) / _pecho(otra))
            # en las fotos de los adultos y los mayores el cuerpo es más gris que la cara (hasta un 40 % más de azul): con el torso al aire se veía violáceo. Toma el tinte de la
            # tez y no queda más claro que ella; si es más oscuro, así se queda
            tez, suyo, luz = lineal([int(c.q["tez"][i:i + 2], 16) / 255 for i in (1, 3, 5)]), _pecho(foto), np.array([.2126, .7152, .0722])
            foto = srgb(lineal(foto) * tez / suyo * min(1.04, suyo @ luz / (tez @ luz)))
        if "retocar" in c.q:                                     # la ficha puede pintar sobre la piel entera, en las UV de MakeHuman
            foto = c.q["retocar"](foto)
        col = M.muestra(foto, S)
        media = np.median(foto[1000:1400, 200:500].reshape(-1, 3), 0)
        # ------------ poros y arrugas: lo oscuro y fino de la foto está hundido
        luz = lineal(col) @ [.3, .5, .2]
        luz = np.where(cerca, luz, luz[cerca].mean())
        fino = luz / np.maximum(M.difuminar(luz, 5 * SS), 1e-3) - 1
        medio = M.difuminar(luz, SS) / np.maximum(M.difuminar(luz, 14 * SS), 1e-3) - 1
        h = np.clip(fino, -.5, .35) * .9 + np.clip(medio, -.4, .3) * 1.6
        # ------------ la cabeza: la de cara.py, que ya trae cejas, barba corta y relieve; o la foto con las cejas de los paquetes dibujadas
        pelo_ = np.asarray(color_pelo, float)
        fino_t = None
        if c.cara:
            piel_, rel = c.cara.piel()
            rug_cara = np.asarray(c.cara.rugosidad(), float)[..., 1:2]
            k = np.clip((P[..., 2] - .845) / .012, 0, 1)[..., None] * (S[..., 0:1] > .60)
            col = col * (1 - k) + M.muestra(np.asarray(piel_, float), S) * k
            fino_t = (M.muestra(np.asarray(rel, float), S) * 2 - 1) * k
            h = h * (1 - k[..., 0])
            k_cara = k
        else:
            col, h = self._cejas(col, h, P, N, hay, pelo_)
        if encima and not c.cara:
            tapa = self._debajo(P, N, hay, encima)
            col = srgb(lineal(col) * (1 - .86 * tapa[..., None]) + lineal(pelo_) * .55 * .86 * tapa[..., None])
        # ------------ relieve grande: del cuerpo de 26.000 triángulos al del juego
        kc = ~np.isin(chica["isla"], [list(C.ISLAS).index(n) for n in _ESPEJO])
        ch = dict(chica, T=chica["T"][kc], UV=chica["UV"][kc], isla=chica["isla"][kc])
        uvc = self.uv(ch)
        t, s = M.tangentes(ch["V"], ch["T"], uvc, ch["N"])
        B, hb = M.raster(uvc, np.concatenate([ch["N"][ch["T"]], t, s[..., None]], -1), G)
        B = M.rellenar(B, hb, 18 * SS)
        nt = M.a_tangente(N, B[..., :3], B[..., 3:6], B[..., 6])
        nt[~(cerca & (np.linalg.norm(B[..., :3], axis=-1) > .1))] = [0, 0, 1]
        gy, gx = np.gradient(h)
        fuerza = 2.1
        nt = M.unidad(np.stack([nt[..., 0] - gx * fuerza, nt[..., 1] - gy * fuerza, nt[..., 2]], -1))
        if fino_t is not None:
            nt = M.unidad(np.stack([nt[..., 0] + fino_t[..., 0], nt[..., 1] + fino_t[..., 1], nt[..., 2]], -1))
        # ------------ oclusión, rugosidad y luz que pasa
        ocl = np.clip(A[..., 8] * 1.12, 0, 1) * np.clip(1 + .9 * np.minimum(medio, 0), .5, 1)
        frente = np.clip(-N[..., 1], 0, 1)
        cabeza = P[..., 2] > .86
        grasa = np.where(cabeza, frente * np.exp(-(P[..., 0] / .020) ** 2), 0)      # frente, nariz y mentón
        rojo = np.clip((col[..., 0] - col[..., 1]) - (media[0] - media[1]) - .06, 0, .2) / .2
        rug = .56 - .13 * grasa - .10 * rojo * cabeza + np.clip(-fino * .5, -.05, .12) + .07 * ~cabeza
        if c.cara:                                               # la de cara.py sabe dónde hay poros, barba y pelo pintado
            rug = rug * (1 - k_cara[..., 0]) + M.muestra(rug_cara, S)[..., 0] * k_cara[..., 0]
        fina = R_suave(.0395, .0425, np.abs(P[..., 0])) * (np.abs(P[..., 2] - .935) < .035) + np.exp(-(P[..., 0] / .010) ** 2) * (P[..., 1] < c.ojos["V"][:, 1].min() - .006) * (np.abs(P[..., 2] - .915) < .02) + (np.abs(P[..., 0]) > .28)
        pasa = np.clip(1 - A[..., 9] / .020, 0, 1) ** 1.3 * np.clip(fina, 0, 1)      # orejas, punta de la nariz y dedos: en los párpados no, que atrás está el ojo
        orm = np.stack([ocl, np.clip(rug, .2, .95), pasa], -1)
        col, nt, orm = (np.where(cerca[..., None], a, v) for a, v in ((col, media), (nt, [0, 0, 1.0]), (orm, [1, .6, 0])))
        col, nt, orm = self._ojo(col, nt, orm, SS)
        red = lambda a: a.reshape(self.tam, SS, self.tam, SS, -1).mean((1, 3))
        nr = red(nt)
        orm = red(orm)
        orm[..., 1] = np.clip(np.sqrt(orm[..., 1] ** 2 + .30 * (1 - np.linalg.norm(nr, axis=-1))), 0, 1)
        return {"color": srgb(red(lineal(col))), "normal": M.unidad(nr) * .5 + .5, "orm": orm}

    def _cejas(self, col, h, P, N, hay, pelo):
        """Las cejas de MakeHuman son láminas con transparencia un milímetro delante de la piel: se dibujan sobre ella."""
        j = self.c.cejas
        im = j["imagen"]
        bvh = BVHTree.FromPolygons(j["V"].tolist(), j["T"].tolist())
        lo, hi = j["V"].min(0) - .004, j["V"].max(0) + .004
        ys, xs = np.nonzero(hay & ((P > lo) & (P < hi)).all(-1))
        col, h = col.copy(), h.copy()
        for y, x in zip(ys, xs):
            o, d = Vector(P[y, x] - N[y, x] * .004), Vector(N[y, x])
            p, _, i, _ = bvh.ray_cast(o, d, .012)
            if p is None:
                continue
            a, b, c = j["V"][j["T"][i]]
            n = np.cross(b - a, c - a)
            w = np.array([np.dot(np.cross(c - b, np.array(p) - b), n), np.dot(np.cross(a - c, np.array(p) - c), n)]) / (n @ n)
            u = w[0] * j["UV"][i, 0] + w[1] * j["UV"][i, 1] + (1 - w.sum()) * j["UV"][i, 2]
            al = M.muestra(im, u[None])[0]
            k = np.clip(al[3] * 1.05, 0, 1)
            col[y, x] = srgb(lineal(col[y, x]) * (1 - k) + lineal(pelo) * k * .8)
            h[y, x] += k * .10
        return col, h

    def _debajo(self, P, N, hay, encima):
        """Dónde hay pelo encima, borroso."""
        bvh = arbol(encima)
        paso = 4
        t = np.zeros(hay.shape)
        hy = hay[::paso, ::paso] & (P[::paso, ::paso, 2] > .80)
        c = np.zeros(hy.shape)
        for y, x in zip(*np.nonzero(hy)):
            p = bvh.ray_cast(Vector(P[y * paso, x * paso] - N[y * paso, x * paso] * .002), Vector(N[y * paso, x * paso]), .035)
            c[y, x] = p[0] is not None
        t = np.kron(c, np.ones((paso, paso)))
        return np.clip(M.difuminar(t, paso * 1.5), 0, 1)

    def _ojo(self, col, nt, orm, SS):
        im = self.c.ojos["imagen"] if self.c.cara else imagen(base.uno(f"eyes/materials/{self.c.q.get('ojos', 'brown')}_eye.png"))
        x, y, l = [v * SS for v in OJO]
        u = (np.arange(l) + .5) / l
        a = M.muestra(im, np.stack(np.meshgrid(u, u), -1))[..., :3]
        col, nt, orm = col.copy(), nt.copy(), orm.copy()
        col[y:y + l, x:x + l] = a * .92
        nt[y:y + l, x:x + l] = [0, 0, 1]
        orm[y:y + l, x:x + l] = [.92, .12, 0]
        return col, nt, orm
