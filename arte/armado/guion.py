"""Atajos para escribir los datos de una obra (NOMBRE_obra.py): lugares de un edificio girado y los pedidos de derrumbe que más se repiten.
Qué hace cada pedido, en Derrumbe.correr(), en derrumbe.py. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

from .piezas import V


def girado(grados, lugar=(0, 0)):
    """aca(u, v, z): lleva un punto del edificio derecho, como se modela, a su lugar en el mapa. aca.hacia(u, v): lo mismo con una dirección. aca.giro, en radianes."""
    a = math.radians(grados)
    c, s = math.cos(a), math.sin(a)

    def aca(u, v, z=0.0):
        return V((lugar[0] + u * c - v * s, lugar[1] + u * s + v * c, z))
    aca.hacia = lambda u, v: (u * c - v * s, u * s + v * c)
    aca.giro = a
    return aca


def saca(cuando, centro, lado, z, desde=None, lejos=.22):
    """Lo de una caja de ese lado, alrededor de un punto y entre dos alturas, sale despedido hacia afuera de 'desde' (si no se dice, del medio de la caja)."""
    x, y = centro[0], centro[1]
    a, b = lado if isinstance(lado, tuple) else (lado, lado)
    d = desde if desde is not None else (x, y)
    return cuando, "revienta", dict(caja=((x - a / 2, y - b / 2, z[0]), (x + a / 2, y + b / 2, z[1])), desde=(d[0], d[1]), lejos=lejos)


def cede(cuando, centro, hacia, r=.32, z=(.10, .62), lejos=.22):
    """Le saca el pie a una torre de ese radio del lado de 'hacia': se vuelca para ahí."""
    c, h = V((centro[0], centro[1], 0)), V((*hacia, 0)[:3]).normalized()
    m = c + h * r * .55
    return cuando, "revienta", dict(caja=((m.x - r * .8, m.y - r * .8, z[0]), (m.x + r * .8, m.y + r * .8, z[1])), desde=tuple(c - h * r), lejos=lejos)


def afloja(cuando, donde, velocidad=2.4, alcance=9, hasta=.05, salvo=()):
    return cuando, "afloja", dict(donde=tuple(donde), velocidad=velocidad, hasta=hasta, alcance=alcance, salvo=salvo)


def suelta(cuando, altura, en=.7, salvo=()):
    return cuando, "suelta", dict(altura=altura, en=en, salvo=salvo)


def voltea(cuando, parte, donde, hacia, dura=.75, angulo=.36, con=()):
    return cuando, "voltea", dict(parte=parte, donde=(donde[0], donde[1]), hacia=hacia, dura=dura, angulo=angulo, **({"con": con} if con else {}))
