"""Escribe un .glb con mallas de varias superficies atadas al esqueleto común, directo desde numpy: byte por byte igual cada vez.

    escribir(ruta, {"aldeano_cerca": {"piel": malla, "ropa": malla, "pelo": malla}, ...})

Cada malla: V, T, UV (por esquina), N, W y además clase (número) y ao (por vértice, 0 a 1), que van en la segunda UV. Con "otros" (n, 14): cómo es cada punto en las otras dos
caras de esa etnia (cuánto se corre, su normal y su ao), en las UV 3 a 6. Los materiales sólo llevan el nombre: Tropa pone el que toca. De (x, y, z) de Blender a (x, z, -y) de Godot. 7k-moderno. GPL-3.0-or-later.
"""
import json
import struct

import numpy as np

import esqueleto as E
import malla as M

NOMBRES = list(E.HUESOS)
_giro = lambda v: np.stack([v[..., 0], v[..., 2], -v[..., 1]], -1)


def _otra(o):
    """De una de las otras caras: cuánto se corre el punto, y en un solo número la normal (dos bytes, en octaedro) y el ao (uno). Un float los guarda exactos."""
    n = _giro(M.unidad(o[:, 3:6]))
    n = n / np.abs(n).sum(1, keepdims=True)
    q = np.where(n[:, 2:3] < 0, (1 - np.abs(n[:, 1::-1])) * np.where(n[:, :2] < 0, -1, 1), n[:, :2])
    b = np.round((np.clip(q, -1, 1) * .5 + .5) * 255)
    return np.concatenate([_giro(o[:, :3]), np.round(np.clip(o[:, 6:7], 0, 1) * 255) + 256 * b[:, :1] + 65536 * b[:, 1:]], 1)


def _vertices(m):
    """Un vértice por cada (posición, uv, signo de la tangente)."""
    t, s = M.tangentes(m["V"], m["T"], m["UV"], m["N"])
    n = len(m["T"]) * 3
    k = np.concatenate([m["T"].reshape(n, 1).astype(float), np.round(m["UV"].reshape(n, 2), 5), s.reshape(n, 1)], 1)
    _, pr, inv = np.unique(k, axis=0, return_index=True, return_inverse=True)
    v = m["T"].reshape(n)[pr]
    W = m["W"][v]
    h = np.argsort(-W, 1, kind="stable")[:, :4]
    w = np.take_along_axis(W, h, 1)
    w = np.where(w < .01, 0, w)
    w = w / w.sum(1, keepdims=True)
    h = np.where(w > 0, h, 0)
    uv = m["UV"].reshape(n, 2)[pr]
    ao = m["ao"][v] if "ao" in m else np.ones(len(v))
    clase = np.broadcast_to(np.asarray(m.get("clase", 0), float), (len(m["T"]),)) if np.ndim(m.get("clase", 0)) == 0 else np.asarray(m["clase"], float)
    cl = np.repeat(clase, 3)[pr]
    otras = {}
    if "otros" in m:
        for i in (0, 1):
            o = _otra(m["otros"][v][:, 7 * i:7 * i + 7])
            otras |= {f"TEXCOORD_{2 + 2 * i}": o[:, :2], f"TEXCOORD_{3 + 2 * i}": o[:, 2:]}
    return dict(POSITION=_giro(m["V"][v]), NORMAL=_giro(M.unidad(m["N"][v])), TANGENT=np.concatenate([_giro(t.reshape(n, 3)[pr]), s.reshape(n, 1)[pr]], 1),
                TEXCOORD_0=np.stack([uv[:, 0], 1 - uv[:, 1]], 1), TEXCOORD_1=np.stack([cl / 8, ao], 1), JOINTS_0=h, WEIGHTS_0=w, **otras), inv.reshape(-1, 3)


def escribir(ruta, mallas):
    bin_, vistas, acc = bytearray(), [], []

    def poner(a, tipo, comp, destino=None):
        d = {5126: np.float32, 5121: np.uint8, 5123: np.uint16, 5125: np.uint32}[comp]
        a = np.ascontiguousarray(a, d)
        while len(bin_) % 4:
            bin_.append(0)
        vistas.append({"buffer": 0, "byteOffset": len(bin_), "byteLength": a.nbytes} | ({"target": destino} if destino else {}))
        bin_.extend(a.tobytes())
        acc.append({"bufferView": len(vistas) - 1, "componentType": comp, "count": len(a), "type": tipo}
                   | ({"min": a.min(0).tolist(), "max": a.max(0).tolist()} if tipo == "VEC3" and destino else {}))
        return len(acc) - 1
    materiales = sorted({s for m in mallas.values() for s in m})
    J = {"asset": {"version": "2.0", "generator": "7k-moderno arte/personas/glb.py"}, "materials": [{"name": n} for n in materiales], "meshes": [], "nodes": [], "scene": 0}
    cab = {n: _giro(np.asarray(E.HUESOS[n][0], float)) for n in NOMBRES}
    for n in NOMBRES:
        p = E.HUESOS[n][2]
        J["nodes"].append({"name": n, "translation": np.round(cab[n] - (cab[p] if p else 0), 7).tolist()}
                          | ({"children": [NOMBRES.index(h) for h in NOMBRES if E.HUESOS[h][2] == n]} if any(E.HUESOS[h][2] == n for h in NOMBRES) else {}))
    inv = np.tile(np.eye(4), (len(NOMBRES), 1, 1))
    for i, n in enumerate(NOMBRES):
        inv[i, 3, :3] = -cab[n]                                  # por columnas
    J["skins"] = [{"joints": list(range(len(NOMBRES))), "skeleton": 0, "inverseBindMatrices": poner(inv.reshape(-1, 16), "MAT4", 5126)}]
    raices = [0]
    for nombre, sups in mallas.items():
        prims = []
        for s, m in sups.items():
            a, idx = _vertices(m)
            at = {k: poner(v, {2: "VEC2", 3: "VEC3", 4: "VEC4"}[v.shape[1]], 5121 if k == "JOINTS_0" else 5126, 34962) for k, v in a.items()}
            prims.append({"attributes": at, "indices": poner(idx.reshape(-1), "SCALAR", 5125, 34963), "material": materiales.index(s)})
        J["meshes"].append({"name": nombre, "primitives": prims})
        J["nodes"].append({"name": nombre, "mesh": len(J["meshes"]) - 1, "skin": 0})
        raices.append(len(J["nodes"]) - 1)
    J["scenes"] = [{"nodes": raices}]
    while len(bin_) % 4:
        bin_.append(0)
    J |= {"buffers": [{"byteLength": len(bin_)}], "bufferViews": vistas, "accessors": acc}
    j = json.dumps(J, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    ruta.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(bin_)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(bin_), b"BIN\0") + bytes(bin_))
