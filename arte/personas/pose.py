"""Las poses de las personas realistas, en numpy: de una pose descrita con intención (dónde va el pie, dónde el escudo, hacia dónde
apunta la hoja) a la matriz de cada hueso. Cinemática inversa de dos huesos para brazos y piernas.

Todo en ejes del soldado: mira a -Y, su derecha es -X. Cada hueso se guarda como D = (R, h): el giro
respecto de la pose de modelado y la posición de su cabeza.
Sale de arte/normandos/soldado/pose.py, con el esqueleto de esqueleto.py y además dedos, capa y pelo. No lo importa: aquél se va con la gente vieja.
7k-moderno. GPL-3.0-or-later.
"""
import numpy as np
import esqueleto as E
from esqueleto import unidad

CAB = {n: np.array(a, float) for n, (a, b, p) in E.HUESOS.items()}
COLA = {n: np.array(b, float) for n, (a, b, p) in E.HUESOS.items()}
PADRE = {n: p for n, (a, b, p) in E.HUESOS.items()}
X, Y, Z = np.eye(3)


def giro(eje, grados):
    e = unidad(np.asarray(eje, float))
    a = np.radians(grados)
    K = np.array([[0, -e[2], e[1]], [e[2], 0, -e[0]], [-e[1], e[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def cuerpo_rot(inclina=0, tuerce=0, ladea=0):
    """inclina > 0: hacia adelante. tuerce > 0: gira hacia su izquierda. ladea > 0: se vuelca a su izquierda."""
    return giro(Z, tuerce) @ giro(X, inclina) @ giro(Y, ladea)


def cuadro(d, h):
    """Base ortonormal con primer eje d y segundo h."""
    d = unidad(d)
    h = unidad(h - d * np.dot(h, d))
    return np.stack([d, h, np.cross(d, h)], 1)


def mezcla_rot(A, B, t):
    """Interpola entre dos giros por el camino corto."""
    R = A.T @ B
    c = np.clip((np.trace(R) - 1) / 2, -1, 1)
    ang = np.arccos(c)
    if ang < 1e-5:
        return A
    eje = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    if np.linalg.norm(eje) < 1e-6:
        return A if t < .5 else B
    return A @ giro(eje, np.degrees(ang) * t)


def dos_huesos(origen, destino, l1, l2, polo):
    """Direcciones de los dos huesos y eje de la bisagra. polo: hacia dónde apunta el codo o la rodilla."""
    v = destino - origen
    d = np.linalg.norm(v)
    d = np.clip(d, abs(l1 - l2) * 1.02, (l1 + l2) * .9985)
    v = unidad(v)
    p = unidad(polo - v * np.dot(polo, v))
    c = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    s = np.sqrt(max(0, 1 - c * c))
    d1 = v * c + p * s
    d2 = unidad(v * d - d1 * l1)
    return d1, d2, np.cross(p, v)          # la bisagra lleva d1 hacia d2 girando en sentido p -> v


# datos de reposo de las extremidades
_REP = {}
for _l, _sx in (("d", -1), ("i", 1)):
    d1, d2 = unidad(CAB[f"antebrazo_{_l}"] - CAB[f"brazo_{_l}"]), unidad(CAB[f"mano_{_l}"] - CAB[f"antebrazo_{_l}"])
    v = unidad(d1 + d2)
    p = unidad(Y - v * np.dot(Y, v))       # el codo apunta atrás
    _REP[f"brazo_{_l}"] = (d1, d2, np.cross(p, v), np.linalg.norm(CAB[f"antebrazo_{_l}"] - CAB[f"brazo_{_l}"]),
                           np.linalg.norm(CAB[f"mano_{_l}"] - CAB[f"antebrazo_{_l}"]))
    d1, d2 = unidad(CAB[f"pierna_{_l}"] - CAB[f"muslo_{_l}"]), unidad(CAB[f"pie_{_l}"] - CAB[f"pierna_{_l}"])
    v = unidad(d1 + d2)
    p = unidad(-Y - v * np.dot(-Y, v))     # la rodilla apunta adelante
    _REP[f"muslo_{_l}"] = (d1, d2, np.cross(p, v), np.linalg.norm(CAB[f"pierna_{_l}"] - CAB[f"muslo_{_l}"]),
                           np.linalg.norm(CAB[f"pie_{_l}"] - CAB[f"pierna_{_l}"]))
    _REP[f"mano_{_l}"] = (E.DIR_MANO * [-_sx, 1, 1], E.EJE_MANGO * [-_sx, 1, 1])
MANGO = {"d": E.MANGO - E.MUNECA, "i": (E.MANGO - E.MUNECA) * [-1, 1, 1]}
_PALMA = {"d": E.PALMA, "i": E.PALMA * [-1, 1, 1]}
_DIR = {l: _REP[f"mano_{l}"][0] for l in "di"}
_ANGULO = {n: np.degrees(np.arctan2(*f)) for n, f in (("pit", (-(COLA["muslo_d"] - CAB["muslo_d"])[1], -(COLA["muslo_d"] - CAB["muslo_d"])[2])), ("lat", ((COLA["muslo_d"] - CAB["muslo_d"])[0], -(COLA["muslo_d"] - CAB["muslo_d"])[2])))}


# el tronco vestido, para que los brazos no le pasen por adentro: a cada altura, medio ancho y medio fondo de la túnica o la cota ceñidas, y dónde está el centro
_TRONCO = np.array([(.40, .150, .084), (.50, .118, .080), (.60, .103, .072), (.66, .104, .072), (.72, .106, .072), (.77, .100, .066), (.82, .070, .050)])
_CENTRO_Y = -.020
_GRADOS = np.arange(-150, 151, 6.0)
SUELTA = .33                                                    # una mano que no agarra nada: con más, parece que tuviera un palo
_BRAZO_GRUESO = .026                                            # del eje del antebrazo a la manga


class Pose:
    def __init__(self):
        self.R, self.h, self.esc = {}, {}, {}
        self.R["raiz"], self.h["raiz"] = np.eye(3), np.zeros(3)
        self.cierra = {}               # l -> cuánto cierra la mano: 0 estirada, SUELTA colgando, 1 en puño

    # --- jerarquía
    def hijo(self, n, R_rel=None, R_abs=None):
        p = PADRE[n]
        self.h[n] = self.h[p] + self.R[p] @ (CAB[n] - CAB[p])
        self.R[n] = R_abs if R_abs is not None else self.R[p] @ (np.eye(3) if R_rel is None else R_rel)

    def punto(self, hueso, p):
        """Dónde queda un punto de la pose de modelado al moverse con ese hueso."""
        return self.h[hueso] + self.R[hueso] @ (np.asarray(p, float) - CAB[hueso])

    # --- tronco
    def tronco(self, pos=(0, 0, 0), cadera=(0, 0, 0), columna=(0, 0, 0), pecho=(0, 0, 0), cabeza=(0, 0, 0), mirada=.75):
        """cabeza: hacia dónde mira en el mundo; mirada: cuánto compensa al tronco."""
        self.h["cadera"] = CAB["cadera"] + np.asarray(pos, float)
        self.R["cadera"] = cuerpo_rot(*cadera)
        self.hijo("columna", cuerpo_rot(*columna))
        self.hijo("pecho", cuerpo_rot(*pecho))
        obj = cuerpo_rot(*cabeza)
        self.hijo("cuello", R_abs=mezcla_rot(self.R["pecho"], obj, mirada * .45))
        self.hijo("cabeza", R_abs=mezcla_rot(self.R["pecho"], obj, mirada))
        for l in "di":
            self.hijo(f"clavicula_{l}")

    def hombro(self, l, sube=0, adelanta=0):
        s = -1 if l == "d" else 1
        self.R[f"clavicula_{l}"] = self.R["pecho"] @ giro(Y, -s * sube) @ giro(Z, -s * adelanta)

    # --- brazos
    def brazo(self, l, muneca, codo, hoja=None, palma=None, quiebre=0.0, seguir=.5, nudillos=None):
        """muneca: destino en el mundo; codo: hacia dónde apunta el codo.
        hoja: dirección del eje empuñado (sale por el pulgar). Si falta, palma dice hacia dónde mira la palma.
        nudillos: hacia dónde van, si no siguen al antebrazo; hace falta cuando lo que lleva apunta casi para donde apunta el antebrazo: ahí la mano pegaba media vuelta."""
        b, a, m = f"brazo_{l}", f"antebrazo_{l}", f"mano_{l}"
        self.hijo(b)
        r1, r2, rh, l1, l2 = _REP[b]
        muneca = self._afuera(np.asarray(muneca, float))
        d1, d2, h = dos_huesos(self.h[b], muneca, l1, l2, self._codo_libre(self.h[b], muneca, l1, l2, np.asarray(codo, float)))
        self.R[b] = cuadro(d1, h) @ cuadro(r1, rh).T
        Ra = cuadro(d2, h) @ cuadro(r2, rh).T
        self.h[a] = self.h[b] + self.R[b] @ (CAB[a] - CAB[b])
        self.h[m] = self.h[a] + Ra @ (CAB[m] - CAB[a])
        rd, rs = _REP[m]
        natural = Ra
        if hoja is not None:
            s = unidad(np.asarray(hoja, float))
            d = self._nudillos(l, d2 if nudillos is None else np.asarray(nudillos, float), s, natural @ rd)
            Rm = np.stack([d, s, np.cross(d, s)], 1) @ np.stack([rd, rs, np.cross(rd, rs)], 1).T
        elif palma is not None:
            sg = 1 if l == "d" else -1
            pr = np.cross(rs, rd) * sg
            Rm = cuadro(d2, np.asarray(palma, float)) @ cuadro(rd, pr).T
        else:
            Rm = natural
        # el antebrazo acompaña el giro de la muñeca alrededor de su propio eje (pronación)
        rel = Rm @ natural.T
        eje = d2
        v = np.array([rel[2, 1] - rel[1, 2], rel[0, 2] - rel[2, 0], rel[1, 0] - rel[0, 1]])
        w = np.sqrt(max(0, 1 + np.trace(rel))) / 2
        q = np.array([w, *(v / (4 * w) if w > 1e-3 else unidad(v) if np.linalg.norm(v) > 1e-6 else eje)])
        ang = np.degrees(2 * np.arctan2(np.dot(q[1:], eje), q[0]))
        self.R[a] = giro(eje, self._pronar(l, ang, seguir)) @ Ra
        self.R[m] = Rm if not quiebre else Rm @ giro(rs, quiebre)
        self.cierra[l] = SUELTA

    def _nudillos(self, l, antebrazo, s, natural):
        """Hacia dónde van los nudillos de la mano que empuña algo que apunta a s: siguen al antebrazo."""
        d = antebrazo - s * np.dot(antebrazo, s)
        return unidad(natural - s * np.dot(natural, s) if np.linalg.norm(d) < .15 else d)

    def _pronar(self, l, ang, seguir):
        """Cuánto gira el antebrazo sobre sí mismo, si la mano gira ang."""
        medio = 50 if l == "d" else -75                          # la palma gira más para un lado que para el otro: si se cuenta de -180 a 180, en medio de un golpe el antebrazo pega media vuelta
        ang = self.gira = (ang - medio + 180) % 360 - 180 + medio
        return ang * seguir * float(suave(180, 140, abs(ang - medio)))      # y donde la cuenta vuelve a empezar, no acompaña

    def _hondo(self, q, grueso):
        """Cuánto se mete cada punto en el tronco vestido: 0 en la ropa, 1 en el eje; negativo, afuera. Devuelve también hacia dónde está la salida."""
        q = np.atleast_2d(q)
        r = []
        for n, k in (("pecho", 1), ("cadera", -1)):             # arriba de la cintura manda el pecho, y abajo la cadera
            p = (q - self.h[n]) @ self.R[n] + CAB[n]
            m = np.stack([np.interp(p[:, 2], _TRONCO[:, 0], _TRONCO[:, i], left=.01, right=.01) + grueso for i in (1, 2)], 1)
            c = (p[:, :2] - [0, _CENTRO_Y]) / m
            ro = np.linalg.norm(c, axis=1)
            afuera = np.pad(c / np.maximum(ro, 1e-6)[:, None] * m - (p[:, :2] - [0, _CENTRO_Y]), ((0, 0), (0, 1))) @ self.R[n].T
            r.append((1 - ro, afuera, suave(-.03, .03, k * (p[:, 2] - .60))))
        w = r[0][2] / np.maximum(r[0][2] + r[1][2], 1e-6)
        return r[0][0] * w + r[1][0] * (1 - w), r[0][1] * w[:, None] + r[1][1] * (1 - w)[:, None]

    def _afuera(self, p):
        """La muñeca nunca queda adentro del tronco: si se lo piden, se apoya en la ropa."""
        if "pecho" not in self.R:
            return p
        q = p + unidad(p - self.h["pecho"] - self.R["pecho"] @ np.array([np.sign((p - self.h["pecho"]) @ self.R["pecho"][:, 0]) * .11, 0, .14])) * .055      # y la mano, que sigue más abajo
        h, sale = self._hondo(np.stack([p, q]), .016)
        k = suave(-.02, .06, h)
        i = int(np.argmax(np.linalg.norm(sale, axis=1) * k))
        return p + sale[i] * k[i]

    def _codo_libre(self, a, m, l1, l2, codo):
        """De todos los codos posibles (giran alrededor de la recta del hombro a la muñeca), el más parecido al pedido que no atraviesa el tronco."""
        eje, codo = unidad(m - a), np.asarray(codo, float)
        g = np.radians(_GRADOS)[:, None]
        p = unidad(codo - eje * np.dot(codo, eje))
        p = p * np.cos(g) + np.cross(eje, p) * np.sin(g)         # los codos, todos juntos: la misma cuenta que dos_huesos
        d = np.clip(np.linalg.norm(m - a), abs(l1 - l2) * 1.02, (l1 + l2) * .9985)
        x = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
        c = a + (eje * x + p * np.sqrt(max(0, 1 - x * x))) * l1
        q1 = a + (c[:, None] - a) * np.linspace(.62, 1, 5)[:, None]
        q2 = c[:, None] + (a + eje * d - c)[:, None] * np.linspace(.1, .9, 6)[:, None]
        h = np.concatenate([self._hondo(q1.reshape(-1, 3), _BRAZO_GRUESO * .7)[0].reshape(-1, 5), self._hondo(q2.reshape(-1, 3), _BRAZO_GRUESO)[0].reshape(-1, 6)], 1)
        costo = (np.clip(h + .02, 0, None) ** 2).sum(1) * 60 + (_GRADOS / 100) ** 2
        i = int(np.argmin(costo))
        if 0 < i < len(_GRADOS) - 1:                              # el fondo de la parábola: así el codo no salta de a seis grados
            x, y, z = costo[i - 1:i + 2]
            g = _GRADOS[i] + 6.0 * .5 * (x - z) / max(x - 2 * y + z, 1e-9)
        else:
            g = _GRADOS[i]
        self.corre = g                                           # cuánto lo corrió, para revisar
        return giro(eje, g) @ codo

    def brazo_mango(self, l, punto, codo, hoja, **k):
        """Como brazo, pero el destino es el centro de lo que empuña: se corrige la muñeca hasta que coincide."""
        punto = np.asarray(punto, float)
        self.hijo(f"brazo_{l}")
        mun = punto - .05 * unidad(punto - self.h[f"brazo_{l}"])
        for _ in range(6):
            self.brazo(l, mun, codo, hoja=hoja, **k)
            mun = mun + (punto - self.mango(l)) * .9
        self.brazo(l, mun, codo, hoja=hoja, **k)
        self.cierra[l] = 1.0

    def mango(self, l):
        """Centro de lo que empuña la mano."""
        return self.h[f"mano_{l}"] + self.R[f"mano_{l}"] @ MANGO[l]

    # --- piernas
    def pierna(self, l, pie, alza=0.0, giro_pie=0.0, rodilla=None, punta=None, lado=0.0):
        """pie: dónde estaría el tobillo proyectado al suelo (x, y, altura de la suela).
        alza > 0: talón arriba, pivotea en la base de los dedos; < 0: punta arriba, pivotea en el talón."""
        s = -1 if l == "d" else 1
        mu, pi, fo, pu = f"muslo_{l}", f"pierna_{l}", f"pie_{l}", f"punta_{l}"
        self.hijo(mu)
        Rz = giro(Z, giro_pie)
        lat = Rz @ X
        Rp = giro(Y, lado) @ giro(lat, alza) @ Rz
        base = np.array([pie[0], pie[1], 0.0])
        tob = CAB[fo]
        piv = (CAB[pu] * [1, 1, 0] if alza > 0 else tob * [1, 1, 0] + [0, E.TALON, 0]) - tob * [1, 1, 0]
        destino = base + Rz @ piv + Rp @ (np.array([0, 0, tob[2]]) - piv) + np.array([0, 0, pie[2]])
        r1, r2, rh, l1, l2 = _REP[mu]
        polo = np.array([s * .10, -1, .15]) if rodilla is None else np.asarray(rodilla, float)
        d1, d2, h = dos_huesos(self.h[mu], destino, l1, l2, polo)
        self.estira = max(getattr(self, "estira", 0), np.linalg.norm(destino - self.h[mu]) / (l1 + l2))
        self.R[mu] = cuadro(d1, h) @ cuadro(r1, rh).T
        self.R[pi] = cuadro(d2, h) @ cuadro(r2, rh).T
        self.h[pi] = self.h[mu] + self.R[mu] @ (CAB[pi] - CAB[mu])
        self.h[fo] = self.h[pi] + self.R[pi] @ (CAB[fo] - CAB[pi])
        self.R[fo] = Rp
        self.h[pu] = self.h[fo] + Rp @ (CAB[pu] - CAB[fo])
        doble = -min(max(alza, 0), 55) if punta is None else punta
        self.R[pu] = giro(lat, doble) @ Rp

    # --- utilería
    def suelto(self, n, pos, R, escala=1.0):
        self.h[n], self.R[n], self.esc[n] = np.asarray(pos, float), R, escala

    def espada_en_mano(self, visible=True, inclina=14):
        """La hoja sale por el pulgar, un poco volcada hacia adelante de los nudillos."""
        rd, rs = _REP["mano_d"]
        s, d = self.R["mano_d"] @ rs, self.R["mano_d"] @ rd
        a = np.radians(inclina)
        z = unidad(s * np.cos(a) + d * np.sin(a))
        x = unidad(d - z * np.dot(d, z))
        R = np.stack([x, np.cross(z, x), z], 1)
        self.suelto("espada", self.mango("d") + z * .004, R, 1.0 if visible else .001)
        return z

    def escudo(self, pos, cara, alto, visible=True):
        """cara: hacia dónde mira el frente; alto: hacia dónde va lo alto."""
        c = unidad(np.asarray(cara, float))
        a = np.asarray(alto, float)
        a = unidad(a - c * np.dot(a, c))
        R = np.stack([np.cross(a, -c) * -1, -c, a], 1)
        R[:, 0] = np.cross(R[:, 1], R[:, 2])
        self.suelto("escudo", pos, R, 1.0 if visible else .001)
        return R

    def brazo_escudo(self, codo=(.6, .5, -.6), corr=(-.045, .036, -.004)):
        """El brazo izquierdo sostiene el escudo: la mano va detrás de la cara, corrida a un costado."""
        R = self.R["escudo"]
        for _ in range(3):
            quiere = self.h["escudo"] + R @ np.array(corr)
            self.brazo_mango("i", quiere, codo, R @ Z)
            # si el brazo no llega, el escudo va a donde está la mano, y no al revés
            self.h["escudo"] = self.h["escudo"] + (self.mango("i") - quiere)

    def faldas(self, seguir=1.0, acostado=0.0):
        """La ropa que cuelga de la cintura acompaña a los muslos: adelante sube con el que sube, atrás con el que va atrás."""
        Rz = self.R["cadera"]
        ab = Rz.T @ np.array([0, 0, -1.0])                      # la vertical vista desde la cadera
        caida = np.clip(np.degrees(np.arctan2(-ab[1], -ab[2])), -14, 14) * (1 - acostado)
        for l in "di":
            d = Rz.T @ self.R[f"muslo_{l}"] @ unidad(COLA[f"muslo_{l}"] - CAB[f"muslo_{l}"])
            pit = np.degrees(np.arctan2(-d[1], -d[2])) - _ANGULO["pit"]          # muslo adelante > 0, desde el reposo
            lat = np.degrees(np.arctan2(d[0], -d[2])) - _ANGULO["lat"] * (1 if l == "d" else -1)
            tras = (min(pit * seguir, 4 + .30 * pit + caida * .6) - 2) * (1 - acostado) - 2 * acostado
            for q, a in (("del", max(pit * seguir, -4 + .30 * pit + caida * .6) + 2 - 9 * acostado), ("tra", tras)):
                self.hijo(f"falda_{q}_{l}", R_abs=Rz @ giro(X, -np.clip(a, -75, 100)) @ giro(Y, -lat))

    def mano(self, l, cuanto):
        """Cuánto cierra los dedos: 0 estirada, SUELTA (.33) colgando, 1 en puño."""
        self.cierra[l] = cuanto

    def _dedos(self, l):
        k, R = self.cierra.get(l, SUELTA), self.R[f"mano_{l}"]
        eje = np.cross(_DIR[l], _PALMA[l])                      # la bisagra de los nudillos: de los dedos hacia la palma
        # los cuatro dedos son una sola pieza y vienen abiertos en abanico: angostarlos a lo ancho de la mano es lo que los junta. En el puño, no
        junta = np.eye(3) - np.outer(eje, eje) * .24 * float(suave(.85, .45, k))
        self.hijo(f"dedos_{l}", R_abs=R @ giro(eje, 72 * k) @ junta)
        self.hijo(f"yemas_{l}", R_abs=R @ giro(eje, 72 * k + 104 * k) @ junta)
        largo = unidad(COLA[f"pulgar_{l}"] - CAB[f"pulgar_{l}"])
        self.hijo(f"pulgar_{l}", R_abs=R @ giro(np.cross(largo, _PALMA[l] * .75 + _DIR[l] * .1 - _REP[f"mano_{l}"][1] * .55), 46 * max(k * k, .26)))

    def capa(self, vuelo=0.0, lado=0.0, acostado=0.0):
        """Cuelga de los hombros: sigue el giro del pecho y no su inclinación. vuelo: grados que la abre hacia atrás el andar."""
        yaw = np.degrees(np.arctan2(self.R["pecho"][1, 0], self.R["pecho"][0, 0]))
        cuelga = giro(Z, yaw)
        inc = np.degrees(np.arcsin(np.clip(self.R["pecho"][2, 1], -1, 1)))       # agachado hacia adelante la espalda la sostiene
        base = mezcla_rot(cuelga, self.R["pecho"], .35 + .65 * acostado + .35 * (1 - acostado) * float(inc < -6))
        self.hijo("capa", R_abs=base @ giro(X, vuelo * .55) @ giro(Y, lado * .5))
        self.hijo("capa_baja", R_abs=mezcla_rot(cuelga, self.R["capa"], .30 + .70 * acostado) @ giro(X, vuelo) @ giro(Y, lado))

    def vaina(self, visible_mango, vuelo=(0, 0)):
        yaw = np.degrees(np.arctan2(self.R["cadera"][1, 0], self.R["cadera"][0, 0]))
        R = mezcla_rot(giro(Z, yaw), self.R["cadera"], .6) @ giro(X, vuelo[0]) @ giro(Y, vuelo[1])
        if "falda_tra_i" in self.R:                             # la falda la empuja para afuera: a la altura de la rodilla no puede quedar más adentro que ella
            abre = 0.0
            for z in (.50, .44, .38):
                t = (CAB["vaina"][2] - z) / -E.VAINA_DIR[2]
                an, fo = np.interp(z, _TRONCO[:, 0], _TRONCO[:, 1]), np.interp(z, _TRONCO[:, 0], _TRONCO[:, 2])
                x0 = an * np.sqrt(max(0, 1 - ((CAB["vaina"][1] + E.VAINA_DIR[1] * t - _CENTRO_Y) / fo) ** 2))      # hasta dónde llega la tela ahí atrás, que es donde pasa la vaina
                v = self.h["cadera"] + self.R["cadera"] @ (CAB["vaina"] - CAB["cadera"]) + R @ E.VAINA_DIR * t
                q = np.array([x0, CAB["vaina"][1] + E.VAINA_DIR[1] * t, z])
                f = sum(self.h[h] + self.R[h] @ (q - CAB[h]) for h in ("falda_del_i", "falda_tra_i")) / 2
                d = self.R["cadera"][:, 0]
                abre = max(abre, np.degrees(np.arctan2(float((f - v) @ d) + .014, t)))
            R = R @ giro(Y, -abre)
        self.hijo("vaina", R_abs=R)
        self.h["vaina"] = self.h["vaina"] + self.R["cadera"][:, 0] * .05 * np.sin(np.radians(abre)) if "falda_tra_i" in self.R else self.h["vaina"]      # y el puño no se clava en la cintura
        self.hijo("vaina_mango")
        self.esc["vaina_mango"] = 1.0 if visible_mango else .001

    def cerrar(self):
        for n in ("escudo", "espada", "ballesta"):          # lo que no se usa queda escondido adentro del cuerpo
            if n not in self.R:
                self.suelto(n, self.h["pecho"], np.eye(3), .001)
        for l in "di":
            self._dedos(l)
        if "capa" not in self.R:
            self.capa()
        if "pelo" not in self.R:
            yaw = np.degrees(np.arctan2(self.R["cabeza"][1, 0], self.R["cabeza"][0, 0]))
            self.hijo("pelo", R_abs=mezcla_rot(self.R["cabeza"], giro(Z, yaw), .45))
        for n in E.HUESOS:
            if n not in self.R:
                self.hijo(n)
        return self

    def matriz(self, n):
        """D como 4x4: lleva un punto de la pose de modelado a la pose."""
        m = np.eye(4)
        m[:3, :3] = self.R[n] * self.esc.get(n, 1.0)
        m[:3, 3] = self.h[n] - m[:3, :3] @ CAB[n]
        return m


# ---------------------------------------------------------------- curvas en el tiempo
def curva(t, claves, ciclo=None):
    """Cúbica por claves (tiempo, valor o vector), con tangentes suaves. ciclo: período si se repite."""
    k = np.array([c[0] for c in claves], float)
    v = np.array([np.atleast_1d(np.asarray(c[1], float)) for c in claves])
    if ciclo:
        t = (t - k[0]) % ciclo + k[0]
        k = np.concatenate([[k[-1] - ciclo], k, [k[0] + ciclo, k[1] + ciclo if len(k) > 1 else k[0] + 2 * ciclo]])
        v = np.concatenate([v[-1:], v, v[:1], v[1:2] if len(v) > 1 else v[:1]])
    m = np.zeros_like(v)
    for i in range(1, len(k) - 1):
        m[i] = (v[i + 1] - v[i - 1]) / (k[i + 1] - k[i - 1])
    if not ciclo:
        m[0] = m[-1] = 0
    t = np.clip(t, k[0], k[-1])
    i = int(np.clip(np.searchsorted(k, t, side="right") - 1, 0, len(k) - 2))
    h = k[i + 1] - k[i]
    x = (t - k[i]) / h
    r = ((1 + 2 * x) * (1 - x) ** 2 * v[i] + x * (1 - x) ** 2 * h * m[i] + x * x * (3 - 2 * x) * v[i + 1] + x * x * (x - 1) * h * m[i + 1])
    return float(r[0]) if len(r) == 1 else r


def suave(a, b, x):
    """De 0 a 1 entre a y b (o al revés, si b < a)."""
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)
