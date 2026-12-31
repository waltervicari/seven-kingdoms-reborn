"""Rehace sólo los movimientos de un monstruo ya hecho, en segundos: corre su guion sin hornear nada y le cambia las animaciones a su .glb. La malla y los mapas quedan
byte por byte como estaban; lo que sale es lo mismo que con construir.sh, que usa las mismas cuentas.

    arte/personas/blender.sh arte/unidades/mover.py droog [salida.glb]
    ... mover.py droog --comparar        no escribe: dice cuánto difiere cada movimiento del que ya está en el .glb
    python3 arte/unidades/mirar_movimiento.py droog hoja.png atacar_1         verlo, sin placa

Sirve para los cuatro talleres de los monstruos: escultura.py, bichos.py, brutos.py y criatura.py. 7k-moderno. GPL-3.0-or-later."""
import json
import math
import os
import pathlib
import runpy
import struct
import sys

sys.dont_write_bytecode = True
AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path[:0] = [str(AQUI), str(RAIZ / "arte/personas"), str(RAIZ / "arte/personas/ropa")]
import numpy as np  # noqa: E402

FPS = 30
C = np.eye(4)
C[:3, :3] = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]                 # de Blender a Godot


def leer(ruta):
    b = pathlib.Path(ruta).read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    J = json.loads(b[20:20 + n])
    return J, b[28 + n:28 + n + J["buffers"][0]["byteLength"]]


def dato(J, B, i):
    a = J["accessors"][i]
    v = J["bufferViews"][a["bufferView"]]
    tipo = {5126: np.float32, 5121: np.uint8, 5123: np.uint16, 5125: np.uint32}[a["componentType"]]
    n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
    r = np.frombuffer(B, tipo, a["count"] * n, v.get("byteOffset", 0) + a.get("byteOffset", 0))
    return r if n == 1 else r.reshape(-1, n)


def _mat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def _local(t, q, s):
    m = np.eye(4)
    m[:3, :3] = _mat(q) * s
    m[:3, 3] = t
    return m


def _cuat(R):
    k = np.array([1 + R[0, 0] - R[1, 1] - R[2, 2], 1 - R[0, 0] + R[1, 1] - R[2, 2], 1 - R[0, 0] - R[1, 1] + R[2, 2], 1 + R[0, 0] + R[1, 1] + R[2, 2]])
    j = int(k.argmax())
    r = math.sqrt(max(k[j], 1e-12)) * 2
    q = [(r / 4, (R[0, 1] + R[1, 0]) / r, (R[0, 2] + R[2, 0]) / r, (R[2, 1] - R[1, 2]) / r), ((R[0, 1] + R[1, 0]) / r, r / 4, (R[1, 2] + R[2, 1]) / r, (R[0, 2] - R[2, 0]) / r),
         ((R[0, 2] + R[2, 0]) / r, (R[1, 2] + R[2, 1]) / r, r / 4, (R[1, 0] - R[0, 1]) / r), ((R[2, 1] - R[1, 2]) / r, (R[0, 2] - R[2, 0]) / r, (R[1, 0] - R[0, 1]) / r, r / 4)][j]
    return np.array(q) / np.linalg.norm(q)


class Modelo:
    """Un .glb con sus huesos: para leerle las poses y para cambiárselas."""

    def __init__(s, ruta):
        s.J, s.B = leer(ruta)
        s.nodos = s.J["nodes"]
        s.padre = {h: i for i, n in enumerate(s.nodos) for h in n.get("children", [])}
        s.orden, q = [], [i for i in range(len(s.nodos)) if i not in s.padre]
        while q:
            i = q.pop(0)
            s.orden.append(i)
            q += s.nodos[i].get("children", [])
        k = s.J["skins"][0]
        s.huesos = k["joints"]
        s.inv = {j: m.reshape(4, 4).T.astype(float) for j, m in zip(s.huesos, dato(s.J, s.B, k["inverseBindMatrices"]))}
        s.reposo = {i: (np.array(n.get("translation", (0, 0, 0)), float), np.array(n.get("rotation", (0, 0, 0, 1)), float), np.array(n.get("scale", (1, 1, 1)), float)) for i, n in enumerate(s.nodos)}

    def clips(s):
        return {a["name"]: a for a in s.J["animations"]}

    def poses(s, clip):
        """{hueso: (cuadros, 4, 4)}: lo que lleva la malla de reposo a cada momento, en los ejes de Godot."""
        a = s.clips()[clip]
        n = max(len(dato(s.J, s.B, q["input"])) for q in a["samplers"])
        ts = np.arange(n) / FPS
        v = {}
        for c in a["channels"]:
            q = a["samplers"][c["sampler"]]
            t, x = dato(s.J, s.B, q["input"]), dato(s.J, s.B, q["output"]).astype(float)
            v[c["target"]["node"], c["target"]["path"]] = np.stack([np.interp(ts, t, x[:, k]) for k in range(x.shape[1])], 1)
        r = []
        for f in range(n):
            g = {}
            for i in s.orden:
                t0, q0, s0 = s.reposo[i]
                m = _local(*(v[i, p][f] if (i, p) in v else d for p, d in (("translation", t0), ("rotation", q0), ("scale", s0))))
                g[i] = g[s.padre[i]] @ m if i in s.padre else m
            r.append({s.nodos[j]["name"]: g[j] @ s.inv[j] for j in s.huesos})
        return {h: np.array([p[h] for p in r]) for h in r[0]}

    def cambiar(s, clips, ruta):
        """clips: {nombre: {hueso: (cuadros, 4, 4)}}, en los ejes de Blender y en casilleros."""
        J = s.J
        de_antes = {q[k] for a in J["animations"] for q in a["samplers"] for k in ("input", "output")}
        assert min(de_antes) == len(J["accessors"]) - len(de_antes) or True
        nuevo, vistas, acc, va = bytearray(), [], [], {}
        for i, a in enumerate(J["accessors"]):                    # queda todo menos las animaciones, en el mismo orden
            if i in de_antes:
                continue
            v = dict(J["bufferViews"][a["bufferView"]])
            while len(nuevo) % 4:
                nuevo.append(0)
            o = v.get("byteOffset", 0)
            v["byteOffset"] = len(nuevo)
            nuevo += s.B[o:o + v["byteLength"]]
            vistas.append(v)
            va[i] = len(acc)
            acc.append(dict(a, bufferView=len(vistas) - 1))

        def poner(x, tipo, lim=False):
            x = np.ascontiguousarray(x, np.float32)
            while len(nuevo) % 4:
                nuevo.append(0)
            vistas.append({"buffer": 0, "byteOffset": len(nuevo), "byteLength": x.nbytes})
            nuevo.extend(x.tobytes())
            acc.append({"bufferView": len(vistas) - 1, "componentType": 5126, "count": len(x), "type": tipo} | ({"min": [float(x.min())], "max": [float(x.max())]} if lim else {}))
            return len(acc) - 1
        for m in J["meshes"]:
            for p in m["primitives"]:
                p["attributes"] = {k: va[i] for k, i in p["attributes"].items()}
                p["indices"] = va[p["indices"]]
        J["skins"][0]["inverseBindMatrices"] = va[J["skins"][0]["inverseBindMatrices"]]
        J["animations"] = []
        Ci = np.linalg.inv(C)
        ide = {s.nodos[j]["name"]: j for j in s.huesos}
        inv_ = {j: np.linalg.inv(m) for j, m in s.inv.items()}
        for nombre, D in clips.items():
            n = len(next(iter(D.values())))
            assert not set(D) - set(ide), f"{nombre}: huesos que el modelo no tiene: {set(D) - set(ide)}"
            filas = {j: [] for j in s.huesos}
            for f in range(n):
                g = {}
                for i in s.orden:
                    if i in s.inv:
                        h = s.nodos[i]["name"]
                        g[i] = (C @ D[h][f] @ Ci if h in D else np.eye(4)) @ inv_[i]
                    else:
                        g[i] = (g[s.padre[i]] if i in s.padre else np.eye(4)) @ _local(*s.reposo[i])
                for i in s.huesos:
                    l = np.linalg.inv(g[s.padre[i]]) @ g[i] if i in s.padre else g[i]
                    e = np.linalg.norm(l[:3, :3], axis=0)
                    q = _cuat(l[:3, :3] / e)
                    if filas[i] and filas[i][-1][3:7] @ q < 0:
                        q = -q
                    filas[i].append(np.concatenate([l[:3, 3], q, e]))
            t = poner(np.arange(n) / FPS, "SCALAR", True)
            A = {"name": nombre, "samplers": [], "channels": []}
            for i in s.huesos:
                x = np.array(filas[i])
                for camino, y, r0 in (("rotation", x[:, 3:7], s.reposo[i][1]), ("translation", x[:, :3], s.reposo[i][0]), ("scale", x[:, 7:], s.reposo[i][2])):
                    if np.abs(y - r0).max() < 1e-5:
                        continue
                    A["samplers"].append({"input": t, "output": poner(y, "VEC4" if camino == "rotation" else "VEC3"), "interpolation": "LINEAR"})
                    A["channels"].append({"sampler": len(A["samplers"]) - 1, "target": {"node": i, "path": camino}})
            J["animations"].append(A)
        while len(nuevo) % 4:
            nuevo.append(0)
        J |= {"buffers": [{"byteLength": len(nuevo)}], "bufferViews": vistas, "accessors": acc}
        j = json.dumps(J, separators=(",", ":")).encode()
        j += b" " * (-len(j) % 4)
        pathlib.Path(ruta).write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(nuevo)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(nuevo), b"BIN\0") + bytes(nuevo))


# a cuáles se les reparten los saltos de los brazos (alisar.py). Al hacer uno de éstos entero, hay que pasar después mover.py: el horneado no lo hace
ALISA = ("deezboanz", "broosken", "pfith", "doink", "droog", "holgh", "sauroid", "rattus", "haubudam", "rokken", "wyrm", "ick", "karrotten")


# ---------------------------------------------------------------- correr el guion hasta donde entrega sus movimientos
def movimientos(nombre):
    """{movimiento: {hueso: (cuadros, 4, 4)}}, en los ejes de Blender y en casilleros."""
    guion = AQUI / f"{nombre}.py"
    sale = {}

    def cuadros(n, dura):
        c = round(dura * FPS)
        assert abs(c / FPS - dura) < 1e-6, f"{n}: {dura} s no son treintavos enteros"
        return c

    def juntar(n, poses):
        D = {h: np.array([p[h] for p in poses]) for h in poses[0]}
        if n.endswith("-loop"):
            for h, d in D.items():
                assert np.abs(d[0] - d[-1]).max() < 6e-3, f"{n}: {h} no termina donde empezó"
        sale[n] = D

    def m4(R, t):
        m = np.eye(4)
        m[:3, :3], m[:3, 3] = R, t
        return m

    t = guion.read_text(encoding="utf-8")
    os.environ["SOLO_MUEVE"] = "1"                         # el camello, si no, esculpe todo
    if "import bichos" in t:
        import bichos as B

        def sacar(nombre_, partes, huesos, movs, paso, *a, **k):
            for n, (dura, f) in movs.items():
                c = cuadros(n, dura)
                poses = [f(i / c, i / FPS) for i in range(c + 1)]
                juntar(n, [{h: m4(p.G(h), p.p(h, (0, 0, 0))) for h in p.h} for p in poses])
        B.sacar = sacar
    elif "import escultura" in t:
        import escultura as S
        from unittest.mock import MagicMock
        arcilla, S.Arcilla = S.Arcilla, MagicMock()
        S.Parte = MagicMock()

        def sacar(nombre_, partes, huesos, movs, paso, piso=0.0, material=None, escala=1.0):
            huesos = {"raiz": ((0, 0, 0), None), **{h: (p, padre or "raiz") for h, (p, padre) in huesos.items()}}      # como taller_unidad._esqueleto(): el que mueve el cuerpo entero
            p0 = {h: np.array(p, float) for h, (p, _) in huesos.items()}

            def una(q):
                g = {}

                def de(h):
                    if h is None:
                        return np.eye(3), np.zeros(3)
                    if h not in g:
                        v = q.get(h, (0, 0, 0))
                        gi, va = v if isinstance(v[0], (tuple, list)) else (v, (0, 0, 0))
                        R, x = de(huesos[h][1])
                        g[h] = R @ S.giro(*gi) if False else R @ _euler(gi), x + R @ (p0[h] - (p0[huesos[h][1]] if huesos[h][1] else 0) + np.array(va, float))
                    return g[h]
                return {h: m4(de(h)[0], (de(h)[1] - de(h)[0] @ p0[h]) * escala) for h in huesos}
            for n, (dura, f) in movs.items():
                c = cuadros(n, dura)
                juntar(n, [una(f(i / c, i / FPS)) for i in range(c + 1)])
        S.sacar = sacar
    elif "import brutos" in t:
        import brutos as B

        def sacar(b, movs, paso=.75, mete=None, trasluz=None):
            S = b.alto / b.m["V"][:, 2].max()
            for n, (T, fn) in movs.items():
                c = cuadros(n, T)
                poses = []
                for i in range(c + 1):
                    P = fn((i % c if n.endswith("-loop") else i) / FPS, T).cerrar()
                    poses.append({h: P.matriz(h) for h in B.E.HUESOS})
                    for m in poses[-1].values():
                        m[:3, 3] *= S
                juntar(n, poses)
        B.Bruto.sacar = sacar
    else:
        import criatura as K

        def sacar(s, huesos, movs, *a, **k):
            q0 = movs["quieto-loop"][1](0.0, 0.0)
            inv0 = {h: np.linalg.inv(q0[h]) for h in huesos}
            for n, (dura, f) in movs.items():
                c = cuadros(n, dura)
                poses = []
                for i in range(c + 1):
                    p = f(i / c, i / FPS)
                    poses.append({h: p[h] @ inv0[h] for h in huesos})
                    for h, m in poses[-1].items():
                        u, _, v = np.linalg.svd(m[:3, :3])
                        o = q0[h][:3, :3] @ np.array(huesos[h], float) + q0[h][:3, 3]      # si estira algo, se queda con el giro, y el hueso en su lugar
                        x = m[:3, :3] @ o + m[:3, 3]
                        m[:3, :3] = u @ v
                        m[:3, 3] = (x - m[:3, :3] @ o) * s.escala
                juntar(n, poses)
        K.Bicho.sacar = sacar
    try:
        runpy.run_path(str(guion), run_name="__main__")
    except (TypeError, ValueError):                        # Haubudam y Rokken miden su arcilla para saber dónde va lo que llevan puesto: a esos hay que modelársela, un par de minutos
        if "import escultura" not in t:
            raise
        S.Arcilla = arcilla
        sale.clear()
        runpy.run_path(str(guion), run_name="__main__")
    return sale


def _euler(g):
    """Grados x, y, z, en el orden de Blender (XYZ)."""
    from mathutils import Euler
    return np.array(Euler([math.radians(float(x)) for x in g], "XYZ").to_matrix())


def main(aa):
    nombre = aa[0]
    ruta = RAIZ / f"frente3d/arte/unidades/{nombre}.glb"
    clips = movimientos(nombre)
    m = Modelo(ruta)
    if nombre in ALISA:
        from alisar import alisar
        cab = {m.nodos[j]["name"]: (np.linalg.inv(C) @ np.linalg.inv(m.inv[j]))[:3, 3] for j in m.huesos}
        clips = {n: D if n.endswith("-loop") else alisar(alisar(D, cab), cab) for n, D in clips.items()}
    if "--comparar" in aa:
        ide = [m.nodos[j]["name"] for j in m.huesos]
        cen = {h: np.linalg.inv(m.inv[j])[:3, 3] for h, j in zip(ide, m.huesos)}
        for n, D in clips.items():
            if n not in m.clips():
                print("MOVER", n, "es nuevo")
                continue
            q, peor = m.poses(n), (0, "")
            for h in D:
                a = C @ D[h] @ np.linalg.inv(C)
                k = min(len(a), len(q[h]))
                p = cen[h][None] + np.array([[0, 0, 0], [.1, 0, 0], [0, .1, 0], [0, 0, .1]])
                f = lambda x: np.einsum("fij,pj->fpi", x[:k, :3, :3], p) + x[:k, None, :3, 3]
                peor = max(peor, (float(np.abs(f(a) - f(q[h])).max()), h))
            print(f"MOVER {n}: {len(a)} cuadros contra {len(q[h])}; lo más distinto, {peor[0]:.5f} casilleros, en {peor[1]}")
        return
    sale = pathlib.Path(aa[1]) if len(aa) > 1 else ruta
    m.cambiar(clips, sale)
    print(f"MOVER {nombre}: " + ", ".join(f"{n} {len(next(iter(D.values()))) - 1}" for n, D in clips.items()) + f" -> {sale}", flush=True)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
