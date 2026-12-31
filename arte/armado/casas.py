"""La obra y la caída de muchas cosas chicas que salen de un mismo archivo: las casas de un pueblo y lo que tienen alrededor.

Un edificio grande trae su derrumbe simulado, sus andamios y su tabla (taller.py). Una casa no: son dieciocho por nación y hay decenas de pueblos. Acá todo lo
que hace falta es una sola tabla de piezas para todas, y no se simula nada: cómo cae cada pieza sale de una cuenta. Una casa se viene abajo por partes, y cada
parte es un grupo que se mueve entero: la chimenea se tumba, el techo se hunde por tramos, los hastiales y las paredes se abren alrededor de su pie. Lo que se
suelta de cada parte cae solo, con piezas.caida().

Lo propio de cada nación es un módulo como arte/normandos/casas_obra.py (qué tiene que tener, en la clase Casas). Se usa igual que taller.Obras:

    taller.sacar("pueblo", armar, ..., obras=taller.con_casas("pueblo", casas_obra, casas, ob, O))

Deja NOMBRE_piezas.exr (la tabla, una columna por pieza), NOMBRE_piezas.glb (los lados de adentro, un nodo por casa) y NOMBRE_piezas.json (cuánto tarda cada una
y dónde levanta polvo). Las mueve el mismo sombreador que a los edificios, y del lado del juego las lleva guiones/casa3d.gd. x al este, y al norte, z arriba, en
casilleros desde el centro de cada casa. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import collections
import json
import math
import pathlib
import random
import sys

import numpy as np
from mathutils import Vector

from . import piezas
from .guardar import guardar_exr
from .piezas import ADORNO, ARRIMA, CRECE, FALDON, G, PARED, PIEDRA, PLANTA, POSTE, TECHO, VIGA

V = Vector
ARRIBA = V((0, 0, 1))
LADOS = {"e": V((1, 0, 0)), "n": V((0, 1, 0)), "o": V((-1, 0, 0)), "s": V((0, -1, 0))}
MECHON = .08          # un manojo de paja suelto, o una astilla, más chico que esto va con la pieza que tiene al lado
BARRO = (1.30, 1.02, .70)
COLUMNAS = 16384      # lo más ancha que puede ser una textura


class Casa(piezas.Edificio):
    """Las piezas de una casa. No se corta ninguna cara: así, mientras se mueve se dibuja la misma malla que quieta y nada más."""

    def _partir_paneles(s, minimo=0):
        s.origen = [(k, -1, -1) for k in range(len(s.m.T))]

    def _separar(s):
        super()._separar()
        m = s.m
        for p in s.piezas:
            Q = [m.P[i] for t in p.tris for i in m.T[t]]
            p.lo, p.hi = V([min(q[e] for q in Q) for e in range(3)]), V([max(q[e] for q in Q) for e in range(3)])
            p.c = (p.lo + p.hi) / 2
        chicas = [p for p in s.piezas if not p.junta and p.mat not in ("hueco", "planta") and max(p.tam) < MECHON and len(p.tris) < 12]
        grandes = collections.defaultdict(list)
        for p in s.piezas:
            if p not in chicas and not p.junta:
                grandes[p.parte, p.mat].append(p)
        fuera = set()
        for p in chicas:
            de = grandes[p.parte, p.mat]
            if de:
                q = min(de, key=lambda q: sum(max(q.lo[e] - p.c[e], p.c[e] - q.hi[e], 0) ** 2 for e in range(3)) + .01 * (q.c - p.c).length)
                q.tris += p.tris
                fuera.add(id(p))
        s.piezas = [p for p in s.piezas if id(p) not in fuera]

    def ordenar(s, plan, piso=.22, salto=.0012):
        """Como en un edificio, pero de abajo para arriba antes que por oficio: el piso de arriba no espera a que se paren todos los postes. Los dos
        lados de un techo suben a la vez."""
        grupos = collections.defaultdict(list)
        for p in s.piezas:
            k = p.parte[0] if p.parte and p.parte[0] in plan else "*"
            t = plan[k]
            for rangos, tramo in (t[2].items() if len(t) > 2 else ()):
                if p.rango in (rangos if isinstance(rangos, tuple) else (rangos,)):
                    grupos[tramo].append(p)
                    break
            else:
                grupos[tuple(t[:2])].append(p)
        for (a, b), ps in grupos.items():
            cen = sum((p.c for p in ps), V((0, 0, 0))) / len(ps)
            ang = lambda p: math.atan2(p.c.y - cen.y, p.c.x - cen.x)
            ps.sort(key=lambda p: (math.floor(p.c.z / .07), ang(p)) if p.rango == TECHO else (math.floor(p.lo.z / piso), p.rango, math.floor(p.lo.z / .09), ang(p)))
            peso = [max(.02, p.area) ** .5 for p in ps]
            tot, va = sum(peso), 0.0
            for p, w in zip(ps, peso):
                p.turno = a + (b - a) * va / tot
                va += w
        s.apoyar(salto)
        # el plan es el mismo para todas, y a una de piedra le quedan tramos sin nada que poner: se emparejan, sin cambiar el orden
        ps = sorted((p for p in s.piezas if p.mat != "hueco"), key=lambda p: p.turno)
        peso = np.cumsum([max(.02, p.area) ** .5 for p in ps])
        eran = np.array([p.turno for p in ps])
        son = eran[0] + (eran[-1] - eran[0]) * (.30 * (eran - eran[0]) / max(eran[-1] - eran[0], 1e-6) + .70 * (peso - peso[0]) / max(peso[-1] - peso[0], 1e-6))
        for p in s.piezas:
            p.turno = float(np.interp(p.turno, eran, son))
        techo = max((p.turno for p in s.piezas if p.rango == TECHO), default=0)
        for p in s.piezas:          # la oscuridad de adentro, con la casa ya techada: desde arriba se vería un pozo negro
            if p.mat == "hueco":
                p.turno = max(p.turno, techo)
        for p in s.piezas:          # al sombreador, lo que está en cero ya está puesto
            p.turno = min(max(p.turno, .004), .985)


def _grupo(ps, r, t, seg, centro, giro, corre, sube, flojo=.03, tarde=.05):
    """Un pedazo de casa que cae entero: todas sus piezas giran alrededor del mismo punto. flojo = cuánto se desarma al llegar."""
    for p in ps:
        g = giro + V([r.uniform(-1, 1) for _ in range(3)]) * flojo * 1.6
        c = corre + V((r.uniform(-1, 1) * flojo, r.uniform(-1, 1) * flojo, r.uniform(0, 1) * flojo * .6))
        p.cae = dict(corre=c, giro=g, seg=seg * r.uniform(1.0, 1.06), espera=max(0.0, t + r.uniform(0, 1) * tarde), centro=centro, sube=sube, alto=.05)


def _golpe(ps, t, donde, fuerza=None):
    area = sum(p.area for p in ps)
    mat = collections.Counter()
    for p in ps:
        mat[{"revoque": "piedra", "hueco": "madera", "planta": "tierra"}.get(p.mat, p.mat)] += p.area
    return [round(t, 3), *(round(e, 3) for e in piezas.godot(donde)), round(fuerza or min(.85, .30 + .55 * min(1, area / .45)), 2), mat.most_common(1)[0][0]]


def _suelta(ed, p, r, t, c0):
    f = p.n if p.n.length > .5 and abs(p.n.z) < .95 else p.c - c0
    piezas.caida(p, np.array([tuple(ed.m.P[i]) for i in p.ids]), r, (f.x, f.y))
    c = p.cae
    c["corre"].x, c["corre"].y = c["corre"].x * .55, c["corre"].y * .55      # al lado hay otra casa
    c["espera"] = max(0.0, t)


def derribar(ed, datos, sem):
    """Cómo se viene abajo una casa abandonada, de arriba para abajo. Deja p.cae en cada pieza y devuelve los golpes: [segundo, x, y, z, fuerza, material]."""
    r = random.Random(sem)
    golpes = []
    muros = [p for p in ed.piezas if p.parte and p.parte[0] in datos.PAREDES and not p.junta]
    c0 = V([(min(p.lo[e] for p in muros) + max(p.hi[e] for p in muros)) / 2 for e in (0, 1)] + [0])
    hw, hd = ((max(p.hi[e] for p in muros) - min(p.lo[e] for p in muros)) / 2 for e in (0, 1))
    # los pisos: a qué altura arranca cada llamada que hace paredes
    ini = {}
    for p in muros:
        ini[p.parte] = min(ini.get(p.parte, 9), p.lo.z)
    pisos = []
    for z in sorted(ini.values()):
        if not pisos or z > pisos[-1] + .16:
            pisos.append(z)
    pisos[0] = 0.0
    de = collections.defaultdict(list)
    for p in ed.piezas:
        nombre = p.parte[0] if p.parte else ""
        x, y = (p.c.x - c0.x) / hw, (p.c.y - c0.y) / hd
        lado = ("e" if x > 0 else "o") if abs(x) > abs(y) else ("n" if y > 0 else "s")
        if p.rango == PLANTA or p.mat == "tierra":
            de["planta"].append(p)
        elif nombre in datos.CHIMENEAS:
            de["chimenea", p.parte[1]].append(p)
        elif nombre in datos.TECHOS:
            if p.n.length > .5 and abs(p.n.z) < .97 and max(abs(p.n.x), abs(p.n.y)) > .2:
                q = ("e" if p.n.x > 0 else "o") if abs(p.n.x) >= abs(p.n.y) else ("n" if p.n.y > 0 else "s")
            else:
                q = ("e" if x > .12 else "o" if x < -.12 else "c")
            de["techo", p.parte, q, "" if q in "ns" else "s" if y < 0 else "n"].append(p)
        elif nombre in datos.PAREDES or nombre in datos.PISOS:
            k = max(k for k, z in enumerate(pisos) if z <= max(p.lo.z, 0) + .06)
            de["pared", k, lado].append(p)
        elif nombre in datos.ZOCALOS:
            de["zocalo"].append(p)
        else:
            de["suelto"].append(p)
    media = lambda ps: sum((p.c * p.area for p in ps), V((0, 0, 0))) / max(sum(p.area for p in ps), 1e-9)

    # la chimenea es lo primero que cede: se tumba para atrás o para un costado, sobre el techo
    for (_, q), ps in sorted((k, v) for k, v in de.items() if k[0] == "chimenea"):
        base = min(p.lo.z for p in ps)
        c = media(ps)
        fuera = V((c.x - c0.x, c.y - c0.y, 0))
        fuera = (fuera.normalized() if fuera.length > .05 else V((0, 1, 0))) + V((r.uniform(-.5, .5), r.uniform(-.2, .5), 0))
        fuera.normalize()
        seg = .55 + math.sqrt(2 * base / G) * .7
        _grupo(ps, r, .10, seg, V((c.x, c.y, base)), ARRIBA.cross(fuera) * r.uniform(1.7, 2.1), V((fuera.x * .22, fuera.y * .22, .12 - base)), -1.0, .05, .04)
        for p in ps:                    # y las piedras de arriba se le caen
            if max(p.tam) < .12 and r.random() < .6:
                _suelta(ed, p, r, .15 + r.random() * .45, c0)
        golpes.append(_golpe(ps, .10 + seg, V((c.x, c.y, .1)) + fuera * .4))
    # el techo se hunde por tramos, y queda acostado
    tramos = sorted((k for k in de if k[0] == "techo"), key=lambda k: (k[1], k[2], k[3]))
    r.shuffle(tramos)
    t = .42
    for k in tramos:
        ps = de[k]
        c = media(ps)
        con = [p for p in ps if p.n.length > .5 and p.n.z > .1]
        n = sum((p.n * p.area for p in con), V((0, 0, 0)))
        n = n.normalized() if n.length > 0 else ARRIBA
        a = V((r.uniform(-.26, .26), r.uniform(-.26, .26), 1)).normalized()
        q = n.rotation_difference(a)
        eje, ang = q.to_axis_angle()
        fin = V((c0.x + (c.x - c0.x) * r.uniform(.85, 1.05), c0.y + (c.y - c0.y) * r.uniform(.9, 1.1), r.uniform(.07, .19)))
        seg = math.sqrt(2 * max(c.z - fin.z, .05) / G)
        _grupo(ps, r, t, seg, c, V(eje) * ang, fin - c, .02, .055, .08)
        for p in ps:                    # lo que se desprende antes de que ceda
            if r.random() < .16:
                _suelta(ed, p, r, r.uniform(0, t + seg * .5), c0)
        golpes += [_golpe(ps, t + seg + .03 * e, fin + V((r.uniform(-.25, .25), r.uniform(-.25, .25), 0))) for e in range(2)]
        t += r.uniform(.10, .20)
    # las paredes se abren, las de arriba primero: cada una gira sobre su pie
    paredes = sorted((k for k in de if k[0] == "pared"), key=lambda k: (-k[1], "seon".index(k[2])))
    t = max(.75, t - .25)
    antes = None
    for k in paredes:
        ps = de[k]
        fuera = LADOS[k[2]]
        z0 = pisos[k[1]]
        if antes not in (None, k[1]):
            t += .10
        antes = k[1]
        costado = V((fuera.y, fuera.x, 0))
        # cada pared se parte de arriba abajo en dos, y cada mitad cae cuando le toca y para donde le parece: enteras parecen los lados de una caja de cartón
        corte = c0.dot(costado) + r.uniform(-.16, .16)
        for q, mitad in enumerate(([p for p in ps if p.c.dot(costado) < corte], [p for p in ps if p.c.dot(costado) >= corte])):
            if not mitad:
                continue
            alto = max(p.hi.z for p in mitad) - z0
            adentro = r.random() < (.45 if k[1] == 0 else .65)      # no todas para afuera: al lado vive gente
            pie = V((c0.x + fuera.x * hw, c0.y + fuera.y * hd, z0)) + costado * (media(mitad) - c0).dot(costado)
            hacia = (fuera * (-1 if adentro else 1) + costado * r.uniform(-.35, .35)).normalized()
            seg = max(.35 + .60 * math.sqrt(alto), math.sqrt(2 * z0 / G) + .25)
            monton = .02 + (.10 if adentro else .02) + .03 * k[1]
            t1 = t + q * r.uniform(.08, .30)
            lat = hacia * r.uniform(-.02, .05) + costado * r.uniform(-.04, .04)
            _grupo(mitad, r, t1, seg, pie, ARRIBA.cross(hacia) * (r.uniform(1.28, 1.50) if adentro else r.uniform(1.42, 1.56)), V((lat.x, lat.y, monton - z0)), -1.0, .05, .05)
            for p in mitad:             # el barro se desprende del entramado mientras cae, y algún palo también
                if r.random() < (.55 if p.mat == "revoque" else .6 if p.junta else .30):
                    _suelta(ed, p, r, t1 + r.uniform(.05, seg * .85), c0)
            for e in (.3, .8):          # el polvo, a lo largo de donde pega
                golpes.append(_golpe(mitad, t1 + seg * (.86 + .14 * e), V((pie.x, pie.y, .06)) + hacia * alto * e))
        t += r.uniform(.12, .20)
    for p in de["zocalo"]:              # el zócalo queda: apenas se corre
        p.cae = dict(corre=V((r.uniform(-.03, .03), r.uniform(-.03, .03), -r.uniform(0, .02))), giro=V([r.uniform(-.12, .12) for _ in range(3)]), seg=.25, espera=1.0 + r.random(), centro=p.c.copy(), sube=.05, alto=.08)
    alto = max(p.hi.z for p in ed.piezas)
    for p in de["suelto"] + de["planta"]:
        _suelta(ed, p, r, .2 + 1.1 * r.random() if p.lo.z < .3 else 1.2 * (1 - p.lo.z / alto) + .3 * r.random(), c0)
    return sorted(golpes)


def desbaratar(ed, sem):
    """Lo que no es una casa (un pozo, una huerta, un carro): cada pieza cae sola, las de arriba primero."""
    r = random.Random(sem)
    alto = max(p.hi.z for p in ed.piezas)
    c0 = V((0, 0, 0))
    for p in ed.piezas:
        _suelta(ed, p, r, .3 + .9 * (1 - p.hi.z / max(alto, .1)) + .5 * r.random(), c0)
    grandes = sorted((p for p in ed.piezas if p.mat not in ("planta", "tierra", "hueco") and p.lo.z > .1), key=lambda p: -p.area)[:4]
    return sorted(_golpe([p], p.cae["espera"] + p.cae["seg"], V((p.c.x, p.c.y, .05)), .3) for p in grandes)


class Casas:
    """datos es un módulo con:
        PARTES, JUNTAS    las funciones del modelo que hacen cada parte, y las que hacen un objeto entero (una puerta, un barril)
        PLAN              {parte: (desde, hasta, {rangos: (desde, hasta)})}: qué tramo de la obra lleva cada una, como en un edificio. "*" es lo demás
        TECHOS, CHIMENEAS, PAREDES, PISOS, ZOCALOS     cuáles de esas partes son cada cosa: de ahí salen los pedazos en que se cae
        SEGUNDOS          lo que tarda en levantarse una casa nueva: (de base, por cada casillero de alto)
        TROZO             el tamaño de los pedazos de una pared o de un techo de paja
        GRUESO            {parte: el espesor de una pared, que se ve cuando se cae}. "*" es lo demás
        CASAS             los nodos que son una casa; lo demás se arma y se cae pieza por pieza
        ajustar(n, ed)    si está, para retocar piezas ya con su turno, de dónde vienen y cómo caen
    modulos = dónde están esas funciones."""

    def __init__(s, nombre, datos, modulos, **atlas):
        s.nombre, s.datos, s.atlas = nombre, datos, atlas
        s.marcas = piezas.Marcas(*modulos, partes=datos.PARTES, juntas=datos.JUNTAS)
        s.cerca, s.lejos, s.golpes, s.filas = {}, {}, {}, []

    def llamarse(s, _):
        pass

    def juntar(s, nodos):
        return nodos

    def simular(s, *_):
        raise SystemExit("las casas no se simulan: cómo cae cada pieza es una cuenta (arte/armado/casas.py)")

    def partir(s, cerca, lejos):
        d = s.datos
        for i, n in enumerate(cerca):
            ed = s.cerca[n] = Casa(cerca[n], s.marcas.de(cerca[n]), trozo=d.TROZO, grueso=d.GRUESO, como=getattr(d, "COMO", None), **s.atlas)
            ed.contactos()
            ed.ordenar(d.PLAN)
            ed.recorridos()
            for p in ed.piezas:
                p.cuerpo = -1                      # ninguna tiene un derrumbe simulado
                if p.junta and p.rango == ADORNO and p.lo.z < .5 and p.n.length > .5:
                    p.modo, p.dura, p.desde = ARRIMA, .55, V((p.n.x, p.n.y, 0)) * .10 + ARRIBA * .04
                elif p.mat == "planta":
                    p.modo = CRECE
            s.golpes[n] = derribar(ed, d, 100 + i) if n in d.CASAS else desbaratar(ed, 100 + i)
            if hasattr(d, "ajustar"):
                d.ajustar(n, ed)
            el = s.lejos[n] = Casa(lejos[n], s.marcas.de(lejos[n]), trozo=d.TROZO, como=getattr(d, "COMO", None), **s.atlas)
            cual = el.parecidas(ed)
            for p in ed.piezas:
                p.fila = len(s.filas)
                s.filas.append(p)
            for p, k in zip(el.piezas, cual):      # la de lejos usa la fila de la de cerca: una sola tabla para las dos
                p.fila = ed.piezas[k].fila
        if s.marcas.sobran():
            print("  OJO, PARTES o JUNTAS que nadie llamó: el modelo cambió y su nombre quedó viejo:", ", ".join(s.marcas.sobran()), flush=True)

    def numerar(s, n, bajo, ob):
        ed = (s.lejos if bajo else s.cerca)[n]
        piezas.numerar(ob, ed.quieta, ed.de_quieta, ed.piezas)

    def guardar(s, salida, material="normando"):
        import malla as mm
        d = s.datos
        antes = [p.fila for p in s.filas]
        tabla = piezas.tabla([s.filas])
        assert antes == [p.fila for p in s.filas] and len(antes) <= COLUMNAS, f"{len(antes)} piezas: no entran en una textura"
        guardar_exr(salida / f"{s.nombre}_piezas.exr", tabla)
        mm.limpiar()
        cuenta = {}
        for n, ed in s.cerca.items():
            # el revés de la paja no se ve ni en el aire ni en el piso; y el de un entablado de una sola lámina ya se dibuja: el material es de los dos lados
            todas, ed.piezas = ed.piezas, [p for p in ed.piezas if p.mat != "teja" and not (p.mat == "madera" and p.n.length > .5 and len(p.tris) > 4)]
            m = ed.por_dentro()
            ed.piezas = todas
            for i, k in enumerate(ed.de_dentro):
                if todas[k].mat == "revoque":           # adentro de la cal hay barro con paja
                    m.C[i] = tuple(q * w for q, w in zip(m.C[i], BARRO))
            cuenta[n] = len(m.T)
            if m.T:
                ob = m.objeto(n, material)
                piezas.numerar(ob, m, ed.de_dentro, todas)
        mm.exportar(salida / f"{s.nombre}_piezas.glb")
        j = {"placa": {"tabla": tabla.shape[0] * tabla.shape[1] * 8}, "piezas": {}}
        for n, ed in s.cerca.items():
            alto = max((p.hi.z for p in ed.piezas if p.mat != "planta"), default=0) or max(p.hi.z for p in ed.piezas)      # un banano es todo de planta
            q = {"segundos": round(d.SEGUNDOS[0] + d.SEGUNDOS[1] * alto, 2) if n in d.CASAS else round(1.2 + 1.2 * alto, 2),
                 "obra": s._golpes_de_obra(ed), "cae": s.golpes[n], "dura": round(max(p.cae["espera"] + p.cae["seg"] for p in ed.piezas if p.cae) + .3, 2)}
            asta = max((p for p in ed.piezas), key=lambda p: p.largo) if n in getattr(d, "ASTAS", ()) else None
            if asta:                                # lo que va agarrado de ella: la bandera
                c = asta.cae
                q["asta"] = {"turno": round(asta.turno, 4), "centro": [round(e, 4) for e in piezas.godot(c["centro"])], "corre": [round(e, 4) for e in piezas.godot(c["corre"])],
                             "giro": [round(e, 4) for e in piezas.godot(c["giro"])], "seg": round(c["seg"], 3), "espera": round(c["espera"], 3)}
            j["piezas"][n] = q
        (salida / f"{s.nombre}_piezas.json").write_text(json.dumps(j, separators=(",", ":"), ensure_ascii=False))
        print(f"  {s.nombre}, piezas: {len(s.filas)} en la tabla, " + ", ".join(f"{n} {len(ed.piezas)}/{len(s.lejos[n].piezas)}/{cuenta[n]}" for n, ed in s.cerca.items()), "(de cerca / de lejos / triángulos de adentro)", flush=True)
        for f in sorted(salida.glob(f"{s.nombre}_piezas*")):
            if f.suffix not in (".import", ".tres"):
                print(f"  {f.name}: {f.stat().st_size / 1e6:.2f} MB")
        print(f"  {s.nombre}, en la placa: {j['placa']['tabla'] / 2 ** 20:.2f} MB; {sum(cuenta.values())} triángulos de adentro", flush=True)

    @staticmethod
    def _golpes_de_obra(ed, cuantos=26):
        """Las piezas que levantan polvo al asentarse: las más grandes, repartidas. [turno, x, y, z, fuerza, material, segundos hasta que pega]"""
        ps = sorted((p for p in ed.piezas if p.mat not in ("hueco", "planta", "tierra") and p.area > .008), key=lambda p: p.turno)
        r = []
        for i in range(cuantos):
            tanda = ps[len(ps) * i // cuantos:len(ps) * (i + 1) // cuantos]
            if tanda:
                p = max(tanda, key=lambda p: p.area)
                mat = {"revoque": "piedra"}.get(p.mat, p.mat)
                f = min(.8, (p.area / .16) ** .5 * {"piedra": 1.0, "madera": .8, "teja": .55}.get(mat, .5))
                r.append([round(p.turno, 4), *(round(e, 3) for e in piezas.godot((p.c.x, p.c.y, max(p.lo.z, .02)))), round(f, 2), mat, round(p.dura * .6, 2)])
        return sorted(r)
