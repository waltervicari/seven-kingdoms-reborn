"""La obra de una variante: la del edificio común, con lo poco que cambia. Para las diez etnias, que rehacen algunas partes y dejan las demás.

    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/mina_obra.py", juntas=ENTERAS, partes={"matas": (.880, .930)})
    taller.sacar("griega_mina", armar, ..., obras=taller.con_obra({"mina": obra}, sys.modules[__name__], N, F, G, O))

Todo lo demás (los tramos, los derrumbes, qué hay alrededor) sale del archivo común, por los nombres de las funciones. Una que en la variante no existe se saltea
y avisa; una que se llama de otro modo va en 'es'. Docs: docs/obra-y-derrumbe.md, «Una variante, paso a paso». GPL-3.0-or-later. Parte de 7k-moderno.
"""
import importlib.util
import pathlib


class Variante:
    tolera = True          # los nombres que faltan avisan y no cortan: piezas.Marcas, y «voltea» y «separa» en derrumbe

    def __init__(s, comun, juntas=(), partes=None, es=None, **cambia):
        """comun = el NOMBRE_obra.py del edificio común. juntas = las ENTERAS de la variante: lo que se arma como una sola cosa, menos lo que esté en partes o en es: algo alto (una chimenea)
        se nombra ahí, para que suba por hiladas y no baje entero. partes = {función propia: su tramo},
        las que el común no tiene. es = {función propia: la del común en cuyo lugar va}: queda con su nombre, y todo lo que habla de ella vale.
        cambia = lo que haga falta de lo demás, con su nombre: FOCOS=[...], CORRAL=(...), GUIONES=[...]; ajustar o alrededor, una función que recibe también la común."""
        comun = pathlib.Path(comun)
        q = importlib.util.spec_from_file_location(comun.stem + "_comun", comun)      # por su lugar: en cada carpeta hay otro que se llama igual
        s.comun = importlib.util.module_from_spec(q)
        q.loader.exec_module(s.comun)
        for n, v in vars(s.comun).items():
            if not n.startswith("_"):
                setattr(s, n, v)
        partes, s.ES = partes or {}, dict(es or {})
        s.PARTES = tuple(dict.fromkeys([*s.comun.PARTES, *partes]))
        s.JUNTAS = tuple(n for n in dict.fromkeys([*s.comun.JUNTAS, *juntas]) if n not in partes and n not in s.ES)
        s.PLAN = {**s.comun.PLAN, **partes}
        for n, v in cambia.items():
            if n in ("ajustar", "alrededor", "turnos"):
                v = (lambda propia, suya: lambda e: propia(e, suya))(v, getattr(s.comun, n))
            setattr(s, n, v)
