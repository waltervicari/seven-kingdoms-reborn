#!/usr/bin/env python3
"""Un movimiento de un .glb, cuadro por cuadro, sin placa y en segundos: para probar poses (mover.py) antes de mirarlo en la partida.

    python3 arte/unidades/mirar_movimiento.py droog hoja.png atacar_1 [atacar_2 morir...] [--giros=0,45] [--cada=2] [--lado=200] [--toca=.5] [--rival=1] [--desde=0 --hasta=9]

giros: 0, de perfil yendo a la derecha, como el E de 1997; 45, el SE; 90, de frente. --toca: a los cuántos segundos pega; ese cuadro va con borde rojo, dice hasta dónde
llega el arma (la misma cuenta que PeleaMonstruos.medir) y pone un hombre a la distancia a la que se va a parar. Avisa lo que se mete en el suelo y cuánto patina cada pie.
Con el python3 del sistema. 7k-moderno. GPL-3.0-or-later."""
import pathlib
import sys

sys.dont_write_bytecode = True
RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "arte/unidades"))
import numpy as np  # noqa: E402
from mover import FPS, Modelo, dato  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

SUELO = np.array([92, 104, 66.])
ALTO = .74                                      # del recuadro, por cada uno de ancho


def malla(m, nivel="juego"):
    J, B = m.J, m.B
    p = next(q for q in J["meshes"] if q["name"] == nivel)["primitives"][0]
    a = {k: dato(J, B, i) for k, i in p["attributes"].items()}
    return a["POSITION"].astype(float), dato(J, B, p["indices"]).reshape(-1, 3).astype(int), a["TEXCOORD_0"], a["JOINTS_0"].astype(int), a["WEIGHTS_0"].astype(float)


def doblar(V, J_, W, D, f, nom):
    M = np.array([D[h][f] for h in nom])
    return np.einsum("vk,vkij,vj->vi", W, M[J_][:, :, :3, :3], V) + np.einsum("vk,vki->vi", W, M[J_][:, :, :3, 3])


def alcance(V):
    k = (V[:, 1] > .25) & (V[:, 1] < 1.15) & (np.abs(V[:, 0]) < .35)
    return float(V[k, 2].max()) if k.any() else 0.0


def hombre(z):
    """Un muñeco del tamaño de un soldado, para la distancia."""
    r, c = [], []
    a = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    for y, ra in [(y, .075 + .03 * np.sin(np.pi * min(y / .7, 1))) for y in np.linspace(0, .70, 45)] + [(.77 + .075 * np.sin(b), .075 * np.cos(b)) for b in np.linspace(-1.5, 1.5, 16)]:
        r.append(np.stack([ra * np.cos(a), np.full(40, y), z + ra * np.sin(a)], 1))
        c.append(np.full((40, 3), (190, 60, 50) if y < .7 else (225, 180, 150)))
    return np.concatenate(r), np.concatenate(c).astype(float)


def pintar(P, col, giro, lado, ancho, alto_c, ele=30):
    alto = int(lado * ALTO)
    """Puntos con color -> imagen, tapándose bien."""
    g, e = np.radians(giro), np.radians(ele)
    x = P[:, 2] * np.cos(g) + P[:, 0] * np.sin(g)
    lejos = P[:, 0] * np.cos(g) - P[:, 2] * np.sin(g)          # hacia adentro de la pantalla
    y = P[:, 1] * np.cos(e) + lejos * np.sin(e)
    prof = lejos * np.cos(e) - P[:, 1] * np.sin(e)
    k = lado / ancho
    u, v = (x * k + lado * .42).astype(int), (alto * alto_c - y * k).astype(int)
    im = np.tile(SUELO, (alto, lado, 1))
    s = np.stack([(x + P[:, 1] * .25), lejos * np.sin(e)], 1)      # la sombra, al costado
    su, sv = (s[:, 0] * k + lado * .42).astype(int), (alto * alto_c - s[:, 1] * k).astype(int)
    q = (su >= 0) & (su < lado) & (sv >= 0) & (sv < alto)
    im[sv[q], su[q]] = SUELO * .72
    q = (u >= 0) & (u < lado) & (v >= 0) & (v < alto)
    u, v, prof, col = u[q], v[q], prof[q], col[q]
    o = np.argsort(-prof)
    im[v[o], u[o]] = col[o]
    return Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))


def main():
    aa = [a for a in sys.argv[1:] if not a.startswith("--")]
    op = dict(a[2:].split("=") for a in sys.argv[1:] if a.startswith("--"))
    nombre, salida, clips = aa[0], aa[1], aa[2:]
    m = Modelo(nombre if nombre.endswith(".glb") else RAIZ / f"frente3d/arte/unidades/{nombre}.glb")
    nombre = pathlib.Path(nombre).stem
    nom = [m.nodos[j]["name"] for j in m.huesos]
    V, T, UV, J_, W = malla(m)
    tex = next(p for q in ("propio", "color") if (p := RAIZ / f"frente3d/arte/unidades/{nombre}_{q}.webp").exists())
    tex = np.asarray(Image.open(tex).convert("RGB")).astype(float)
    giros, cada, lado = [float(x) for x in op.get("giros", "0,45").split(",")], int(op.get("cada", 2)), int(op.get("lado", 200))
    ancho = float(op.get("ancho", 2.9))
    # puntos sembrados en los triángulos, según lo que miden en pantalla
    ar = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1) / 2
    n = np.clip(np.ceil(ar * (lado / ancho) ** 2 * 3.0), 3, 400).astype(int)
    tr = np.repeat(np.arange(len(T)), n)
    b = np.random.default_rng(1).random((len(tr), 2))
    b = np.where((b.sum(1) > 1)[:, None], 1 - b, b)
    b = np.stack([1 - b.sum(1), b[:, 0], b[:, 1]], 1)
    uv = np.einsum("ij,ijk->ik", b, UV[T[tr]])
    h, w = tex.shape[:2]
    base = tex[np.clip((uv[:, 1] % 1 * h).astype(int), 0, h - 1), np.clip((uv[:, 0] % 1 * w).astype(int), 0, w - 1)]
    luz = np.array([-.55, .75, .35]) / np.linalg.norm([-.55, .75, .35])
    filas = []
    for clip in clips:
        clip, _, toca = clip.partition("@")
        toca = float(toca or op.get("toca", -1))
        D = m.poses(clip)
        N = len(D[nom[0]])
        van = list(range(int(float(op.get("desde", 0)) * FPS), min(N, int(float(op.get("hasta", 99)) * FPS) + 1), cada))
        ft = min(round(toca * FPS), N - 1) if toca >= 0 else -1
        if ft >= 0 and ft not in van:
            van = sorted(van + [ft])
        llega = alcance(doblar(V, J_, W, D, ft, nom)) if ft >= 0 else 0
        adel = float(np.clip(1 + .10 - llega, -.5, .4))
        if ft >= 0:
            print(f"{nombre} {clip}: a los {ft / FPS:.2f} s llega {llega:.2f}; se corre {adel:+.2f}")
        hz, hc = hombre(1 - adel)
        por = {g: [] for g in giros}
        bajo, pies, hondo = [], [], {}
        manda = np.array([nom[j] for j in J_[np.arange(len(V)), W.argmax(1)]])
        for f in range(N):
            P = doblar(V, J_, W, D, f, nom)
            q = P[:, 1].argmin()
            bajo.append((P[q, 1], f, nom[J_[q][W[q].argmax()]]))
            for x in np.unique(manda[P[:, 1] < -.015]):
                z = float(P[manda == x, 1].min())
                if z < hondo.get(x, (0, 0, 0))[0]:
                    hondo[x] = z, f / FPS, float(D[x][f][1, 3])
            pies.append([(D[x][f] @ np.append(-m.inv[m.huesos[nom.index(x)]][:3, 3], 1))[:3] for x in ("pie_d", "pie_i") if x in D])
            if f not in van:
                continue
            Q = P[T]
            nn = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0])
            nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-12)[:, None]
            s = .45 + .75 * np.abs(nn @ luz) * (nn @ luz > 0) + .12 * nn[:, 1]
            pu = np.einsum("ij,ijk->ik", b, Q[tr])
            co = np.clip(base * 1.25 + 18, 0, 255) * s[tr][:, None]
            if ft >= 0 and op.get("rival", "1") == "1":
                pu, co = np.concatenate([pu, hz]), np.concatenate([co, hc])
            for g in giros:
                im = pintar(pu, co, g, lado, ancho, float(op.get("alto", .80)))
                d = ImageDraw.Draw(im)
                d.text((3, 2), f"{f / FPS:.2f}", (255, 255, 160))
                if f == ft:
                    d.rectangle((0, 0, lado - 1, im.height - 1), outline=(255, 40, 30), width=2)
                por[g].append(im)
        x = min(bajo)
        print(f"{nombre} {clip}: {(N - 1) / FPS:.2f} s; lo más bajo {x[0]:.3f} a los {x[1] / FPS:.2f} ({x[2]}); al final {bajo[-1][0]:.3f} ({bajo[-1][2]})")
        if hondo:
            print("   bajo el suelo: " + ", ".join(f"{x} {z:.3f} ({q:.2f} s)" for x, (z, q, _) in sorted(hondo.items(), key=lambda a: a[1])))
            print("   y al final: " + ", ".join(f"{x} {z:.3f}" for x in np.unique(manda) if (z := P[manda == x, 1].min()) < -.008 or clip.startswith("morir") and z > .05))
        pies = np.array(pies)
        if pies.ndim == 3:
            d = np.linalg.norm(np.diff(pies[..., [0, 2]], axis=0), axis=2)
            y = pies[1:, :, 1] - pies[..., 1].min()
            print("   patinan apoyados (d, i): " + ", ".join(f"{(d[:, k] * (y[:, k] < .012)).sum():.2f}" for k in range(d.shape[1])))
        # un salto: de un cuadro al otro un hueso gira mucho más que en los de al lado
        saltos = []
        for x in nom:
            R = np.array([D[x][f][:3, :3] for f in range(N)])
            R = R / np.maximum(np.cbrt(np.abs(np.linalg.det(R)))[:, None, None], 1e-6)
            g_ = np.degrees(np.arccos(np.clip((np.einsum("nij,nij->n", R[1:], R[:-1]) - 1) / 2, -1, 1)))
            for f in range(len(g_)):
                al = max(g_[f - 1] if f else 0, g_[f + 1] if f + 1 < len(g_) else 0)
                if g_[f] > 14 and g_[f] > 2.2 * al + 6:
                    saltos.append((float(g_[f] - al), x, f / FPS, float(g_[f])))
        if saltos:
            print("   SALTOS: " + ", ".join(f"{x} {q:.0f} grados ({t_:.2f} s)" for _, x, t_, q in sorted(saltos, reverse=True)[:8]))
        for g in giros:
            filas.append((f"{clip} {g:.0f}", por[g]))
    col = int(op.get("columnas", 9))
    W_ = lado * min(max(len(f) for _, f in filas), col)
    alt = int(lado * ALTO)
    H_ = sum(alt * -(-len(f) // col) + 14 for _, f in filas)
    t, y = Image.new("RGB", (W_, H_), (40, 46, 30)), 0
    for s, f in filas:
        ImageDraw.Draw(t).text((3, y + 1), s, (255, 255, 255))
        for i, im in enumerate(f):
            t.paste(im, (i % col * lado, y + 14 + i // col * alt))
        y += alt * -(-len(f) // col) + 14
    pathlib.Path(salida).parent.mkdir(parents=True, exist_ok=True)
    t.save(salida)
    print(salida, t.size)


if __name__ == "__main__":
    main()
