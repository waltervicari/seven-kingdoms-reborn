"""Qué queda en el aire al final de cada derrumbe ya hecho, y cómo se corrige, con los archivos que carga el juego: sin volver a construir ni a simular nada.
    arte/armado/apoyos.sh [--corregir] CARPETA/NOMBRE...      el .glb y sus _piezas*, sin extensión
Sin apoyo es lo que no descansa en nada que llegue al piso (derrumbe.Ruina.sueltos); cuenta lo que quedó a más de ALTO casilleros.
corregir() lo hace seguir cayendo hasta que toca algo, y lo acuesta. Cambia sólo el camino de esos cuerpos: el de los demás queda como estaba, número por número. Es el
último paso de Obras.guardar, así que un edificio rehecho sale con esto. Un puerto se hunde: ahí sólo cuenta lo que al final asoma del agua, y no se corrige.
GPL-3.0-or-later. Parte de 7k-moderno."""
import contextlib
import io
import json
import math
import pathlib
import struct
import sys
import zlib

import bpy
import numpy as np
from mathutils import Quaternion

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
from armado import derrumbe  # noqa: E402
from armado.guardar import guardar_png  # noqa: E402

ALTO = .2


def mallas(ruta):
    """{nodo: (puntos en ejes de Blender, triángulos, fila, cuerpo)} de lo que lleva número de pieza."""
    b = ruta.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    j, bin_ = json.loads(b[20:20 + n]), b[28 + n:]

    def lee(k):
        a = j["accessors"][k]
        v = j["bufferViews"][a["bufferView"]]
        tipo = {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}[a["componentType"]]
        ancho = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        assert "byteStride" not in v or v["byteStride"] == ancho * np.dtype(tipo).itemsize
        return np.frombuffer(bin_, tipo, a["count"] * ancho, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, ancho)
    r = {}
    for q in j["nodes"]:
        if "mesh" not in q:
            continue
        P, T, F, C, va = [], [], [], [], 0
        for p in j["meshes"][q["mesh"]]["primitives"]:
            if "TEXCOORD_2" not in p["attributes"]:
                continue
            x, u = lee(p["attributes"]["POSITION"]), lee(p["attributes"]["TEXCOORD_2"])
            P.append(np.stack([x[:, 0], -x[:, 2], x[:, 1]], 1).astype(float))
            T.append(lee(p["indices"]).reshape(-1, 3).astype(int) + va)
            F.append(u[:, 0])
            C.append(np.round(u[:, 1]).astype(int))
            va += len(x)
        if P:
            r[q["name"]] = np.concatenate(P), np.concatenate(T), np.concatenate(F), np.concatenate(C)
    return r


def exr(ruta):
    """Lo que escribe guardar_exr: medio punto flotante, cuatro canales, por líneas."""
    b = ruta.read_bytes()
    i = b.index(b"dataWindow\0box2i\0") + 17 + 4
    x0, y0, x1, y1 = struct.unpack("<iiii", b[i:i + 16])
    w, h = x1 - x0 + 1, y1 - y0 + 1
    i = b.index(b"screenWindowWidth\0float\0") + 24 + 4 + 4 + 1 + 8 * h
    R = np.zeros((h, w, 4))
    for _ in range(h):
        y, n = struct.unpack("<iI", b[i:i + 8])
        z = b[i + 8:i + 8 + n]
        i += 8 + n
        if n < w * 8:
            d = np.frombuffer(zlib.decompress(z), np.uint8).astype(np.int64)
            d = ((np.cumsum(d) - 128 * np.arange(len(d))) & 255).astype(np.uint8)
            c = np.empty_like(d)
            m = (len(d) + 1) // 2
            c[0::2], c[1::2] = d[:m], d[m:]
            z = c.tobytes()
        R[y, :, ::-1] = np.frombuffer(z, "<f2").reshape(4, w).T
    return R


class Caidas:
    """Lo guardado de un edificio: la forma de cada cuerpo y su camino en cada derrumbe."""

    def __init__(s, ruta):
        s.ruta = pathlib.Path(ruta)
        s.j = json.loads(s.al_lado("_piezas.json").read_text())
        turno = exr(s.al_lado("_piezas.exr"))[0, :, 3]
        im = bpy.data.images.load(str(s.al_lado("_piezas_derrumbe.png").resolve()))
        im.colorspace_settings.name, im.alpha_mode = "Non-Color", "CHANNEL_PACKED"
        w, h = im.size
        T = np.round(np.array(im.pixels[:]).reshape(h, w, 4)[::-1] * 255).astype(np.uint8).tobytes()
        bpy.data.images.remove(im)
        s.T = np.frombuffer(T, "<u2").reshape(-1, 4).astype(np.int64)
        todas = {**{n: m for n, m in mallas(s.al_lado(".glb")).items() if n in s.j["mallas"]}, **{n: m for n, m in mallas(s.al_lado("_piezas.glb")).items() if n in ("dentro", "partidas")}}
        s.forma, s.turno = {}, {}
        for P, t, F, C in todas.values():
            t = t[(F[t[:, 0]] > -.5) & (C[t[:, 0]] >= 0) & (np.abs(F[t[:, 0]] % 1 - .25) > .1)]
            for k in np.unique(C[t[:, 0]]).tolist():
                q = t[C[t[:, 0]] == k]
                ids, nuevo = np.unique(q, return_inverse=True)
                L = s.forma.setdefault(k, [np.zeros((0, 3)), np.zeros((0, 3), int)])
                L[1] = np.concatenate([L[1], nuevo.reshape(-1, 3) + len(L[0])])
                L[0] = np.concatenate([L[0], P[ids]])
                s.turno[k] = min(s.turno.get(k, 9), float(turno[np.round(F[ids]).astype(int)].min()))
        s.forma = {k: (P, t.tolist()) for k, (P, t) in s.forma.items()}
        s.cuantas = s.j["variantes"] + bool(s.j["baja"])
        s.por = 1 + 3 * s.cuantas
        # cuántos cuerpos: las claves del primero que tiene empiezan justo después de la cabeza
        s.n = max(s.forma) + 1
        primera = [int(q[2]) | int(q[3]) << 16 for q in s.T[2:s.n * s.por:s.por]]
        assert min(q & (1 << 20) - 1 for q in primera) % s.por == 0
        s.n = min(q & (1 << 20) - 1 for q in primera) // s.por
        s.C = s.T[:s.n * s.por].reshape(s.n, s.por, 4).copy()
        s.centro = s.C[:, 0, [0, 2, 1]] / 4096 * [1, -1, 1] - [8, -8, 8]
        s.claves = {}               # (variante, cuerpo): (cuadros con clave, alcance, claves)
        for v in range(s.cuantas):
            for k in range(s.n):
                bits = sum(int(q) << 16 * i for i, q in enumerate((*s.C[k, 1 + 3 * v], *s.C[k, 2 + 3 * v, :2])))
                junto = int(s.C[k, 2 + 3 * v, 2]) | int(s.C[k, 2 + 3 * v, 3]) << 16
                desde, cuadros = junto & (1 << 20) - 1, [i + 1 for i in range(96) if bits >> i & 1]
                s.claves[v, k] = cuadros, junto >> 20, s.T[desde:desde + len(cuadros)]

    def al_lado(s, q):
        return s.ruta.with_name(s.ruta.name + q)

    def baja(s, v):
        return bool(s.j["baja"]) and v == s.cuantas - 1

    def estan(s, v):
        return [k for k in s.forma if not s.baja(v) or s.turno[k] <= s.j["baja"] + 2e-4]

    def camino(s, v, k):
        """(cuadros, 7): corrimiento y cuaternión (w, x, y, z) en ejes de Blender, con la cuenta del sombreador."""
        cuadros, alcance, K = s.claves[v, k]
        M = np.tile([0., 0, 0, 1, 0, 0, 0], (s.j["cuadros"], 1))
        if not cuadros:
            return M
        p, q = derrumbe._desempacar(K, np.full(len(K), alcance))
        t, p, q = np.array([0, *cuadros]), np.concatenate([[[0.] * 3], p]), np.concatenate([[[0., 0, 0, 1]], q])
        f = np.arange(len(M))
        a = np.searchsorted(t, f, side="right") - 1
        b = np.minimum(a + 1, len(t) - 1)
        e = np.where(b > a, (f - t[a]) / np.maximum(t[b] - t[a], 1), 0)[:, None]
        qb = np.where((q[a] * q[b]).sum(1, keepdims=True) < 0, -q[b], q[b])
        g, p = q[a] * (1 - e) + qb * e, p[a] * (1 - e) + p[b] * e
        g /= np.linalg.norm(g, axis=1, keepdims=True)
        return np.stack([p[:, 0], -p[:, 2], p[:, 1], g[:, 3], g[:, 0], -g[:, 2], g[:, 1]], 1)

    def puesto(s, k, lugar):
        P, t = s.forma[k]
        return (P - s.centro[k]) @ np.array(Quaternion(lugar[3:]).to_matrix()).T + s.centro[k] + lugar[:3], t

    def ruina(s, v):
        """Cómo queda, y lo que está clavado al piso."""
        M = {k: s.camino(v, k) for k in s.estan(v)}
        return M, derrumbe.Ruina({k: s.puesto(k, M[k][-1]) for k in M}), {k for k in M if s.centro[k, 2] < .15 and np.abs(M[k][-1, :3]).max() < 1e-6}

    def en_el_aire(s, v):
        M, r, firmes = s.ruina(v)
        if s.j.get("agua") is not None:
            return M, r, {k: float(r.P[k][:, 2].max()) - s.j["agua"] for k in M if r.P[k][:, 2].max() > s.j["agua"] + .01}
        return M, r, {k: z for k, z in r.sueltos(firmes).items() if z > ALTO}

    def cambiar(s, v, k, M, apoyo):
        """Otro camino para ese cuerpo. apoyo = lo que dice Derrumbe.apoyos: (con qué avance tiene en qué apoyarse, cuánto bajarlo si no, cuándo termina)."""
        R = np.linalg.norm(s.forma[k][0] - s.centro[k], axis=1).max()
        with contextlib.redirect_stdout(io.StringIO()):
            hay, alcance, K = derrumbe.comprimir(M[:, None], np.array([R]))
        s.claves[v, k] = (np.nonzero(hay[0])[0] + 1).tolist(), int(alcance[0]), K
        s.C[k, 3 + 3 * v, :3] = np.round(np.clip(apoyo, 0, 7.99) * 8192)
        # lo que va agarrado a ese cuerpo (una bandera, un foco de humo) lleva su camino aparte, en el .json
        for q in [*s.j["prendidos"].values(), *s.j["focos_caen"]]:
            if q.get("caidas") and np.abs(np.array(q["centro"]) * [1, 1, 1] - s.C[k, 0, :3] / 4096 + 8).max() < 4e-4:
                q["caidas"][v] = [[round(float(e), 4) for e in (a[0], a[2], -a[1], a[4], a[6], -a[5], a[3])] for a in M[:len(q["caidas"][v])]]

    def guardar(s):
        C, K, va = s.C, [], s.n * s.por
        for v in range(s.cuantas):
            for k in range(s.n):
                cuadros, alcance, claves = s.claves[v, k]
                bits = sum(1 << f - 1 for f in cuadros)
                junto = va | alcance << 20
                q = [bits >> 16 * i & 65535 for i in range(6)]
                C[k, 1 + 3 * v], C[k, 2 + 3 * v] = q[:4], [*q[4:], junto & 65535, junto >> 16]
                K.append(claves)
                va += len(claves)
        assert va < 2 ** 20
        T = np.concatenate([C.reshape(-1, 4), *K])
        T = np.concatenate([T, np.zeros((-len(T) % derrumbe.ANCHO, 4), np.int64)])
        T = T.reshape(-1, derrumbe.ANCHO, 4).astype("<u2")
        guardar_png(s.al_lado("_piezas_derrumbe.png"), T.view(np.uint8).reshape(len(T), -1, 4) / 255)
        s.j["placa"]["derrumbe"] = T.nbytes
        s.al_lado("_piezas.json").write_text(json.dumps(s.j, separators=(",", ":"), ensure_ascii=False))


def _sostienen(r, k, otros):
    """Cuáles de esos lo tocan de su medio para abajo."""
    lo, hi = r.P[k].min(0) - r.tol, r.P[k].max(0) + r.tol
    for b in otros:
        if b != k and np.all(r.P[b].min(0) < hi) and np.all(r.P[b].max(0) > lo):
            z = r._toca(k, b)
            if z is not None and z < (lo[2] + hi[2]) / 2 + .02:
                yield b


def _donde_cae(c, r, k, M, en):
    """El lugar final: acostado si entra; si no, como está. (lugar, cuánto baja, si pasó entre lo que ya lo atravesaba.)"""
    ultimo, P0 = M[-1], r.P[k]
    tope = float(P0[:, 2].max())
    salidas = []
    for gira in (derrumbe._acostar(P0), Quaternion()):
        a = ultimo.copy()
        a[3:] = gira @ Quaternion(ultimo[3:])
        a[:3] += P0.mean(0) - c.puesto(k, a)[0].mean(0)        # gira sobre su medio
        P, t = c.puesto(k, a)
        if P[:, 2].min() < r.piso:
            a[2] += r.piso - P[:, 2].min()
            P, t = c.puesto(k, a)
        arbol = derrumbe.BVHTree.FromPolygons(P.tolist(), t, all_triangles=True)
        libres = [b for b in en if not r.arbol[b].overlap(arbol)]
        # los que no están de verdad debajo no lo paran: si al llegar sólo toca algo de costado, sigue
        for _ in range(12):
            cae = r.cuanto_baja(P, t, libres)
            b = a.copy()
            b[2] -= cae
            r.poner(k, *c.puesto(k, b))
            if r.P[k][:, 2].min() < r.piso + r.tol or any(True for _ in _sostienen(r, k, libres)):
                break
            toca = [q for q in libres if r._toca(k, q) is not None]
            if not toca:
                break
            libres = [q for q in libres if q not in toca]
        cruza = len(en) - len(libres)
        salidas.append((cruza, len(salidas), b, cae, r.P[k][:, 2].max() <= tope + .05))
    r.poner(k, *c.puesto(k, ultimo))
    return min((q for q in salidas if q[4]), default=salidas[1])[:4]


def _hasta_cuando(c, r, v, k, M, en):
    """Desde qué cuadro puede caer: cuando ya se quedó quieto y se fue lo último que lo tenía."""
    m = M[k]
    lejos = np.linalg.norm(m[:, :3] - m[-1, :3], axis=1) > .02
    quieto = int(np.nonzero(lejos)[0][-1]) + 1 if lejos.any() else 0
    P = r.P[k]
    zona = P.min(0) - 1.0, P.max(0) + 1.0
    f = len(m) - 1
    while f > quieto:
        q = derrumbe.Ruina({k: (P, r.T[k])})
        for b in en:
            c0 = c.centro[b] + M[b][f, :3]
            R = c.radio[b]
            if np.all(c0 + R > P.min(0) - .05) and np.all(c0 - R < P.max(0) + .05):
                q.poner(b, *c.puesto(b, M[b][f]))
        if any(True for _ in _sostienen(q, k, [b for b in q.P if b != k])):
            return min(f + 1, len(m) - 1)
        f -= 2
    return quieto


def corregir(ruta):
    """Baja lo que quedó en el aire. Devuelve cuántos cuerpos movió; con cero, no toca los archivos."""
    c = Caidas(ruta)
    if c.j.get("agua") is not None:
        return 0
    c.radio = {k: float(np.linalg.norm(P - c.centro[k], axis=1).max()) for k, (P, _) in c.forma.items()}
    antes = {q: (list(a), b, np.array(d)) for q, (a, b, d) in c.claves.items()}
    tocados, cruzan, peor = set(), 0, 0.0
    for v in range(c.cuantas):
        M, r, firmes = c.ruina(v)
        sueltos = r.sueltos(firmes)
        malos = {k: z for k, z in sueltos.items() if z > ALTO}
        firme = set(M) - set(sueltos)
        for k in sorted(malos, key=malos.get):
            m = M[k]
            cruza, _, a, cae = _donde_cae(c, r, k, m, firme)
            desde = _hasta_cuando(c, r, v, k, M, firme)
            n, era = len(m), m[-1].copy()
            gira = Quaternion(a[3:]) @ Quaternion(era[3:]).inverted()
            baja = max(0.0, float(r.P[k][:, 2].mean() - c.puesto(k, a)[0][:, 2].mean()))
            tarda = max(math.sqrt(2 * baja / derrumbe.G), .2 + .12 * min(gira.angle, 2 * math.pi - gira.angle)) * derrumbe.CPS
            desde = max(0.0, min(desde, n - 1 - tarda))
            medio = r.P[k].mean(0)
            brazo = medio - c.centro[k] - era[:3]              # del centro del cuerpo a su medio, en la pose de antes
            m = m.copy()
            for f in range(int(desde), n):
                e = min(1.0, max(0.0, (f - desde) / tarda)) ** 2
                g = Quaternion().slerp(gira, e)
                m[f, 3:] = g @ Quaternion(m[f, 3:])
                # el medio va derecho para abajo, y el cuerpo gira alrededor
                va = np.array(g @ derrumbe.V(brazo))
                m[f, :3] += e * (a[:3] + np.array(gira @ derrumbe.V(brazo)) - era[:3] - brazo) + brazo - va
                if f and np.dot(m[f, 3:], m[f - 1, 3:]) < 0:
                    m[f, 3:] *= -1
                z = c.puesto(k, m[f])[0][:, 2].min()
                if e < 1 and z < r.piso:                       # que al girar no meta una punta en la tierra
                    m[f, 2] += r.piso - z
            m[-1, :3] = a[:3]
            M[k] = m
            r.poner(k, *c.puesto(k, m[-1]))
            debajo = [max(c.C[b, 3 + 3 * v, 0] / 8192, c.turno[b]) for b in _sostienen(r, k, firme)]
            z = float(r.P[k][:, 2].min())
            con = 0.0 if z < r.piso + r.tol or not debajo or min(debajo) <= c.turno[k] else min(debajo)
            c.cambiar(v, k, m, np.array([con, max(0.0, z - r.piso - .004), (desde + tarda) / derrumbe.CPS]))
            firme.add(k)
            tocados.add((v, k))
            cruzan += cruza > 0
            peor = max(peor, malos[k])
    if tocados:
        c.guardar()
        d = Caidas(ruta)
        mal = [q for q in antes if q not in tocados and not (antes[q][0] == d.claves[q][0] and antes[q][1] == d.claves[q][1] and np.array_equal(antes[q][2], d.claves[q][2]))]
        assert not mal and d.n == c.n, f"cambió algo más: {mal[:9]}"
        pesa = d.j["placa"]
        print(f"CORREGIDO {c.ruta.name}: {len(tocados)} caídas de cuerpos, de {len(antes)}; el peor estaba a {peor:.2f}; {cruzan} pasan entre algo; en la placa, {sum(pesa.values()) / 2 ** 20:.3f} MB", flush=True)
    return len(tocados)


def mirar(ruta):
    c = Caidas(ruta)
    r = []
    for v in range(c.cuantas):
        M, q, mal = c.en_el_aire(v)
        z = sorted(((a, round(float(np.ptp(q.P[k], axis=0).max()), 2)) for k, a in mal.items()), reverse=True)
        r.append(f"{'media obra' if c.baja(v) else 'derrumbe ' + str(v)}: {len(z)} de {len(M)}" + (" (" + ", ".join(f"a {a:.2f}, de {b}" for a, b in z[:4]) + ")" if z else ""))
    print(f"APOYOS {c.ruta.name}{' (asoman del agua)' if c.j.get('agua') is not None else ''}: " + "; ".join(r), flush=True)


if __name__ == "__main__":
    que = sys.argv[sys.argv.index("--") + 1:]
    for f in que:
        if f != "--corregir":
            if "--corregir" in que:
                corregir(f)
            mirar(f)
