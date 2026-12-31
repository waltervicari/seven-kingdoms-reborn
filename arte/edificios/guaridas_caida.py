"""Lo que comparten los derrumbes de seis guaridas (guarida_*_obra.py). GPL-3.0-or-later. Parte de 7k-moderno."""
import heapq


def arraigar(ed, hondo=.05, hasta=.45):
    """Lo que nace de la tierra (el pie de un tronco, de un colmillo, la vuelta medio enterrada de la serpiente) queda clavado: es el tocón. Suelto, el piso lo
    escupiría para arriba. Va en turnos(), antes de repartir los cuerpos."""
    for p in ed.piezas:
        if p.mat not in ("hueco", "planta") and p.lo.z < -hondo and p.c.z < hasta:
            p.mat = "tierra"


def es(p, *partes):
    """Si esa pieza es de alguna de esas partes, o uno de esos objetos."""
    return p.junta in partes or bool(p.parte) and p.parte[0] in partes


def nada_cuelga(ed):
    """Después de repartir el daño: lo que sólo se sostenía de algo que se cae, se cae con eso. dano_en_orden() mira lo que está encima; esto, también la punta de una
    rama que baja o sale para el costado. A cada pieza le toca la mejor cadena de vecinas hasta el suelo, y aguanta lo que aguanta la más floja de esa cadena."""
    ed.dano_en_orden()
    toca = getattr(ed, "toca", None) or ed.contactos()
    cae = lambda p: p.dano if p.dano < 2 else 0.0        # con cuánta vida se suelta: 0, nunca
    hasta = {}
    cola = [(cae(p), p.id) for p in ed.piezas if p.mat != "planta" and (p.mat == "tierra" or p.lo.z < .06)]
    heapq.heapify(cola)
    while cola:
        v, k = heapq.heappop(cola)
        if k in hasta:
            continue
        hasta[k] = v
        for q in toca[k]:
            if q not in hasta and ed.piezas[q].mat != "planta":
                heapq.heappush(cola, (max(v, cae(ed.piezas[q])), q))
    n = 0
    for p in ed.piezas:                                  # lo que ni entero llega al suelo tocando a otras queda como estaba
        if hasta.get(p.id, 0) > cae(p) and p.mat not in ("hueco", "planta", "tierra"):
            p.dano, n = hasta[p.id], n + 1
    print(f"  con el daño colgaban {n} piezas: caen con lo que las sostenía", flush=True)


def danar(ed, cuales, no=(), vida=(.14, .62)):
    """Con el daño se cae sólo lo que se dice: cuales(p) -> qué parte de esas, de 0 a 1."""
    for p in ed.piezas:
        c = 0 if p.mat in ("hueco", "planta", "tierra") or es(p, *no) else cuales(p) or 0
        p.dano = vida[0] + (vida[1] - vida[0]) * p.azar / c if p.azar < c else 9.0
    nada_cuelga(ed)
