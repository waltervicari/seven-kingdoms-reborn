"""El banderín del reino, suelto: un asta y su tela, para los edificios comunes que no tienen techo ni toldo de su color. En el marrón y en el amarillo, la
posada, la torre de la ciencia y la fábrica de guerra se confundían con la teja y la madera, y no se sabía de quién eran. Lleva un ribete crudo arriba y
abajo para despegarse también del suelo y de un techo, y no tiene ningún dibujo: sirve para las diez naciones.

    arte/normandos/construir.sh banderin        deja frente3d/arte/edificios/banderin.glb

Va adentro de "Modelo" de la escena, con el pie donde se clava. Los dos nodos se llaman "bandera_...": el juego los esconde si el edificio no es de nadie,
no cuentan para el alto ni para la huella, y en la obra aparecen recién al final. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "normandos"))
import taller  # noqa: E402
from malla import ARRIBA, Malla, V, exportar, limpiar, uvr  # noqa: E402

ALTO, LARGO, ANCHO, COLA = .90, .78, .42, .24      # del asta y de la tela; COLA, cuánto entra el corte de la punta
RIBETE = .085                                       # qué parte del ancho lleva cada borde crudo
# el último es el tono: la cara que ve la cámara mira al sur y casi no le da el sol; con 1, el marrón quedaba tan oscuro como la madera
FRANJAS = ((0, RIBETE, "lona", 1, 1.20), (RIBETE, 1 - RIBETE, "manto", 4, 1.65), (1 - RIBETE, 1, "lona", 1, 1.20))


def asta():
    m = Malla(11)
    m.tubo(V((0, 0, -.10)), ARRIBA * ALTO, .021, .015, 7, tono=(.70, .56, .44), segs=3, combado=.004)
    m.torno(ARRIBA * (ALTO - .008), [(.014, 0), (.030, .014), (.022, .032), (.030, .050), (.001, .125)], 7, "hierro", 1.7)
    return m


def tela():
    """Nace en el asta y va hacia +X, como pide el viento."""
    m = Malla(12)
    largo = 12

    def punto(s, t):
        corte = COLA * (1 - abs(2 * t - 1))
        return V((LARGO * s * (1 - corte * s ** 3), 0, (.5 - t) * ANCHO * (1 - .20 * s)))
    for lado in (1, -1):
        for a, b, reg, n, tono in FRANJAS:
            def f(i, j):
                s, t = i / largo, a + (b - a) * j / n
                return punto(s, t) - V((0, .001 * lado, 0)), uvr(reg, .05 + LARGO * s, .06 + ANCHO * t), (tono,) * 3
            m.grilla(f, largo, n, hacia=(0, -lado, 0))
    m.A = [1.0] * len(m.P)
    return m


if __name__ == "__main__":
    limpiar()
    a, t = asta(), tela()
    a.objeto("bandera_asta", "normando")
    t.objeto("bandera_tela", "normando_viento").location = (.012, 0, ALTO - .03 - ANCHO / 2)
    exportar(taller.COMUNES / "banderin.glb")
    print(f"banderin: {a.tris} triángulos el asta y {t.tris} la tela", flush=True)
