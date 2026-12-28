# Escribe mallas en .glb desde numpy: posición, normal, uv, color por vértice y un material con nombre por parte.
# Sin Blender de por medio: la misma entrada da el mismo archivo. 7k-moderno, GPL-3.0-or-later
import json, pathlib, struct
import numpy as np


class Malla:
    """Junta partes. Cada vértice: posición, normal, uv y color (r = luz ambiente, g = azar, b = viento, a = libre)."""
    def __init__(s): s.p, s.n, s.u, s.c, s.i, s.k = [], [], [], [], [], 0

    def poner(s, p, n, u, c, i):
        s.p.append(np.asarray(p, float)); s.n.append(np.asarray(n, float)); s.u.append(np.asarray(u, float))
        s.c.append(np.asarray(c, float)); s.i.append(np.asarray(i, int).reshape(-1, 3) + s.k); s.k += len(p)
        return s

    def triangulos(s): return sum(len(i) for i in s.i)


def guardar_glb(ruta, mallas):
    """mallas: {nombre: {material: Malla}}. Cada nombre es un nodo; cada material, una superficie."""
    bin_, vistas, acc, mats, meshes, nodos = b"", [], [], [], [], []
    def dato(a, tipo, comp, meta, limites=False):
        nonlocal bin_
        bin_ += b"\0" * (-len(bin_) % 4)
        b = a.tobytes()
        vistas.append({"buffer": 0, "byteOffset": len(bin_), "byteLength": len(b), "target": meta})
        bin_ += b
        x = {"bufferView": len(vistas) - 1, "componentType": comp, "count": len(a), "type": tipo}
        if comp == 5121: x["normalized"] = True
        if limites: x["min"], x["max"] = a.min(0).tolist(), a.max(0).tolist()
        acc.append(x)
        return len(acc) - 1
    for nombre, partes in mallas.items():
        prim = []
        for mat, m in partes.items():
            if mat not in mats: mats.append(mat)
            n = np.vstack(m.n); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
            a = {"POSITION": dato(np.vstack(m.p).astype("<f4"), "VEC3", 5126, 34962, True), "NORMAL": dato(n.astype("<f4"), "VEC3", 5126, 34962),
                 "TEXCOORD_0": dato(np.vstack(m.u).astype("<f4"), "VEC2", 5126, 34962),
                 "COLOR_0": dato((np.clip(np.vstack(m.c), 0, 1) * 255 + .5).astype("u1"), "VEC4", 5121, 34962)}
            prim.append({"attributes": a, "indices": dato(np.vstack(m.i).astype("<u4").reshape(-1), "SCALAR", 5125, 34963), "material": mats.index(mat)})
        meshes.append({"name": nombre, "primitives": prim}); nodos.append({"name": nombre, "mesh": len(meshes) - 1})
    j = {"asset": {"version": "2.0", "generator": "7k-moderno arte/terreno/glb.py"}, "scene": 0, "scenes": [{"nodes": list(range(len(nodos)))}],
         "nodes": nodos, "meshes": meshes, "materials": [{"name": m} for m in mats], "accessors": acc, "bufferViews": vistas, "buffers": [{"byteLength": len(bin_)}]}
    t = json.dumps(j, separators=(",", ":")).encode(); t += b" " * (-len(t) % 4); bin_ += b"\0" * (-len(bin_) % 4)
    pathlib.Path(ruta).write_bytes(struct.pack("<III", 0x46546C67, 2, 28 + len(t) + len(bin_)) + struct.pack("<II", len(t), 0x4E4F534A) + t
                                   + struct.pack("<II", len(bin_), 0x004E4942) + bin_)
    for n, p in mallas.items():
        print(f"  {n:16s} {sum(m.triangulos() for m in p.values()):5d} triángulos")
