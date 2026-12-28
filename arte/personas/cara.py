"""La cabeza de una persona a partir de su ficha (rasgos/ETNIA.py): la piel con el tono de su pueblo, las cejas y la barba corta pintadas en ella,
y el pelo y la barba como geometría propia. Lo usan mirar.py y quien arme el cuerpo del juego. Cómo se escribe una ficha: rasgos/LEEME.md.

    import base, cara
    q = base.leer("maya")[0]
    c = cara.Cabeza(q)                       # la malla, y para cada punto de la textura, dónde cae en la cara
    color, normal = c.piel()                 # dos imágenes de 2048 con la distribución de MakeHuman; sólo la cabeza y el cuello
    c.rugosidad()                            # después de piel(): otra, de un canal, con el brillo de la frente y la nariz y lo mate de los poros y la barba
    for o in c.pelo(): ...                   # objetos con su material: "pelo_..." van recortados por el alfa. c.pelo("juego"): lo mismo con unos 300 triángulos
    c.ojos()                                 # con su color, la sombra de los párpados y hacia dónde miran

Las zonas (barba, cejas, cuero cabelludo) se dicen en metros sobre la cabeza neutra de MakeHuman, así que sirven para cualquier cara.
Nunca se guarda la textura del cuerpo entero: lo que no es cabeza y cuello sale liso. 7k-moderno. GPL-3.0-or-later.
"""
import math
import zlib

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import base
import pelo

N = 2048
CORTE = 1.385                                 # más abajo, en la cabeza neutra, ya no es de la cara: va vestido


# ---------- cuentas de imagen ----------
def lineal(c):
    c = np.asarray(c, float)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(np.asarray(c, float), 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


def hexa(h):
    """'#c79a74' en luz lineal."""
    return lineal([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def suave(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _dado(i, j, s):
    """Azar repetible de 0 a 1 para enteros."""
    h = (np.asarray(i).astype(np.int64) * 374761393 + np.asarray(j).astype(np.int64) * 668265263 + s * 982451653) & 0x7fffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0x7fffffff
    return ((h ^ (h >> 16)) & 0xffff) / 65535.0


def ruido(x, y, s=0):
    i, j = np.floor(x), np.floor(y)
    fx, fy = x - i, y - j
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b, c, d = _dado(i, j, s), _dado(i + 1, j, s), _dado(i, j + 1, s), _dado(i + 1, j + 1, s)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def nubes(x, y, s=0, n=4):
    r, a, t = 0, .5, 0
    for k in range(n):
        r = r + a * ruido(x * 2 ** k, y * 2 ** k, s + k)
        t += a
        a /= 2
    return r / t


def borroso(im, r):
    """Promedio de cajas, tres pasadas: casi una campana."""
    im = np.asarray(im, float)
    for _ in range(3):
        for eje in (0, 1):
            k = np.cumsum(np.concatenate([np.repeat(np.take(im, [0], eje), r + 1, eje), im, np.repeat(np.take(im, [-1], eje), r, eje)], eje), eje)
            im = (np.take(k, range(2 * r + 1, k.shape[eje]), eje) - np.take(k, range(0, k.shape[eje] - 2 * r - 1), eje)) / (2 * r + 1)
    return im


def rellenar(im, hay):
    """Lo que no hay, del color de lo que tiene más cerca: así, de lejos (con la textura achicada), no asoma otro color en las costuras."""
    c, w = im * hay[..., None], hay.astype(np.float32)[..., None]
    pisos = []
    while c.shape[0] > 1:
        pisos.append((c, w))
        junta = lambda a: a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]
        c, w = junta(c), junta(w)
        c, w = c / np.maximum(w, 1e-6), (w > 0).astype(np.float32)
        c *= w
    for d, v in pisos[::-1]:
        c = d * v + c.repeat(2, 0).repeat(2, 1) * (1 - v)
    return c


def normales(alto, fuerza):
    """Del relieve al mapa de normales (el de Godot y glTF, con el verde hacia arriba)."""
    dx = (np.roll(alto, -1, 1) - np.roll(alto, 1, 1)) * fuerza
    dy = (np.roll(alto, -1, 0) - np.roll(alto, 1, 0)) * fuerza
    n = np.stack([-dx, -dy, np.ones_like(alto)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True) * .5 + .5


def abrir(ruta):
    im = bpy.data.images.load(ruta, check_existing=True)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(h, w, 4)


def imagen(nombre, a, color=True):
    """Una imagen de Blender, empaquetada, de una matriz de 0 a 1 (ya en sRGB si es color)."""
    a = np.asarray(a, np.float32)
    if a.shape[-1] == 3:
        a = np.concatenate([a, np.ones(a.shape[:2] + (1,), np.float32)], -1)
    im = bpy.data.images.new(nombre, a.shape[1], a.shape[0], alpha=True)
    if not color:
        im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(np.clip(a, 0, 1).ravel())
    im.pack()
    return im


def material(nombre, color, normal=None, aspero=.6, alfa=False, rugosa=None):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    p = n["Principled BSDF"]
    p.inputs["Roughness"].default_value = aspero
    if isinstance(color, bpy.types.Image):
        t = n.new("ShaderNodeTexImage")
        t.image = color
        l.new(t.outputs["Color"], p.inputs["Base Color"])
        if alfa:
            l.new(t.outputs["Alpha"], p.inputs["Alpha"])
    else:
        p.inputs["Base Color"].default_value = (*color, 1)
    if normal:
        t, k = n.new("ShaderNodeTexImage"), n.new("ShaderNodeNormalMap")
        t.image = normal
        l.new(t.outputs["Color"], k.inputs["Color"])
        l.new(k.outputs["Normal"], p.inputs["Normal"])
    if rugosa:                                                       # en el verde, como lo quiere glTF
        t, k = n.new("ShaderNodeTexImage"), n.new("ShaderNodeSeparateColor")
        t.image = rugosa
        l.new(t.outputs["Color"], k.inputs["Color"])
        l.new(k.outputs["Green"], p.inputs["Roughness"])
    return m


def objeto(nombre, verts, caras, uvs=None, mat=None, normales_de=None):
    """uvs: una por esquina de cara, en orden."""
    m = bpy.data.meshes.new(nombre)
    m.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(map(int, c)) for c in caras])
    if uvs is not None:
        m.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(uvs, np.float32).ravel())
    m.shade_smooth()
    if normales_de is not None:
        m.normals_split_custom_set_from_vertices([tuple(map(float, v)) for v in normales_de])
    if mat:
        m.materials.append(mat)
    o = bpy.data.objects.new(nombre, m)
    bpy.context.scene.collection.objects.link(o)
    return o


# ---------- la cabeza ----------
class Cabeza:
    def __init__(self, q):
        self.q = q
        b = self.b = base.persona(q, piel=None)
        m = b.data
        nv = len(m.vertices)
        self.p0 = np.empty(nv * 3)                         # la cabeza neutra
        (m.shape_keys.key_blocks[0].data if m.shape_keys else m.vertices).foreach_get("co", self.p0)
        self.p0 = self.p0.reshape(-1, 3)
        guarda = [(x, x.show_viewport) for x in b.modifiers]
        for x, _ in guarda:
            x.show_viewport = False
        e = b.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        self.p = np.empty(nv * 3)
        e.vertices.foreach_get("co", self.p)
        self.p = self.p.reshape(-1, 3)
        for x, v in guarda:
            x.show_viewport = v
        self.grupos = {g.name: np.zeros(nv, bool) for g in b.vertex_groups}
        nombres = [g.name for g in b.vertex_groups]
        for v in m.vertices:
            for g in v.groups:
                if g.weight > 0:
                    self.grupos[nombres[g.group]][v.index] = True
        uv = np.empty(len(m.loops) * 2)
        m.uv_layers[0].data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 2)
        self.caras, self.cuv = [], []
        cuerpo = self.grupos["body"]
        for f in m.polygons:
            if all(cuerpo[i] for i in f.vertices):
                self.caras.append(tuple(f.vertices))
                self.cuv.append(uv[f.loop_start:f.loop_start + f.loop_total])
        self.n = self._normales(self.p)
        self.n0 = self._normales(self.p0)
        ojos = (self.grupos["joint-l-eye"], self.grupos["joint-r-eye"])
        self.ojo = sum(self.p[g].mean(0) for g in ojos) / 2               # entre los dos ojos
        self.largo_ojo = [(self.p[self.grupos[g]].mean(0), np.linalg.norm(self.p[self.grupos[g]] - self.p[self.grupos[g]].mean(0), axis=1).max()) for g in ("helper-l-eye", "helper-r-eye")]
        k = q.get("corto")
        if k and k.get("alto"):                                          # el cuero cabelludo, inflado: lo corto no lleva geometría
            d = pelo.borde_pelo(self.p0, **q.get("linea", {}))
            bulto = .8 + .4 * ruido(self.p0[:, 0] * 70 + self.p0[:, 1] * 31, self.p0[:, 2] * 70 - self.p0[:, 1] * 43, 9)
            sube = k["alto"] * np.interp(d, (-.001, .008, .025, .050, .085), (0, .40, .80, 1, 1.45)) * bulto      # en el borde es un milímetro: si no, parece un gorro
            for aro in [x for x in self._lista("adornos") if x["estilo"] == "isicoco"]:   # las motas se apilan a los dos lados del aro, y adentro hacen cúpula
                import peinados
                cu = peinados.curva_isicoco(self, **{x: aro[x] for x in ("z", "baja", "centro") if x in aro})
                lejos = np.linalg.norm(self.p0[:, None] - cu[None], axis=2).min(1)
                medio = cu.mean(0)
                adentro = suave(1.02, .55, np.linalg.norm((self.p0 - medio)[:, :2], axis=1) / np.linalg.norm((cu - medio)[:, :2], axis=1).mean()) * (self.p0[:, 2] > 1.63)
                sube = sube * (.80 + .20 * adentro) + .0055 * adentro + .0018 * np.exp(-((lejos - .011) / .007) ** 2) * (d > .01)
            self.p = self.p + self.n * (sube * ~self.grupos["ears"])[:, None]
            self.n = self._normales(self.p)
        self.p_pelo = self.p                                             # donde se apoya el pelo
        if k and k["tipo"] in ("peinado", "tazon", "sakayaki"):          # debajo de un peinado la piel va un poco hundida: si no, asoma entre los mechones
            import peinados
            d = pelo.borde_pelo(self.p0, **q.get("linea", {}))
            if k["tipo"] == "tazon":
                d = np.minimum(d, self.p0[:, 2] - peinados.corte_tazon(self.p0[:, 1]) - .004)
            if k["tipo"] == "sakayaki":
                d = np.where(peinados.en_coronilla(self.p0, .058, .020), 0, d)
            self.p = self.p - self.n * (.0022 * suave(.004, .016, d) * ~self.grupos["ears"])[:, None]
        self._mapa()

    def _lista(self, clase):
        k = self.q.get(clase)
        return list(k) if isinstance(k, (list, tuple)) else [k] if k else []

    def neutro(self):
        """La cabeza neutra, para tirarle rayos."""
        if not hasattr(self, "_neutro"):
            self._neutro = BVHTree.FromPolygons([Vector(map(float, v)) for v in self.p0], [f for f in self.caras if self.p0[list(f), 2].min() > 1.15 and not all(self.grupos["ears"][i] for i in f)])
        return self._neutro

    def _normales(self, p):
        n = np.zeros_like(p)
        for f in self.caras:
            q = p[list(f)]
            k = np.cross(q[2] - q[0], (q[3] if len(f) == 4 else q[1]) - q[1] if len(f) == 4 else q[2] - q[1])
            n[list(f)] += k
        return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)

    def _mapa(self):
        """Para cada punto de la textura: el lugar en la cabeza neutra (m0), en la de esta persona (mp) y para dónde mira (mn)."""
        dat = np.concatenate([self.p0, self.p, self.n, self.grupos["lips"][:, None], self.grupos["ears"][:, None], self.n0], 1)
        r = np.zeros((N, N, 14), np.float32)
        hay = np.zeros((N, N), bool)
        for f, uv in zip(self.caras, self.cuv):
            if self.p0[list(f), 2].max() < CORTE - .05:
                continue
            for t in ((0, 1, 2), (0, 2, 3)) if len(f) == 4 else ((0, 1, 2),):
                a, b, c = (uv[i] * N - .5 for i in t)
                x0, y0 = np.floor(np.minimum(np.minimum(a, b), c)).astype(int)
                x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int)
                det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
                if abs(det) < 1e-9:
                    continue
                y, x = np.mgrid[max(y0, 0):min(y1, N - 1) + 1, max(x0, 0):min(x1, N - 1) + 1]
                w1 = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / det
                w2 = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / det
                d = (w1 >= -.02) & (w2 >= -.02) & (w1 + w2 <= 1.02)
                if not d.any():
                    continue
                w = np.stack([1 - w1[d] - w2[d], w1[d], w2[d]], 1)
                r[y[d], x[d]] = w @ dat[[f[i] for i in t]]
                hay[y[d], x[d]] = True
        self.hay = hay
        for _ in range(10):                               # un borde alrededor, para que no se vea la costura
            falta = ~hay
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                k = np.roll(hay, (dy, dx), (0, 1)) & falta
                r[k] = np.roll(r, (dy, dx), (0, 1))[k]
                hay = hay | k
                falta = ~hay
        self.borde = hay
        self.m0, self.mp, self.mn, self.labios, self.orejas, self.mn0 = r[..., :3], r[..., 3:6], r[..., 6:9], r[..., 9], r[..., 10], r[..., 11:]

    # ---------- la piel ----------
    def zona_tono(self):
        """Mejillas y frente: donde se mide el color de la piel."""
        x, y, z = np.moveaxis(self.m0, -1, 0)
        return self.hay & (y < -.09) & (((np.abs(x) > .03) & (np.abs(x) < .055) & (z > 1.495) & (z < 1.525)) | ((np.abs(x) < .04) & (z > 1.595) & (z < 1.62)))

    def fuente(self, nombre):
        """La piel de los paquetes, en luz lineal, y su mapa de normales si trae."""
        ficha = open(base.uno(f"skins/{nombre}/*.mhmat")).read().split("\n")
        busca = lambda k: next((x.split(None, 1)[1].strip() for x in ficha if x.startswith(k + " ")), None)
        n = busca("normalmapTexture")
        return lineal(abrir(base.uno(f"skins/{nombre}/{busca('diffuseTexture')}"))[..., :3]), n and abrir(base.uno(f"skins/{nombre}/{n}"))[..., :3]

    def tono(self):
        """Por cuánto hay que multiplicar (en luz lineal) la piel de los paquetes para que dé la tez de la ficha."""
        return hexa(self.q["tez"]) / np.median(self.fuente(self.q["piel"])[0][self.zona_tono()], 0)

    def piel(self):
        q, z = self.q, self.zona_tono()
        meta = hexa(q["tez"])
        c, nm = self.fuente(q["piel"])
        c = c * (meta / np.median(c[z], 0))
        for otra, cuanto in q.get("piel_mezcla", {}).items():        # p. ej. {"old_asian_male": .4}: arrugas y manchas de otra
            d, dn = self.fuente(otra)
            c = c * (1 - cuanto) + d * (meta / np.median(d[z], 0)) * cuanto
            nm = nm if nm is not None else dn
        if q.get("contraste", 1.0) != 1.0:                           # menos: una cara más pareja; más: marcas y arrugas más hondas
            liso = np.stack([borroso(c[..., k], 40) for k in range(3)], -1)
            c = liso * np.maximum(c / np.maximum(liso, 1e-4), .02) ** q["contraste"]
        self.color = np.clip(c, 0, 1).astype(np.float32)
        self.alto = np.zeros((N, N), np.float32)                     # relieve de lo pintado: pelo corto, cejas
        x, y, z = np.moveaxis(self.m0, -1, 0)
        self.cabeza = self.borde & (z > CORTE - .03)
        self.pelito = np.zeros((N, N), np.float32)                   # cuánto pelo pintado hay: mate
        self._calva()
        self._edad()
        self._colores()
        self._rincones()
        self._parpados()
        self._corto()
        self._cejas()
        self._sombra_barba()
        luz = np.sqrt(np.clip(c @ np.array([.2126, .7152, .0722]), 1e-5, 1)) / math.sqrt(meta @ [.2126, .7152, .0722])
        fino = borroso(luz, 1) - borroso(luz, 6)
        grueso = np.clip(borroso(luz, 3) - borroso(luz, 12), -.12, .05)      # las arrugas de la foto también son hondas
        a, b, h = (self.m0[..., k].astype(float) for k in range(3))
        zona = 1 + 1.3 * np.exp(-((a / .022) ** 2 + ((h - 1.515) / .022) ** 2)) * (b < -.12)          # la nariz tiene los poros más abiertos
        self.poros = ((_dado(np.floor(a * 1500 + b * 700), np.floor(h * 1500 - b * 500), 81) - .5) * zona * self.cabeza).astype(np.float32)
        nor = normales((fino * 2.2 + grueso * .9 * max(0, q.get("relieve", 1.0) - .8)) * q.get("relieve", 1.0) + borroso(self.poros, 1) * .30 * q.get("poros", 1.0) + self.alto, 1.0)
        self.fino = fino
        if nm is not None:                                           # el de los paquetes, sumado
            nor = nor * 2 - 1
            nor[..., :2] += (nm * 2 - 1)[..., :2] * .45
            nor = nor / np.linalg.norm(nor, axis=-1, keepdims=True) * .5 + .5
        fuera = ~self.borde | (z < CORTE - .03)                      # nada del cuerpo: liso
        nor[fuera] = (.5, .5, 1)
        return srgb(rellenar(self.color, ~fuera)), nor

    def rugosidad(self):
        """Después de piel(): (N, N, 3), con la rugosidad en el verde. La frente, la nariz y los labios brillan; los poros, las arrugas y el pelo pintado, no."""
        x, y, z = (self.m0[..., k].astype(float) for k in range(3))
        grasa = np.exp(-(x / .024) ** 2) * (y < -.09) + .5 * np.exp(-(((np.abs(x) - .045) / .016) ** 2 + ((z - 1.522) / .012) ** 2)) * (y < -.07)
        r = .66 - .13 * grasa * self.q.get("grasa", 1.0) - .10 * suave(.2, .8, self.labios) + .25 * self.tapado + np.clip(-self.fino * 1.2, -.05, .14) + borroso(self.poros, 1) * .22
        r = r * (1 - self.pelito) + .78 * self.pelito
        r = np.where(self.borde, np.clip(r, .28, .92), .6)
        return np.stack([np.ones_like(r), r, np.zeros_like(r)], -1)

    def _pintar(self, donde, cuanto, color):
        """donde: una máscara; cuanto y color, uno por punto de ella."""
        k = np.clip(cuanto, 0, 1)[:, None]
        self.color[donde] = self.color[donde] * (1 - k) + np.asarray(color) * k

    def _calva(self):
        """Las pieles de los paquetes traen el pelo rapado, oscuro y rojizo, pintado en el cuero cabelludo. Se cambia por piel, en toda la cabeza neutra (no
        según dónde le nazca el pelo a esta persona, que si no a un calvo le queda la mancha)."""
        d = self.cabeza & (self.orejas < .5)
        p = self.m0[d].astype(float)
        x, y, z = p.T
        k = suave(-.013, .004, pelo.borde_pelo(p) + (nubes(x * 90, z * 90 + y * 70, 33, 2) - .5) * .010) * suave(1.462, 1.480, z)
        luz = .5 * nubes(x * 38 + 3, y * 38 + z * 31, 34, 3) + .5 * nubes(x * 260, y * 260 + z * 190, 35, 2) - .5
        frente = (np.abs(x) < .045) & (y < -.10) & (z > 1.585) & (z < 1.602)          # del tono de su propia frente, no del de la mejilla
        piel = np.median(self.color[d][frente], 0) * (.97 + .22 * luz[:, None]) * (1 + np.array((.05, -.02, -.03)) * (nubes(x * 30 + 9, y * 30 - z * 24, 36, 2) - .5)[:, None] * 2)
        self._pintar(d, k, piel)

    def _edad(self):
        """curtido: sol y viento en la frente, la nariz, los pómulos y las orejas, y manchado. ojeras. manchas: las de la edad."""
        q, d = self.q, self.cabeza
        p = self.m0[d].astype(float)
        x, y, z = p.T
        ax, ng = np.abs(x), self.mn0[d].astype(float)
        k = q.get("curtido", 0)
        if k:
            sol = np.clip(.35 + .65 * ng[:, 2] + .45 * np.exp(-(((ax - .043) / .020) ** 2 + ((z - 1.522) / .014) ** 2)) + .5 * np.exp(-((ax / .013) ** 2 + ((z - 1.518) / .020) ** 2)), 0, 1.2) * suave(1.43, 1.47, z)
            sol = sol * (.70 + .60 * nubes(x * 130, z * 130 + y * 110, 91, 3))
            self.color[d] *= 1 - (k * sol)[:, None] * np.array((.17, .33, .40))
        k = q.get("ojeras", 0)
        if k:
            r = np.exp(-(((ax - .029) / .013) ** 2 + ((z - 1.5315 - .10 * np.abs(ax - .031)) / .0050) ** 2)) + .6 * np.exp(-(((ax - .0185) / .005) ** 2 + ((z - 1.545) / .009) ** 2))
            self.color[d] *= 1 - (np.clip(r, 0, 1) * (y < -.08) * k)[:, None] * np.array((.24, .34, .28))
        k = q.get("manchas", 0)
        if k:
            m = suave(.70, .80, nubes(x * 105 + y * 40, z * 105 + y * 75, 95, 3)) + .7 * suave(.74, .84, nubes(x * 230 + y * 90, z * 230 - y * 60, 96, 2))
            m = m * np.clip(.35 + ng[:, 2] + .5 * suave(.03, .06, ax), 0, 1)
            self.color[d] *= 1 - (np.clip(m, 0, 1) * k)[:, None] * np.array((.26, .38, .44))

    def _rincones(self):
        """Adonde no llega la luz: entre los labios, en los agujeros de la nariz, contra los ojos. Sin esto, la boca cerrada brilla por dentro."""
        paso = 4
        m, n, z0 = self.mp[::paso, ::paso], self.mn[::paso, ::paso], self.m0[::paso, ::paso]
        d = self.borde[::paso, ::paso] & (z0[..., 1] < -.085) & (z0[..., 2] > 1.45) & (z0[..., 2] < 1.565) & (np.abs(z0[..., 0]) < .06)
        piel = BVHTree.FromPolygons([Vector(map(float, p)) for p in self.p], [f for f in self.caras if self.p0[list(f), 2].min() > 1.42])
        az = np.random.default_rng(3)
        rayos = az.normal(0, 1, (18, 3))
        rayos /= np.linalg.norm(rayos, axis=1, keepdims=True)
        t = np.zeros(d.shape)
        for y, x in np.argwhere(d):
            p, k = m[y, x], n[y, x] / max(np.linalg.norm(n[y, x]), 1e-6)
            o, c = Vector(map(float, p + k * .0004)), 0
            for r in rayos:
                r = r + k * 1.02
                if piel.ray_cast(o, Vector(map(float, r)), .022)[0] is not None:
                    c += 1
            t[y, x] = c / len(rayos)
        t = borroso(t, 1)
        self.tapado = suave(.34, .95, t.repeat(paso, 0).repeat(paso, 1) if paso == 1 else borroso(t.repeat(paso, 0).repeat(paso, 1), 2)).astype(np.float32)
        self.color *= 1 - self.tapado[..., None] * np.array((.62, .74, .76), np.float32)

    def _colores(self):
        """Rubor (nariz, mejillas, orejas), pecas y labios."""
        q, d = self.q, self.cabeza
        x, y, z = (self.m0[d][:, k] for k in range(3))
        ax = np.abs(x)
        k = q.get("rubor", 0)
        if k:
            r = np.exp(-(((ax - .042) / .016) ** 2 + ((z - 1.515) / .013) ** 2)) * (y < -.08) + np.exp(-((ax / .012) ** 2 + ((z - 1.512) / .012) ** 2)) * (y < -.14) + .7 * self.orejas[d]
            self.color[d] *= 1 - np.clip(r, 0, 1)[:, None] * k * np.array((-.10, .30, .34))
        k = q.get("pecas", 0)
        if k:
            m = suave(.76, .88, nubes(x * 420 + y * 97, z * 420 + y * 160, 21, 2)) * np.exp(-(((ax - .025) / .035) ** 2 + ((z - 1.525) / .022) ** 2)) * (y < -.08)
            self._pintar(d, m * k, hexa(q["tez"]) * (.42, .30, .24))
        k = q.get("labios")
        if k:                                                        # (por cuánto se multiplica cada color)
            self.color[d] *= 1 + suave(.1, .8, self.labios[d])[:, None] * (np.asarray(k) - 1)

    def _parpados(self):
        """La línea de las pestañas; delineado (0 a 1): kohl, con la cola hacia la sien."""
        q, d = self.q, self.cabeza & (np.abs(self.m0[..., 0]) < .075) & (self.m0[..., 1] < -.08) & (np.abs(self.m0[..., 2] - 1.545) < .02)
        p, p0 = self.mp[d], self.m0[d]
        k, kohl = q.get("pestanas", .55), q.get("delineado", 0)
        c = np.zeros(len(p))
        for centro, r in self.largo_ojo:
            dist = np.linalg.norm(p - centro, axis=1) - r
            c = np.maximum(c, (1 - suave(.0005, .0019, dist)) * k * np.where(p[:, 2] > centro[2], 1, .55))
            if kohl:
                c = np.maximum(c, (1 - suave(.0014, .0030, dist)) * kohl)
        if kohl:
            ax = np.abs(p0[:, 0])
            cola = np.interp(ax, (.0440, .0445, .049, .056, .058), (0, .0010, .0014, .0007, 0))
            c = np.maximum(c, (1 - suave(.6, 1.2, np.abs(p0[:, 2] - 1.5440 - (ax - .049) * .10) / np.maximum(cola, 1e-5))) * (cola > 0) * kohl)
        self._pintar(d, c, (.012, .010, .009))

    def _trazos(self, p, polo=(0, -.17, 1.560), semilla=6):
        """Hebras finas, de 0 a 1, que corren en abanico desde un punto de la cabeza neutra (de la cara para atrás, o del remolino para abajo)."""
        c = np.array((0, -.050, 1.575))
        e = np.asarray(polo, float) - c
        e /= np.linalg.norm(e)
        a = np.cross(e, (1., 0, 0))
        a /= np.linalg.norm(a)
        b = np.cross(e, a)
        v = p - c
        largo = np.arccos(np.clip(v @ e / np.linalg.norm(v, axis=1), -1, 1)) * .09
        gira = np.arctan2(v @ a, v @ b) * .070 + .0015 * np.sin(largo * 260)
        return .5 * ruido(gira / .0010, largo / .016, semilla) + .5 * ruido(gira / .0006 + 5, largo / .010, semilla + 1)

    def _corto(self):
        """Lo que va pintado en el cuero cabelludo. corto = dict(tipo=, fuerza=, celda=, alto=):
        "peinado"   lo que va debajo de un peinado: el nacimiento, ralo y desparejo, que se cierra hacia adentro hebra por hebra
        "tazon"     lo mismo por arriba del corte normando, y por abajo la nuca rapada
        "rapado"    la sombra del pelo al ras
        "sakayaki"  la coronilla afeitada japonesa, y peinado en los costados
        "motas"     pelo muy rizado, al ras. "rizos": caracoles más abiertos"""
        q = self.q
        import peinados
        k = q.get("corto")
        if not k:
            return
        tipo = k["tipo"]
        d = self.cabeza & (self.m0[..., 2] > 1.455) & (self.orejas < .5)
        p, n = self.m0[d].astype(float), self.mn0[d].astype(float)
        x, y, z = p.T
        # el nacimiento: entra y sale a varias escalas, y no es igual de un lado que del otro
        borde = pelo.borde_pelo(p, **q.get("linea", {})) + ((nubes(x * 75 + y * 40, z * 75 - y * 60, 31, 2) - .5) * .010 + (nubes(x * 330 + y * 120, z * 330 - y * 210, 32, 2) - .5) * .008) * k.get("borde", 1.0)
        color = hexa(q.get("pelo_color", "#1a1512"))
        canas = q.get("canas", 0)
        fuerza = 0.0
        a = np.zeros((N, N), np.float32)
        if tipo in ("motas", "rizos"):
            r, ang, cual = _celdas(p, n, k.get("celda", .0075))
            if tipo == "motas":
                h = np.sqrt(np.clip(1 - (r / .62) ** 2, 0, 1)) * (.62 + .38 * np.cos(ang * 1 + r * 11))
            else:
                h = np.sqrt(np.clip(1 - (r / .78) ** 2, 0, 1)) * (.55 + .45 * np.cos(ang + r * 8.5 + cual * 6))
            ralo = suave(-.003, .013, borde)                         # cerca del borde, motas sueltas sobre la piel
            hay = suave(1 - ralo - .16, 1 - ralo + .10, .22 + .78 * np.clip(h * 1.1, 0, 1) * (.6 + .4 * cual)) * np.minimum(1, ralo * 3)
            self._pintar(d, ralo * .55 * (1 - .4 * ralo), self.color[d] * (.55, .52, .52))          # la sombra entre las motas
            hay, fuerza, al_azar = hay * k.get("fuerza", .97), k.get("hondo", 5.0), cual
        else:
            polo = peinados.POLO if tipo == "tazon" else k.get("polo", (0, -.17, 1.560))
            h = self._trazos(p, polo)
            punto = ruido(x * 1100 + y * 500, z * 1100 + y * 800, 8)
            cerrado = suave(-.007, .017, borde)
            rapa = np.zeros(len(p))
            if tipo == "rapado":
                rapa, cerrado = suave(-.010, .030, borde) * k.get("fuerza", .5), 0 * cerrado
            elif tipo == "tazon":
                corte = peinados.corte_tazon(y)
                arriba = suave(-.007, .006, z - corte + (h - .5) * .010)
                rapa = suave(-.003, .010, borde) * (1 - arriba) * k.get("fuerza", .6) * np.interp(corte - z, (0, .05, .09), (1, .72, .45))
                cerrado = cerrado * arriba
            elif tipo == "sakayaki":
                arriba = peinados.en_coronilla(p, .0495, .012)
                rapa = np.where(arriba, suave(-.004, .012, borde) * .30, 0)
                cerrado = np.where(arriba, 0, cerrado)
            # la sombra del pelo al ras: la misma piel, más oscura y más gris, con el punteado
            c = self.color[d].astype(float)
            gris = (c @ np.array([.2126, .7152, .0722]))[:, None]
            tinte = .5 * np.minimum(1, color / max(color.max(), 1e-4)) + .5
            sombra = (c * .55 + gris * .45) * (.50, .52, .56) * tinte * (1 - .55 * canas) + c * .55 * canas
            self._pintar(d, rapa * (.55 + .45 * suave(.35, .7, punto)) * np.where(punto > .62, 1, .75), sombra)
            hay = np.where(cerrado > .985, 1, suave(1 - cerrado - .30, 1 - cerrado + .22, .10 + .80 * h)) * np.minimum(1, cerrado * 2.5) * k.get("fuerza_pelo", .97)
            self._pintar(d, cerrado * .75 * (1 - hay), c * (.62, .60, .60))
            fuerza, al_azar = 1.1, nubes(x * 700, z * 700 + y * 900, 12, 2)
            h = .06 + .26 * canas + .5 * min(.4, color.max()) + .30 * h                                        # más oscuro que los mechones: está debajo, y la piel devuelve más luz que el pelo
            a[d] = rapa * punto * .10
        gris = np.clip(canas * .92 + (al_azar - .5) * .5 * (canas > 0), 0, 1)
        col = (color * (1 - gris[:, None]) + hexa("#7d7870") * gris[:, None]) * (.30 + 1.15 * h[:, None])
        self._pintar(d, hay, col)
        a[d] += h * hay * fuerza
        self.alto += a
        self.pelito[d] = np.maximum(self.pelito[d], hay)

    def _cejas(self):
        """cejas_forma = dict(alto=, grosor=, arco=, interno=, cola=, desigual=, fuerza=, color=, juntas=, ralas=): pintadas pelo por pelo.
        interno y cola: metros que sube la punta de adentro y baja la de afuera (interno en positivo da un gesto tranquilo o apenado; en negativo, severo).
        desigual: cuántos metros más arriba va la izquierda."""
        q = self.q
        k = q.get("cejas_forma", {})
        d = self.cabeza & (self.m0[..., 1] < -.088) & (np.abs(self.m0[..., 0]) < .068) & (self.m0[..., 2] > 1.546) & (self.m0[..., 2] < 1.604)
        x, y, z = self.m0[d].astype(float).T
        ax = np.abs(x)
        a, g = k.get("arco", 1.0), k.get("grosor", 1.0)
        # dónde empieza, dónde hace el pico y dónde termina: cada uno las suyas
        azar = np.random.default_rng(zlib.crc32(("cejas " + q["nombre"]).encode()))
        nace, pico, fin = .0085 + azar.uniform(-.0015, .0040), .036 + azar.uniform(-.008, .006), .059 + azar.uniform(-.008, .002)
        centro = np.interp(ax, (nace, (nace + pico) / 2, pico, (pico + fin) / 2, fin), (1.5668, 1.5668 + .0030 * a, 1.5668 + .0056 * a, 1.5668 + .0030 * a, 1.5630)) + k.get("alto", 0) + azar.uniform(-.0010, .0014)
        centro = centro + k.get("interno", .0008) * np.interp(ax, (.008, .030), (1, 0)) - k.get("cola", 0) * np.interp(ax, (.036, .058), (0, 1)) + k.get("desigual", 0) * np.sign(x) * .5
        centro = centro + (ruido(x * 160, 0 * x, 43) - .5) * .0016
        medio = np.interp(ax, (nace - .003, nace + .002, nace + .011, pico + .001, (pico + fin) / 2 + .002, fin + .001), (.0002 + .0024 * k.get("juntas", 0), .0034, .0044 + azar.uniform(-.0008, .0006), .0037 + azar.uniform(-.0005, .0007), .0024, .0007)) * g
        ang = np.radians(np.interp(ax, (.008, .018, .035, .058), (78, 40, 12, -16)))
        t = z - centro
        a_lo, de_traves = ax * np.cos(ang) + t * np.sin(ang), -ax * np.sin(ang) + t * np.cos(ang)
        pelos = .6 * ruido(de_traves * 2100, a_lo * 190, 41) + .4 * ruido(de_traves * 3600 + 7, a_lo * 260, 42)
        # tupida en el medio, y rala hacia los bordes y en la punta de adentro
        dens = .88 * np.clip((1.10 - (np.abs(t) / np.maximum(medio, 1e-5)) ** 1.6) * np.interp(ax, (.008, .019, .042, .058), (.55, 1, .95, .45)), 0, 1) * (1 - .45 * k.get("ralas", 0))
        c = suave(1 - dens - .20, 1 - dens + .22, .04 + .90 * pelos) * suave(fin + .001, fin - .010, ax) * suave(.0002, .0010, medio) * np.minimum(1, dens * 3)
        canas = min(1, q.get("canas", 0) * k.get("canas", .7))
        gris = np.clip(canas + (pelos - .5) * .8 * (canas > 0), 0, 1)[:, None]
        col = hexa(k.get("color", q.get("pelo_color", "#1a1512"))) * (1 - gris) + hexa("#7d7870") * gris
        self._pintar(d, dens * .30 * k.get("fuerza", .9), self.color[d] * (.60, .55, .52))
        self._pintar(d, c * k.get("fuerza", .9), col * (.28 + .50 * pelos)[:, None])
        b = np.zeros((N, N), np.float32)
        b[d] = c * pelos * .8
        self.alto += b
        self.pelito[d] = np.maximum(self.pelito[d], c * .8)

    def _sombra_barba(self):
        """sombra_barba = {"completa": .4, "bigote": .8, "perilla": .5}: cuánta barba se ve pintada en cada zona. Hasta 0,45, la afeitada de ayer: sombra y
        puntitos; más, pelos cada vez más juntos. Va también debajo de la barba de verdad: es de donde nace, y por eso empieza rala, bien afuera."""
        q = self.q
        s = q.get("sombra_barba")
        if not s:
            return
        d = self.cabeza & (self.m0[..., 2] < 1.56) & (self.m0[..., 2] > 1.42) & (self.m0[..., 1] < -.05) & (self.orejas < .5) & (self.mn0[..., 1] < .55)
        p = self.m0[d].astype(float)
        x, y, z = p.T
        lab = suave(.45, .10, self.labios[d])
        difuso = (nubes(x * 70 + y * 50, z * 70 - y * 40, 50, 2) - .5) * .012 + (nubes(x * 260 + y * 90, z * 260 - y * 140, 51, 2) - .5) * .008
        c = 0
        for zona, k in s.items():
            c = np.maximum(c, suave(-.005, .012 if zona != "bigote" else .004, zona_barba(p, zona) + difuso) * k)
        c = c * lab
        ang = np.arctan2(x, -y - .03) * .085
        cae = z + .25 * ang * np.sign(x)                                     # bajan, y apenas hacia adelante
        h = .5 * ruido(ang / .00055 + 40, cae / .0070, 52) + .5 * ruido(ang / .00036 + 80, cae / .0045, 53)
        punto = ruido(x * 1200 + y * 500, z * 1200 + y * 700, 55)
        canas = q.get("canas_barba", q.get("canas", 0))
        gris = np.clip(canas * .8 + (h - .5) * .9 * (canas > 0), 0, 1)
        color = hexa(q.get("barba_color", q.get("pelo_color", "#1a1512")))
        col = color * (1 - gris[:, None]) + hexa("#7d7870") * gris[:, None]
        # la sombra: la piel, más gris y más oscura
        piel = self.color[d].astype(float)
        luz = (piel @ np.array([.2126, .7152, .0722]))[:, None]
        tinte = .5 * np.minimum(1, color / max(color.max(), 1e-4)) + .5
        self._pintar(d, np.clip(c * 1.3, 0, .80) * (.6 + .4 * suave(.4, .7, punto)) * (1 - .6 * canas), (piel * .5 + luz * .5) * (.58, .60, .64) * tinte)
        hay = suave(1 - c - .34, 1 - c + .30, .06 + .84 * h) * np.clip(c * 2.2 - .35, 0, 1)
        self._pintar(d, hay * .92, col * (.70 + .5 * h)[:, None])
        a = np.zeros((N, N), np.float32)
        a[d] = hay * h * 1.1 + c * punto * .10
        self.alto += a
        self.pelito[d] = np.maximum(self.pelito[d], np.maximum(hay, c * .4))

    def proyectar(self, o, donde, lejos=.012):
        """Lo que dice una lámina de los paquetes (cejas, barba corta) sobre cada punto de la piel: (color lineal, alfa)."""
        m = o.data
        uv = m.uv_layers[0].data
        im = next(n.image for n in o.active_material.node_tree.nodes if n.type == "TEX_IMAGE" and n.image)
        w, h = im.size
        a = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(a)
        a = a.reshape(h, w, 4)
        verts = [o.matrix_world @ v.co for v in m.vertices]
        tris, tuv = [], []
        for f in m.polygons:
            l = list(f.loop_indices)
            for k in range(1, len(l) - 1):
                t = (l[0], l[k], l[k + 1])
                tris.append([m.loops[i].vertex_index for i in t])
                tuv.append([tuple(uv[i].uv) for i in t])
        arbol = BVHTree.FromPolygons(verts, tris)
        from mathutils.geometry import barycentric_transform
        ps = self.mp[donde]
        sal = np.zeros((len(ps), 4))
        for i, p in enumerate(ps):
            lugar, _, k, d = arbol.find_nearest(Vector(map(float, p)), lejos)
            if lugar is None:
                continue
            A, B, C = (verts[j] for j in tris[k])
            u = barycentric_transform(lugar, A, B, C, *(Vector((x[0], x[1], 0)) for x in tuv[k]))
            sal[i] = a[int(u.y % 1 * h) % h, int(u.x % 1 * w) % w]
        return lineal(sal[:, :3]), sal[:, 3]

    # ---------- ojos y pelo ----------
    def ojos(self):
        """ojos: el nombre del dibujo de los paquetes, que da las fibras; iris: su color de verdad (los de los paquetes son muy vivos). mirada = (a su izquierda,
        abajo), en grados: hacia dónde mira. ojo_blanco: el color de lo blanco. La sombra del párpado va pintada: sin ella, el ojo parece de vidrio."""
        q = self.q
        o = base.HumanService.add_mhclo_asset(base.uno("eyes/low-poly/*.mhclo"), self.b, asset_type="Eyes", subdiv_levels=0)
        m = o.data
        v = np.empty(len(m.vertices) * 3)
        m.vertices.foreach_get("co", v)
        v = v.reshape(-1, 3)
        izq, aba = np.radians(q.get("mirada", (0, 0)))
        lados = v[:, 0] > 0
        for g in (lados, ~lados):
            c = (v[g].min(0) + v[g].max(0)) / 2
            e = v[g] - c
            e = np.stack([e[:, 0] * math.cos(izq) - e[:, 1] * math.sin(izq), e[:, 0] * math.sin(izq) + e[:, 1] * math.cos(izq), e[:, 2]], 1)
            v[g] = c + np.stack([e[:, 0], e[:, 1] * math.cos(aba) - e[:, 2] * math.sin(aba), e[:, 1] * math.sin(aba) + e[:, 2] * math.cos(aba)], 1)
        m.vertices.foreach_set("co", v.ravel())
        m.update()
        a = lineal(abrir(base.uno(f"eyes/materials/{q.get('ojos', 'brown')}_eye.png"))[..., :3])
        luz = a @ np.array([.2126, .7152, .0722])
        color = (a.max(-1) - a.min(-1)) / np.maximum(a.max(-1), 1e-4)
        iris = hexa(q.get("iris", "#3a2416"))
        k = suave(.38, .55, color)[..., None]
        medio = np.average(luz, weights=k[..., 0] + 1e-9)
        gris = a.mean(-1, keepdims=True)                                 # las venitas, a medias
        a = (a * .5 + gris * .5) * (1 - k) * lineal(np.array(q.get("ojo_blanco", (.86, .82, .78)))) + k * iris * (.40 + .60 * np.clip(luz / medio, 0, 1.4))[..., None]
        # la sombra: cuanto más cerca del párpado, más oscuro; el de arriba, el doble
        n, paso = a.shape[0], 8
        chica = np.ones((n // paso, n // paso))
        uv = np.empty(len(m.loops) * 2)
        m.uv_layers[0].data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 2) * (n // paso)
        pos = np.full((n // paso, n // paso, 3), np.nan)
        for f in m.polygons:
            l = list(f.loop_indices)
            for t in range(1, len(l) - 1):
                i = (l[0], l[t], l[t + 1])
                A, B, C = uv[list(i)] - .5
                det = (B[0] - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (B[1] - A[1])
                if abs(det) < 1e-9:
                    continue
                lo, hi = np.floor(np.min((A, B, C), 0)).astype(int).clip(0), np.ceil(np.max((A, B, C), 0)).astype(int).clip(0, n // paso - 1)
                Y, X = np.mgrid[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]
                w1 = ((X - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (Y - A[1])) / det
                w2 = ((B[0] - A[0]) * (Y - A[1]) - (X - A[0]) * (B[1] - A[1])) / det
                ok = (w1 > -.05) & (w2 > -.05) & (w1 + w2 < 1.05)
                w = np.stack([1 - w1[ok] - w2[ok], w1[ok], w2[ok]], 1)
                pos[Y[ok], X[ok]] = w @ v[[m.loops[j].vertex_index for j in i]]
        piel = BVHTree.FromPolygons([Vector(map(float, p)) for p in self.p], [f for f in self.caras if abs(self.p0[f[0], 2] - 1.545) < .035 and self.p0[f[0], 1] < -.06])
        for y, x in np.argwhere(~np.isnan(pos[..., 0])):
            lugar, _, _, dist = piel.find_nearest(Vector(map(float, pos[y, x])), .02)
            if lugar is not None:
                arriba = suave(-.0015, .0025, lugar[2] - pos[y, x][2])
                chica[y, x] = (.30 + .70 * suave(.0, .0034, dist)) * (1 - arriba) + (.38 + .62 * suave(.0002, .0042, dist)) * arriba
        chica = borroso(chica, 1)
        i = (np.arange(n) + .5) / paso - .5
        i0 = np.floor(i).astype(int).clip(0, n // paso - 2)
        t = (i - i0).clip(0, 1)
        fila = chica[i0] * (1 - t)[:, None] + chica[i0 + 1] * t[:, None]
        a = a * (fila[:, i0] * (1 - t) + fila[:, i0 + 1] * t)[..., None]
        m.materials.clear()
        m.materials.append(material("ojo", imagen("ojo", srgb(a[::2, ::2])), aspero=.16))
        o.name = "ojos"
        return o

    def de_paquete(self, donde, nombre, color=None, alfa=True):
        """Un pelo o una barba de los paquetes, teñido: su dibujo da la luz y la sombra, y la ficha el color."""
        clase = "Hair" if donde == "hair" else "Clothes"
        o = base.HumanService.add_mhclo_asset(base.uno(f"{donde}/{nombre}/*.mhclo"), self.b, asset_type=clase, subdiv_levels=0)
        im = next(n.image for n in o.active_material.node_tree.nodes if n.type == "TEX_IMAGE" and n.image)
        w, h = im.size
        a = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(a)
        a = a.reshape(h, w, 4).copy()
        if color:
            luz = lineal(a[..., :3]) @ [.2126, .7152, .0722]
            medio = np.average(luz, weights=a[..., 3] + 1e-6)
            a[..., :3] = srgb(hexa(color) * np.clip(luz / max(medio, 1e-5), .15, 3.5)[..., None])
        o.data.materials.clear()
        o.data.materials.append(material("pelo_" + nombre, imagen("pelo_" + nombre, a), aspero=.5, alfa=alfa))
        o.name = "pelo_" + nombre
        return o


    def pelo(self, nivel="cerca"):
        """El peinado, la barba, el bigote y los adornos de la cabeza de la ficha. Devuelve los objetos. nivel: "cerca", hasta unos 1.500 triángulos de pelo y
        barba; "juego", unos 300, con menos mechones y más anchos."""
        import peinados
        self.pe = pelo.Peinador(self, nivel)
        clases = {k: [dict(x) for x in self._lista(k)] for k in ("peinado", "barba_forma", "bigote", "adornos")}
        cintas = [x for x in clases["adornos"] if x["estilo"] == "vincha"]
        if cintas:                                                   # la vincha aplasta el pelo por donde pasa
            hs = [(peinados.altura_vincha(x.get("z", 1.6), x.get("baja", 0)), x.get("alto", .006)) for x in cintas]
            self.pe.aprieta = lambda p0: min(1 - .80 * math.exp(-(max(0, abs(p0[2] - h(p0[1])) - a * .8) / .010) ** 2) for h, a in hs)
        r = []
        for clase in ("peinado", "barba_forma", "bigote", "adornos"):
            if clase == "barba_forma":                               # lo de la cabeza, aparte de la barba: la vincha se apoya sólo en eso
                r += self.pe.tender()
                cabeza = list(r)
            for uno in clases[clase]:
                f = getattr(peinados, uno.pop("estilo"))
                r += f(self, abajo=cabeza, **uno) if f is peinados.vincha else f(self, **uno)
        return r + self.pe.tender()

    def liso(self, nombre, color, aspero=.6, metal=0.0):
        """El material de un adorno: un solo color, y uno solo por nombre y color."""
        k = f"{nombre}_{color[1:]}"
        if k not in bpy.data.materials:
            material(k, hexa(color), aspero=aspero).node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = metal
        return bpy.data.materials[k]

    def mat_pelo(self, tipo="liso", color=None, canas=None, aspero=.60):
        """El material de las hebras con el color de la ficha."""
        q = self.q
        color = color or q.get("pelo_color", "#1a1512")
        canas = q.get("canas", 0) if canas is None else canas
        nombre = f"pelo_{tipo}_{color[1:]}_{int(canas * 100)}"
        if nombre in bpy.data.materials:
            return bpy.data.materials[nombre]
        h, alfa, mecha = pelo.hebras(tipo)
        gris = np.clip(canas * .85 + (mecha - .5) * 1.1 * (canas > 0), 0, 1)[..., None]
        c = (hexa(color) * (1 - gris) + hexa("#7f7a72") * gris) * ((.42 + .92 * h) if tipo != "rizo" else (.18 + 1.05 * h))[..., None] * (.84 + .32 * mecha[..., None])
        c = np.where(alfa[..., None] > .02, c, hexa(color) * .6 * (1 - canas * .7) + hexa("#7f7a72") * canas * .4)
        return material(nombre, imagen(nombre, np.concatenate([srgb(c), alfa[..., None]], -1)), imagen(nombre + "_n", normales(borroso(h, 1) * 2.4, 1.0), False), aspero, True)


def _celdas(p, n, lado):
    """La celda más cercana de un panal al azar en 3D: (distancia al centro en celdas, ángulo alrededor de él sobre la piel, azar de la celda)."""
    g = np.floor(p / lado)
    mejor, dif, cual = np.full(len(p), 9e9), np.zeros_like(p), np.zeros(len(p))
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for k in (-1, 0, 1):
                c = g + (i, j, k)
                a, b = c[:, 0] * 131 + c[:, 2], c[:, 1] * 177 + c[:, 2] * 7
                e = p - (c + .15 + .7 * np.stack([_dado(a, b, s) for s in (71, 72, 73)], 1)) * lado
                r = (e ** 2).sum(1)
                m = r < mejor
                mejor[m], dif[m], cual[m] = r[m], e[m], _dado(a, b, 74)[m]
    e1 = np.cross(n, (.3, .1, 1.))
    e1 /= np.maximum(np.linalg.norm(e1, axis=1, keepdims=True), 1e-9)
    e2 = np.cross(n, e1)
    return np.sqrt(mejor) / lado, np.arctan2((dif * e1).sum(1), (dif * e2).sum(1)), cual


def zona_barba(p, zona="completa"):
    """Metros hacia adentro de la zona (negativo: afuera), sobre la cabeza neutra."""
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
    if zona == "bigote":
        abajo = np.interp(x, (0, .022, .030, .034), (1.4895, 1.4850, 1.4785, 1.4770))
        arriba = np.interp(x, (0, .012, .026, .034), (1.5015, 1.5015, 1.4925, 1.4855))
        return np.minimum(np.minimum(arriba - z, z - abajo), np.minimum(.034 - x, -.118 - y))
    b = pelo.BORDE
    arriba = np.interp(y, [k[1] for k in b][::-1], [k[2] for k in b][::-1])
    abajo = np.interp(y, (-.15, -.10, -.080, -.066, -.060), (1.432, 1.432, 1.448, 1.480, 1.52))
    d = np.minimum(arriba - z, z - abajo)
    if zona == "perilla":
        d = np.minimum(d, np.interp(z, (1.43, 1.466, 1.474), (.030, .021, .010)) - x)
    if zona == "patilla":
        d = np.minimum(d, z - 1.490)
    return d
