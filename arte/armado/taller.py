"""Junta todo lo de la obra y el derrumbe de un edificio y escribe los archivos que lee Godot.

Lo propio de cada edificio son unos pocos datos: un módulo NOMBRE_obra.py, o cualquier objeto que tenga estos nombres (ver Obras). El modelo no se entera:
arte/normandos/taller.py, sacar(..., obras=Obras({nodo: datos}, ...)), hace todo lo demás:

    obras = Obras({"fuerte": fuerte_obra}, (fuerte, O, ob), franjas=REG, lado=ANCHO, alto=ALTO, px=PX)
    m = armar()                      # con las funciones ya envueltas: queda anotado qué triángulos hizo cada una
    obras.partir({"fuerte": m}, {"fuerte": m_lejos})      # m ya horneada y con su mapa propio. Simula, o lee lo simulado
    obras.numerar("fuerte", False, m.objeto("fuerte"))    # el número de pieza, en cada vértice
    obras.guardar(salida)

Por cada nodo escribe NODO_piezas.glb (si en el archivo hay uno solo, con el nombre del archivo: maya_fuerte_piezas.glb) (los lados de adentro, los pedazos de lo que se cortó y la utilería, de cerca y de lejos, y la grúa), NODO_piezas.exr (la tabla),
NODO_piezas_derrumbe.png (derrumbe.Derrumbe.textura), NODO_piezas_suelo.png y NODO_piezas.json. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import collections
import hashlib
import json
import math
import pathlib
import random
import sys

import bpy
import numpy as np
from mathutils import Vector

from . import derrumbe, piezas, utileria
from .guardar import guardar_exr, guardar_png

V = Vector
CACHE = pathlib.Path(__file__).resolve().parents[2] / ".sk/obra"


class Taller:
    def __init__(s, nombre, franjas, lado=2048, px=448, trozo=(.20, .125), grueso=.075, alto=None, suyas=None, archivo=None, losa=.23, sin_reves=(), son=None, fondo=None, como=None, piso=0.0, agua=None, menudo=None, sin_reves_lejos=(), forro=False, de_a_pares=False, reves=None, franjas_de=None, gajos=()):
        s.nombre, s.archivo = nombre, archivo or nombre      # el nodo, y cómo empiezan sus archivos
        s.como = dict(franjas=franjas, lado=lado, px=px, trozo=trozo, grueso=grueso, alto=alto, suyas=suyas, losa=losa, son=son, fondo=fondo, como=como, forro=forro, de_a_pares=de_a_pares, reves=reves, franjas_de=franjas_de, gajos=gajos)
        s.trozo_lejos = tuple(1.7 * e if isinstance(e, (int, float)) else tuple(1.7 * k for k in e) for e in trozo) if losa > .23 else trozo      # el que pidió losas grandes, de lejos las quiere más grandes todavía
        s.ed = s.el = s.u = None
        s.nodos = []            # (nombre, malla, de, piezas)
        s.caidas, s.golpes, s.der, s.baja = [], [], None, None
        s.lado_suelo = 4.0
        s.sin_reves_lejos = sin_reves_lejos
        s.sin_reves, s.piso, s.agua, s.menudo = sin_reves, piso, agua, menudo

    def cerca(s, m, marcas=()):
        s.ed = piezas.Edificio(m, marcas, **s.como)
        s.ed.piso = s.piso
        s.ed.contactos()
        derrumbe.agrupar(s.ed, *(s.menudo if isinstance(s.menudo, tuple) else [s.menudo] if s.menudo else []))
        return s.ed

    def lejos(s, m, marcas=()):
        """El modelo de lejos usa los turnos y los cuerpos del de cerca: cada pieza busca la suya por el lugar."""
        s.el = piezas.Edificio(m, marcas, **{**s.como, "tablon": .45, "losa": max(.40, s.como["losa"]), "trozo": s.trozo_lejos})
        s.el.parecidas(s.ed)
        s._filas()
        s.nodos.append(("dentro_lejos", *s._adentro(s.el, True)))
        s.nodos.append(("partidas_lejos", *s.el.partidas(), s.el.piezas))
        return s.el

    def _adentro(s, ed, solo_hojas):
        sin = {*s.sin_reves, *(s.sin_reves_lejos if solo_hojas else ())}
        todas = ed.piezas_todas = ed.piezas
        ed.piezas = [p for p in todas if not (p.parte and p.parte[0] in sin)]
        d = ed.por_dentro(solo_hojas=solo_hojas)
        ed.piezas = todas
        return d, ed.de_dentro, todas

    def utileria(s, Malla, dibujar, **k):
        """Dos veces la misma, de cerca y de lejos: 'dibujar' tiene que pedir siempre las mismas cosas en el mismo orden."""
        import malla as mm
        r = []
        for bajo in (False, True):
            antes = getattr(mm, "BAJO", None)
            if antes is not None:
                mm.BAJO = bajo
            else:
                mm.NIVEL = int(bajo)
            m = Malla(31)
            u = utileria.Utileria(m, s.ed, **k)
            dibujar(u)
            m.hornear(12, dist=.35, sem=5)
            de = [0] * len(m.P)
            for p in u.piezas:
                for i in range(*p.extra):
                    de[i] = p.id
            r.append((u, m, de))
            if antes is not None:
                mm.BAJO = antes
            else:
                mm.NIVEL = 0
        if len(r[0][0].piezas) != len(r[1][0].piezas):
            raise SystemExit(f"la utilería de lejos pidió {len(r[1][0].piezas)} cosas y la de cerca {len(r[0][0].piezas)}")
        s.u = r[0][0]
        s._filas()
        s.nodos.append(("util", r[0][1], r[0][2], s.u.piezas))
        s.nodos.append(("util_lejos", r[1][1], r[1][2], s.u.piezas))
        if s.u.grua:
            for n, g in s.u.mallas_de_grua(Malla).items():
                s.nodos.append((n, g, None, None))
        print(f"  utilería: {len(s.u.piezas)} cosas, {r[0][1].tris} triángulos de cerca y {r[1][1].tris} de lejos", flush=True)
        return s.u

    def _filas(s):
        k = 0
        for L in (s.ed.piezas, s.u.piezas if s.u else [], s.el.piezas if s.el else []):
            for p in L:
                p.fila = k
                k += 1

    def derrumbar(s, guiones, dura=3.4, baja=None, solo=None, **k):
        """guiones = [lista de eventos, ...], uno por variante (ver derrumbe.Derrumbe.correr). baja = (hasta, guion): el derrumbe de una
        obra que no pasó de ese avance, simulado sólo con lo que hay hasta ahí; va último. Guarda lo simulado en .sk/obra: si no
        cambió nada, no lo vuelve a hacer. solo = i: nada más que esa variante, para hacer cada una en un proceso (arte/armado/simular.sh)."""
        if s.agua is not None:
            k["agua"] = s.agua
        s.der = derrumbe.Derrumbe(s.ed, dura=dura, **k)
        s.baja = derrumbe.Derrumbe(s.ed, dura=dura, hasta=baja[0], **k) if baja else None
        todos = [(s.der, g) for g in guiones] + ([(s.baja, baja[1])] if baja else [])
        CACHE.mkdir(parents=True, exist_ok=True)
        codigo = pathlib.Path(derrumbe.__file__).read_bytes() + repr([derrumbe.VERSION, derrumbe.CPS, derrumbe.PASOS, derrumbe.G, derrumbe.DENSIDAD, derrumbe.AGUANTE]).encode()
        forma = json.dumps([[round(q, 4) for p in ps for q in (*p.lo, *p.hi)] for ps in s.ed.cuerpos]).encode() + repr(sorted((k, *sorted(v)) for k, v in s.ed.toca.items())).encode() + repr([p.mat for p in s.ed.piezas]).encode()
        if s.piso:
            codigo += repr(s.piso).encode()
        if s.como["fondo"]:
            forma += repr([[round(q, 4) for q in p.fondo] for p in s.ed.piezas if p.fondo]).encode()
        s.caidas = []
        for i, (d, g) in enumerate(todos):
            if solo is not None and solo != i:
                continue
            quienes = repr(d.estan).encode() if d is s.baja else b""
            h = hashlib.sha1(codigo + forma + quienes + repr((g, dura, k)).encode()).hexdigest()[:12]
            f = CACHE / f"{s.archivo}_{i}_{h}.npy"
            if f.exists():
                M = np.load(f)
                d.centros()
            else:
                M = d.correr(g, semilla=i + 1)
                d.centros()                    # las mismas masas que leyéndolo del disco: si no, la lista de golpes de la primera vez salía distinta
                for viejo in CACHE.glob(f"{s.archivo}_{i}_*.npy"):
                    viejo.unlink()
                np.save(f, M)
            s.caidas.append(d.asentar(M))
        if solo is not None:
            return s.caidas
        s.golpes = []
        for M, (d, guion) in zip(s.caidas, todos):
            g = d.golpes_de(M)
            top = sorted((q[4] for q in g), reverse=True)[:max(1, len(g) // 40)][-1] if g else 1
            if d is s.baja:                      # lo que recién se empezó no levanta la nube de un edificio entero
                top = max(top, .55 * s.top)
            else:
                s.top = max(top, getattr(s, "top", 0))
            # los que cuentan, y no más de los que se pueden ver
            g = sorted(g, key=lambda q: -q[4])[:170]
            # y lo que revienta levanta su propia nube, antes de que nada haya caído
            for t, que, e in guion:
                if que == "revienta":
                    (x0, y0, z0), (x1, y1, z1) = e["caja"]
                    ks = [k for k, c in enumerate(d.centro) if x0 <= c.x <= x1 and y0 <= c.y <= y1 and z0 <= c.z <= z1 and k not in d.firmes and d.estan[k]]
                    hay = d.cuando_hay(ks, [d.masa[k] for k in ks])
                    de = collections.Counter(d.cuerpos[k][0].mat for k in ks).most_common(1)[0][0] if ks else "piedra"
                    de = de if de in piezas.SU_CANTO else "piedra"
                    for a, b in ((.15, .2), (.5, .05), (.85, .2), (.1, .7), (.9, .7), (.5, .5)):
                        g.append([t + .04 + .05 * a, x0 + (x1 - x0) * a, y0 + (y1 - y0) * b, z0 + (z1 - z0) * .4, top * .42 * min(1, (e.get("lejos", .4) / .4) ** 2), de, hay])
            s.golpes.append(sorted([[round(q[0], 3), *(round(e, 3) for e in piezas.godot(q[1:4])), round(min(1.0, (q[4] / top) ** .6), 3), q[5], *q[6]] for q in g]))
        # la oscuridad de adentro y el forro de los techos acompañan a lo más alto que tienen al lado, y se van cuando eso se mueve
        for p in s.ed.piezas:
            if p.mat == "hueco":
                v = [k for k in s.ed.toca[p.id] if s.ed.piezas[k].cuerpo >= 0 and s.ed.piezas[k].mat != "hueco"]
                p.cuerpo = s.ed.piezas[max(v, key=lambda k: s.ed.piezas[k].c.z)].cuerpo if v else -1
        return s.caidas

    def _caidas(s):
        """Cómo cae sola cada pieza: las del edificio cuando se sueltan por el daño o al desarmarlo, y todo lo que rodea la obra."""
        r = random.Random(17)
        P = s.ed.m.P
        for p in s.ed.piezas:
            f = p.n if p.n.length > .5 and abs(p.n.z) < .95 else p.c
            piezas.caida(p, np.array([tuple(P[i]) for i in p.ids]), r, (f.x, f.y), p.hacia, piso=s.piso)
        if s.u:
            s.u.caidas()

    def numerar(s, ob, ed):
        piezas.numerar(ob, ed.quieta, ed.de_quieta, ed.piezas)

    def guardar(s, salida, focos=(), prendidos=None, materiales=.055, aire=1.5, material="normando", mallas=None):
        """focos = [(x, y, z, peso)]: de dónde sale el humo, en ejes de Blender. prendidos = {nodo de la escena: (lugar, cae)}: lo que
        no es de piezas y va agarrado a una (la bandera, una antorcha); si no cae, se apaga cuando se mueve de donde estaba. Con cae="entero", algo rígido con
        su propio nodo (una rueda que gira): baja a su lugar y se cae con su pieza. Con cae="suelto", lo que está en el suelo por su cuenta (un carro): en vez
        de lugar va su turno, y se hunde con la ruina."""
        import malla as mm
        salida = pathlib.Path(salida)
        s.nodos.append(("dentro", *s._adentro(s.ed, False)))
        s.nodos.append(("partidas", *s.ed.partidas(), s.ed.piezas))
        s._caidas()
        if s.el:
            s.el.parecidas(s.ed)
        s._filas()
        listas = [s.ed.piezas, s.u.piezas if s.u else [], s.el.piezas if s.el else []]
        tabla = piezas.tabla(listas)
        guardar_exr(salida / f"{s.archivo}_piezas.exr", tabla)
        suelo = s._zanja()
        guardar_png(salida / f"{s.archivo}_piezas_suelo.png", suelo)
        placa = {"tabla": tabla.shape[0] * tabla.shape[1] * 8, "suelo": suelo.shape[0] * suelo.shape[1] * 4}      # en bytes, sin comprimir: lo cuenta memoria.py
        j = {"mallas": mallas or [s.nombre], "esperan": any(p.espera < p.turno for p in s.ed.piezas), "ladean": any(p.ladea for p in s.ed.piezas), "aire": aire, "materiales": materiales, "cps": derrumbe.CPS, "variantes": len(s.caidas) - (s.baja is not None),
             "baja": s.baja.hasta if s.baja else 0,       # con menos avance que éste, el derrumbe es el último de la lista
             "cuadros": len(s.caidas[0]) if s.caidas else 1, "dura": (len(s.caidas[0]) - 1) / derrumbe.CPS if s.caidas else 0,
             "focos": [[*(round(e, 3) for e in piezas.godot(f)), f[3] if len(f) > 3 else 1.0] for f in focos],
             "focos_caen": [s._agarrado(f[:3], hasta=1.7, cerca=("madera", "teja", "cuero")) for f in focos],       # las llamas van con su techo
             "golpes": s.golpes, "golpes_obra": s._golpes_de_obra(), "prendidos": {}, "grua": None, "placa": placa}
        if s.agua is not None:
            j["agua"] = s.agua
        if s.caidas:
            T = s.der.textura(s.caidas, s.baja)
            # en el disco, un PNG común del doble de ancho: cada número de 16 bits, en dos canales. Lo junta Piezas3D.preparar()
            guardar_png(salida / f"{s.archivo}_piezas_derrumbe.png", T.view(np.uint8).reshape(len(T), -1, 4) / 255)
            placa["derrumbe"] = T.nbytes
        for n, (lugar, cae) in (prendidos or {}).items():
            j["prendidos"][n] = {"cae": cae, "turno": lugar} if cae == "suelto" else {"cae": cae, **s._agarrado(lugar)}
        if s.u and s.u.grua:
            j["grua"] = s._grua()
        (salida / f"{s.archivo}_piezas.json").write_text(json.dumps(j, separators=(",", ":"), ensure_ascii=False))
        mm.limpiar()
        for n, m, de, ps in s.nodos:
            if not m.T:
                continue
            ob = m.objeto(n, material)
            if de is not None:
                piezas.numerar(ob, m, de, ps)
        if s.agua is None:
            s._tierra_removida(material)
        mm.exportar(salida / f"{s.archivo}_piezas.glb")
        for f in sorted(salida.glob(f"{s.archivo}_piezas*")):
            if f.suffix not in (".import", ".tres"):
                print(f"  {f.name}: {f.stat().st_size / 1e6:.2f} MB")
        for n, _, de, ps in s.nodos:
            if n in ("dentro", "dentro_lejos"):      # lo que más pesa en el disco: si hay que achicar, por acá
                parte = collections.Counter(ps[k].parte[0] if ps[k].parte else "*" for k in de)
                print(f"  {n}, vértices por parte:", ", ".join(f"{k} {v}" for k, v in parte.most_common(9)), flush=True)
        print("  triángulos:", {n: len(m.T) for n, m, _, _ in s.nodos}, "filas", sum(map(len, listas)), flush=True)
        print(f"  {s.archivo}, en la placa: {sum(placa.values()) / 2 ** 20:.2f} MB (" + ", ".join(f"{n} {b / 2 ** 20:.2f}" for n, b in placa.items()) + ")", flush=True)

    def _tierra_removida(s, material):
        me = bpy.data.meshes.new("suelo_obra")
        h = s.lado_suelo / 2
        me.from_pydata([(-h, -h, .018), (h, -h, .018), (h, h, .018), (-h, h, .018)], [], [(0, 1, 2, 3)])
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
        me.materials.append(bpy.data.materials.get(material))
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("suelo_obra", me))

    def _agarrado(s, lugar, hasta=99, cerca=None):
        """El camino, en cada derrumbe, de la pieza más cercana a un lugar: para lo que va prendido a ella."""
        if not s.caidas:
            return {}
        ps = [p for p in s.ed.piezas if p.cuerpo >= 0 and p.mat != "hueco" and (not cerca or p.mat in cerca)]
        ps = ps or [p for p in s.ed.piezas if p.cuerpo >= 0 and p.mat != "hueco"]      # una guarida de piedra no tiene ni madera ni teja
        p = min(ps, key=lambda p: max(max(p.lo[e] - lugar[e], lugar[e] - p.hi[e], 0) for e in range(3)) + .2 * (p.c - V(lugar)).length)
        n = min(len(s.caidas[0]), round(hasta * derrumbe.CPS) + 2)
        return {"turno": round(p.turno + .012, 4), "centro": [round(e, 4) for e in piezas.godot(s.der.centro[p.cuerpo])],
                "caidas": [[[round(float(e), 4) for e in (q[0], q[2], -q[1], q[4], q[6], -q[5], q[3])] for q in M[:n, p.cuerpo]] for M in s.caidas]}

    def _zanja(s, n=128):
        """Máscara del suelo mientras se trabaja: R, por dónde va el cimiento; G, lo que se pisa. Un cuadrado de s.lado_suelo casilleros."""
        L = s.lado_suelo
        r, g = np.zeros((n, n)), np.zeros((n, n))
        e = ((np.arange(n) + .5) / n - .5) * L
        X, Z = np.meshgrid(e, e)
        for p in s.ed.piezas:
            if p.lo.z > .06 or p.mat in ("planta", "tela", "tierra") or p.junta:
                continue
            pie = [p.c] if max(p.tam) < .12 else [V((p.lo.x + (p.hi.x - p.lo.x) * a, p.lo.y + (p.hi.y - p.lo.y) * b, 0)) for a in (.1, .5, .9) for b in (.1, .5, .9)]
            for q in pie:
                d = np.hypot(X - q.x, Z + q.y)
                if p.mat == "piedra" and p.lo.z < .02 and p.hoja:
                    r = np.maximum(r, np.clip(1.35 - d / .10, 0, 1))
                g = np.maximum(g, np.clip(1.5 - d / .42, 0, 1))
        f = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None, :]) * n
        borra = lambda q, k: np.fft.ifft2(np.fft.fft2(q) * np.exp(-(f * k) ** 2)).real
        b = np.minimum(np.minimum(e + L / 2, L / 2 - e)[None, :], np.minimum(e + L / 2, L / 2 - e)[:, None])
        orilla = np.clip(b / .25, 0, 1)
        return np.dstack([borra(r, .012) * orilla, borra(g, .03) * orilla, np.zeros_like(r)])

    def _golpes_de_obra(s, cada=.0032):
        """Qué piezas levantan polvo al asentarse: las grandes, y no más de una por instante."""
        r, ult = [], -1.0
        for p in sorted(s.ed.piezas, key=lambda p: p.turno):
            if p.mat in ("hueco", "planta") or p.turno - ult < cada or p.area < .012:
                continue
            ult = p.turno
            f = min(1.0, (p.area / .16) ** .5 * {"piedra": 1.0, "madera": .8, "teja": .5}.get(p.mat, .5))
            q = piezas.godot((p.c.x, p.c.y, max(p.lo.z, .02 if s.agua is None else s.agua)))
            r.append([round(p.turno, 4), *(round(e, 3) for e in q), round(f, 2), p.mat if s.agua is None or p.lo.z > s.agua else "agua", round(p.dura * piezas.APOYA.get(p.modo, .60), 2)])
        return r

    def _grua(s, muestras=40):
        g = s.u.grua
        q = g["donde"]
        T = []
        ang, z = None, .6
        for i in range(muestras + 1):
            a = i / muestras
            ps = [p for p in s.ed.piezas if abs(p.turno - a) < .025 and p.mat != "planta" and .25 < (p.c - q).to_2d().length < g["brazo"] + .35 and p.c.z > .3]
            if ps:
                c = sum((p.c for p in ps), V((0, 0, 0))) / len(ps)
                n = math.atan2(-(c.y - q.y), c.x - q.x)        # en Godot, Z = -Y
                if ang is not None:
                    n = ang + (n - ang + math.pi) % math.tau - math.pi
                ang = n if ang is None else ang + (n - ang) * .6
                z += (max(p.hi.z for p in ps) - z) * .7
            T.append([round(a, 3), None if ang is None else round(ang, 3), round(z, 3)])
        prim = next(t[1] for t in T if t[1] is not None)
        for t in T:
            t[1] = prim if t[1] is None else t[1]
        p = g["pila"] - q
        c = g["poste"].cae
        iza = {}                # lo que la grúa lleva de verdad: de dónde y hasta dónde, por turno. Sin nada de esto, va y viene con una carga cualquiera
        for v in s.ed.piezas:
            if v.modo == piezas.IZA:
                iza.setdefault((round(v.turno, 4), v.dura, round(v.tarda, 4)), {})[tuple(round(e, 4) for e in (*piezas.godot(v.pivote + v.desde), *piezas.godot(v.pivote)))] = v.viaje
        # dos cosas en el mismo viaje, cada una colgada de su lugar: el gancho va por el medio
        iza = [[*k, *(round(sum(e) / len(q), 4) for e in zip(*q)), round(sum(q.values()) / len(q), 3)] for k, q in sorted(iza.items())]
        return {"iza": iza, "cae": {"centro": [round(e, 4) for e in piezas.godot(c["centro"])], "corre": [round(e, 4) for e in piezas.godot(c["corre"])], "giro": [round(e, 4) for e in piezas.godot(c["giro"])],
                        "seg": round(c["seg"], 3), "espera": round(c["espera"], 3)},
                "poste": round(g["poste"].turno, 4), "poste_sale": round(g["poste"].sale, 4), "fila": g["poste"].fila,
                "donde": [round(e, 3) for e in piezas.godot(q)], "alto": g["alto"], "brazo": g["brazo"], "pila": [round(math.atan2(-p.y, p.x), 3), round(g["pila"].z, 3)],
                "turno": g["turno"], "sale": g["sale"], "trabajo": T}


class Obras:
    """La obra y el derrumbe de todo lo que sale de un archivo: un edificio, o las casas de un pueblo. de = {nodo del .glb: sus datos}. Los datos son un módulo
    NOMBRE_obra.py o cualquier objeto con estos nombres; de todos, sólo hacen falta los cinco primeros:
        PARTES, JUNTAS   las funciones del modelo que hacen cada parte, y las que hacen un objeto entero
        PLAN             {parte: (desde, hasta)}: ver piezas.Edificio.ordenar
        FOCOS            [(x, y, z, peso)]: de dónde sale el humo
        GUIONES          los derrumbes
        BAJA             (hasta, guion): el de la obra que recién empieza
        DURA             cuántos segundos dura cada uno: 4 como mucho, y es lo que va si no está
        CORRAL           (este y oeste, sur y norte): hasta dónde llega un escombro, en casilleros desde el medio, para que no se le meta al vecino. Ver derrumbe.Derrumbe
        APOYA            True: al final del derrumbe nada queda en el aire; lo que no tiene nada debajo cae y se acuesta. Los hechos antes van sin esto
        alrededor(u)     andamios, pilas y grúa (utileria.Utileria)
        PRENDIDOS        {nodo de la escena: (lugar, cae)}, o una función que lo devuelve: lo que va agarrado de una pieza (ver Taller.guardar)
        turnos(ed)       para correr turnos de a una pieza, después de PLAN: qué lanza va primero, qué lleva la grúa y cuándo. Va acá y no en ajustar() porque la
                         BAJA depende de los turnos. Al terminar, ed.apoyar()
        ajustar(ed)      para retocar piezas de a una, ya con su turno y de dónde vienen (ed.piezas): cómo llega una viga grande, qué no se cae con el daño...
        LADO_SUELO       casilleros que mide el cuadrado de tierra removida: 4, para una huella de 3 x 3
        GRUESO, TROZO    espesor y tamaño de las piedras en que se corta una pared de una sola lámina: ver piezas.Edificio. TROZO = (largo, alto, (largo, alto)): lo tercero, para los techos de teja
        LOSA             lo mismo para una cara de cuatro puntas: .23. Con .40 los lados de adentro pesan mucho menos en el disco (y los de lejos también se cortan más grandes)
        FRANJAS          {franja: material}: lo que en todo el edificio no es como dice piezas.MATERIAL. Las guaridas, FRANJAS = piezas.GUARIDAS
        GAJOS            funciones que hacen, en cada llamada, un pedazo de una piel de una sola lámina: cada uno cae entero, con el espesor que diga GRUESO
        COMO             {función: {franja: material}}: lo que ahí no es de lo que dice la franja, como una cúpula o una teja pintada con la tela del reino
        FORRO            True: el entablado que va bajo las tablillas de un tejado() se va con ellas. Sin esto es una sola pieza de punta a punta, que al caer queda
                         colgada de un poste. Lo llevan los siete edificios comunes, y por ellos, sus variantes
        DE_A_PARES       True: si una pared alabeada queda cortada en dientes de sierra. Cambia los cortes del edificio entero; los hechos antes van sin esto
        REVES            (r, g, b): lo menos claro que puede ser el dorso de una tabla o de una teja. Sin esto, caído, el de un forro oscuro se ve negro. (.80, .73, .64)
        SIN_REVES        partes a las que no se les hacen los lados de adentro, porque no se ven: un techo de paja, un piso
        SIN_REVES_LEJOS  lo mismo, sólo en la copia de lejos: lo que tiene cientos de piezas chicas (escamas, escalones)
        MENUDO           desde qué volumen una pieza cae por su cuenta; lo más chico va pegado a su vecina. 2,2e-4 si no se dice: (.0016, (.36, .26)), además, las tejas de a
                         más: ancho y alto del paquete. Es lo que baja el derrumbe en la placa
        PISO, AGUA       en casilleros: a qué altura está el fondo, y el agua que lo tapa. Lo que cae salpica y se hunde, y no hay tierra removida (puerto_obra.py)
        SON, FONDO       {junta: material}, lo que no se porta como lo que dice su dibujo, y {junta: hondura}, lo que viene sin el dorso: ver piezas.Edificio
    modulos = dónde buscar esas funciones: el del modelo y los que usa. Lo demás, el atlas: franjas, lado, alto y px."""

    def __init__(s, de, modulos, **atlas):
        s.de, s.atlas = de, atlas
        s.marcas = piezas.Marcas(*modulos, partes=dict.fromkeys(n for q in de.values() for n in q.PARTES), juntas=dict.fromkeys(n for q in de.values() for n in q.JUNTAS),
                                 es={k: v for q in de.values() for k, v in getattr(q, "ES", {}).items()}, tolera=any(getattr(q, "tolera", False) for q in de.values()))
        s.propio = modulos[0]
        s.talleres = {}
        s.nombre = None

    def llamarse(s, nombre):
        """nombre = el del .glb que se está haciendo. Con un solo nodo, sus archivos se llaman así: el de los diez fuertes es «fuerte»."""
        s.nombre = nombre

    def juntar(s, nodos):
        """Un edificio por piezas es una sola malla. Lo que en la escena simple está sólo sin daño (sano_...) es una parte más, que se construye y se cae; y lo que
        aparece con el daño (dano1_, dano2_), acá sobra: el daño lo hacen las piezas."""
        if len(s.de) != 1:
            return nodos
        (n,) = s.de
        r = {}
        for k, m in nodos.items():
            if k.startswith("sano_"):
                s.marcas.mudar(m, nodos[n])
                nodos[n].sumar(m)
            elif not k.startswith(("dano1_", "dano2_")):
                r[k] = m
        return r

    def _taller(s, n, m):
        """El modelo de cerca, en piezas y ordenado: lo que hace falta para simular."""
        q = s.de[n]
        mas = {k: getattr(q, d) for k, d in (("grueso", "GRUESO"), ("trozo", "TROZO"), ("losa", "LOSA"), ("sin_reves", "SIN_REVES"), ("sin_reves_lejos", "SIN_REVES_LEJOS"), ("son", "SON"), ("fondo", "FONDO"), ("como", "COMO"), ("forro", "FORRO"), ("de_a_pares", "DE_A_PARES"), ("reves", "REVES"), ("piso", "PISO"), ("agua", "AGUA"), ("menudo", "MENUDO"), ("franjas_de", "FRANJAS"), ("gajos", "GAJOS")) if hasattr(q, d)}
        t = s.talleres[n] = Taller(n, archivo=s.nombre if len(s.de) == 1 else n, **s.atlas, **mas)
        t.lado_suelo = getattr(q, "LADO_SUELO", t.lado_suelo)
        t.cerca(m, s.marcas.de(m)).ordenar(q.PLAN)
        if hasattr(q, "turnos"):
            q.turnos(t.ed)
        return t, q

    def _derrumbar(s, t, q, solo=None):
        mas = {"corral": q.CORRAL} if hasattr(q, "CORRAL") else {}
        if getattr(q, "tolera", False):
            mas["tolera"] = True
        if getattr(q, "APOYA", False):
            mas["apoya"] = True
        return t.derrumbar(q.GUIONES, getattr(q, "DURA", 4.0), getattr(q, "BAJA", None), solo, **mas)

    def simular(s, cerca, cual):
        """Lo que le toca a este proceso (arte/armado/simular.sh). cual = "2/4": de todas las variantes de todos los nodos, repartidas en cuatro, el tercer
        montón. "2/4:chica_arco,alta_tres", sólo de esos."""
        cual, _, nodos = cual.partition(":")
        i, de = map(int, cual.split("/"))
        nodos = [n for n in cerca if n in s.de and (not nodos or n in nodos.split(","))]
        va = 0
        for n in nodos:
            cuantas = len(s.de[n].GUIONES) + hasattr(s.de[n], "BAJA")
            mias = [k for k in range(cuantas) if (va + k) % de == i]
            va += cuantas
            if mias:
                t, q = s._taller(n, cerca[n])
                for k in mias:
                    print(f"  {n}, variante {k}:", flush=True)
                    M = s._derrumbar(t, q, k)[0]
                    derrumbe.comprimir(M, (t.baja if k == len(q.GUIONES) else t.der).radios())

    def partir(s, cerca, lejos):
        for n in s.de:
            print(f"  la obra de {n}:", flush=True)
            t, q = s._taller(n, cerca[n])
            t.ed.recorridos()
            t.ed.danar([f[:3] for f in q.FOCOS])
            if hasattr(q, "ajustar"):
                q.ajustar(t.ed)
            if hasattr(q, "alrededor"):
                t.utileria(type(cerca[n]), q.alrededor)
            s._derrumbar(t, q)
            t.lejos(lejos[n], s.marcas.de(lejos[n]))
            cuenta = collections.Counter(p.parte[0] if p.parte else "*" for p in t.ed.piezas)
            print("  piezas por parte:", ", ".join(f"{k} {v}" for k, v in cuenta.most_common()), flush=True)
        sueltas = s.marcas.sin_nombrar(s.propio, {*s.marcas.nombres, *(n for q in s.de.values() for n in getattr(q, "ES", {}))}) if any(getattr(q, "tolera", False) for q in s.de.values()) else []
        if sueltas:
            print("  OJO, funciones propias que ni PARTES ni JUNTAS nombran; si no las llama otra, lo suyo va con «*»:", ", ".join(sueltas), flush=True)
        if s.marcas.sobran():
            print("  OJO, PARTES o JUNTAS que nadie llamó: el modelo cambió y su nombre quedó viejo:", ", ".join(s.marcas.sobran()), flush=True)

    def numerar(s, n, bajo, ob):
        if n in s.talleres:
            t = s.talleres[n]
            t.numerar(ob, t.el if bajo else t.ed)

    def guardar(s, salida):
        for n, t in s.talleres.items():
            q = getattr(s.de[n], "PRENDIDOS", None)
            t.guardar(salida, s.de[n].FOCOS, q() if callable(q) else q)
            if t.caidas and (pathlib.Path(salida) / f"{t.archivo}.glb").exists():      # con todo ya escrito: lo que el derrumbe dejó en el aire termina de caer
                from . import apoyos
                apoyos.corregir(pathlib.Path(salida) / t.archivo)
