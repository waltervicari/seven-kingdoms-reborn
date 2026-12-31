# El taller de los edificios

Todo sale de scripts: `arte/normandos/construir.sh` pinta, modela, hornea y deja los archivos en `frente3d/arte/normandos/`, siempre iguales, en poco más de un minuto. `construir.sh fuerte`, `pueblo` o el nombre de un edificio común (`mina`, que corre `arte/edificios/mina.py`) hacen sólo lo suyo; `construir.sh texturas:paja,corte` repinta esas franjas, para probar. `BORRADOR=1` adelante baja la oclusión, para probar formas: no comitear lo que sale así.

**Qué estilo es y con qué se arma cada edificio: la sección «Estilo» de `docs/propuestas/edificios/guia.md`.** Acá, cómo funciona el taller.

Une dos talleres. **De A** (estilo/edificios-p): el pueblo, la torre clara, las casetas, los techos gastados, el mapa propio y el sombreador. **De B** (estilo/edificios-t): las armas de acero, los bloques grandes, las tablas grises y las chapas del portón, los escudos, el borde grueso de la paja y las tablillas levantadas.

## Quién hace qué
| Archivo | Qué hace |
|---|---|
| `atlas.py` | dónde está cada material en la textura, y los trazos que comparten textura y modelo. `LIBRE` dice qué lugar queda. Las franjas de cada edificio común van en `atlas_comunes.py`, y las del fuerte, en `atlas_fuerte.py` |
| `lienzo.py`, `pintar_{piedra,madera,telas,fuerte,comunes}.py`, `texturas.py` | pintan el atlas: 4096 x 3072, 448 píxeles por celda. Cada material es una función con su semilla |
| `malla.py` | lo básico: `viga`, `tubo`, `torno`, `bloque`, `tabla`, `laja`, `muro`, `muro_piedra`, `tejado`, `faldon_paja`, `roca` |
| `obra.py` | las piezas de cualquier edificio: `pie_de_piedra`, `sillares`, `ventana_arco`, `pared_tablas`, `techo_agua`, `techo_tablas`, `torre_tablas`, `balcon`, `hojas_porton`, `chapa`, `lanza`, `hoja_lanza`, `hoja_hacha`, `atadura`, `escudo_cometa`, `escudo`, `estandarte`, `colgadura`, `toldo`, `lona_ancha`, `andamio` |
| `casas.py` | las dieciocho casas, y sus partes: `planta` y `pared` (entramado que acomoda solo los postes), `muros_de_piedra`, `voladizo`, `hastial`, `puerta`, `ventana`, `chimenea`, `techo_paja`, `techo_duro`, `techo_tablones`, `buhardilla`, `cobertizo`, `galeria`, `escalera_fuera`, `pie`; arriba, los tonos de paja, tablilla, cal y madera |
| `objetos.py` | barriles, leña, carro, cercos, pozo, yuyos, bandera |
| `mapa.py`, `taller.py` | el mapa propio; armar las dos versiones, exportar y anotar luces y humos en la escena |
| `casas_obra.py` | cómo se arman, se mudan y se caen las casas y lo que tienen alrededor: `docs/obra-y-derrumbe.md`, «Las casas de un pueblo». Lo general, en `arte/armado/casas.py` |
| `fuerte_obra.py` | cómo se construye y se cae el fuerte: `docs/obra-y-derrumbe.md`. Lo general, en `arte/armado/` |
| `fuerte.py`, `pueblo.py` | los dos edificios hechos: el ejemplo a seguir. Del fuerte se pueden importar `techo_viejo` (tablillas de una caída, vencido), `caseta` y `remendado` (qué tablillas perdieron la pintura) |
| `revisar_pueblos.py` | las 78 distribuciones del juego con las casas de la escena: si alguna se repite, qué casas se pisan y cuánto, si el mástil atraviesa algo, en cuáles se ve el color del reino y cuántos triángulos suman. `--ordenar` acomoda las listas |

## El contrato
- **UV:** el atlas. **UV2:** el mapa propio (`mapa.py`): humedad, musgo, hollín, chorreaduras, remiendos y oclusión; no es de repetir. **Color:** rgb = tono, de 0 a 2; alfa = oclusión, y si va pintado. No hay otra manera de usarlos.
- **Un solo sombreador**, `edificio.gdshader`, y un `.tres` por edificio, que escribe `taller.sacar`: lo usan sus dos versiones. Lo que hace está en `edificio.gdshaderinc`, y el teñido, en `tintes.gdshaderinc`: los incluyen también el de la obra y el derrumbe (`sombreadores/edificio_piezas.gdshader`, con `NOMBRE_piezas.tres`) y el de las banderas, así un cambio vale para todos. Lo que no tiene mapa propio va con `normando.tres`; lo que mueve el viento, con `normando_viento.tres`.
- **Color del reino:** telas y escudos lo traen del atlas; vigas y tablas, con `x=1.0`; techos, con `pinta=`. Sin eso, la misma franja es madera pelada. La pintura se gasta sola. El otro color es lino crudo: ni oro ni leones; cruces, ondas y puntos. La bandera, el estandarte, el toldo y el escudo de las casas llevan además un ribete de lana casi negra (`pintar_telas.LANA`), que no depende del reino: sin él, el amarillo se pierde contra la paja y el lino.
- **Tono:** multiplica. La franja `roca` es gris neutra: `malla.PARDO`, `GRIS`, `CALIZA` y `OSCURO` la vuelven otra piedra, y sirven también con `mampo` y `sillar`.
- **Cada parte es una función del módulo, con la malla primero**, y cada piedra, viga, tabla y teja va suelta: la obra y el derrumbe (`docs/obra-y-derrumbe.md`) las reconocen así, por el nombre: si le cambiás el nombre a una, cambialo también en `NOMBRE_obra.py`. Función nueva con azar: `@pieza`, y lo de lejos cae en el mismo lugar que lo de cerca. En un techo pintado, `m.tejado` decide tablilla por tablilla una sola vez, y de lejos junta las vecinas que van iguales.
- **Un pueblo:** el juego junta como mucho nueve casas de una planta, cinco de dos y cuatro de tres. Con esa cantidad de piezas ninguna se repite; con menos, sí. El color del reino, en una pieza de cada tamaño y ninguna más: la lista de `casas`, en la escena, la nombra dos veces para que salga seguido. Después de tocar esas listas o el tamaño de una casa, `revisar_pueblos.py --ordenar`. El juego aparta un poco las casas que se pisan y planta el mástil en el lugar libre más cercano (`pueblo3d.gd`): `revisar_pueblos.py` hace la misma cuenta, y si se cambia una hay que cambiar la otra.
- **Dos versiones, el mismo código:** la de cerca (a menos de 11 celdas) y, con `malla.BAJO`, la de la cámara de juego, que es la que se paga.

| | De cerca | De lejos | Mapa propio |
|---|---|---|---|
| Edificio de 3x3, con su bandera | 36.500 triángulos | 13.000 | 1024 x 1024 |
| Pueblo de siete casas | 66.000 | 22.000 | 2048 x 1024, para todas las piezas |

No hay tercer modelo para el mapa alejado: con 33 construcciones a la vista son 780 mil triángulos y 2,7 ms, de 1.100 mil y 4 ms. **Memoria:** `python3 arte/normandos/memoria.py` hace la cuenta de todo el juego, de 1.024 MB, con la obra y el derrumbe de los 32 edificios (88) y de las casas de los diez pueblos (6). Todo junto, en media, da 1.071: se pasa, pero nunca está todo a la vez, porque la partida carga sólo los edificios que tiene. La partida llena, con siete reinos, mide 881 en media, 417 en baja y 1.053 en alta. Las demás naciones usan este atlas y uno propio de 2048 x 2048 con lo que es sólo suyo. **Cómo se hace otra nación: `arte/etnias/LEEME.md`.** Un modelo lleva hasta dos materiales: `atlas.sumar` agrega las franjas de la etnia, `uvr` las usa como a las demás, y `Malla.objeto` separa las caras.

## Un edificio nuevo
El esqueleto de `arte/edificios/mina.py`. Uno entero y corto que anda, `arte/edificios/muestrario.py`:
```python
"""La mina ... GPL-3.0-or-later. Parte de 7k-moderno."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "normandos"))
import obra as O
import taller
from malla import ARRIBA, GRIS, Malla, V, pieza

@pieza
def cerro(m): ...                               # una función por parte, con @pieza y la malla primero
def armar():
    m = Malla(1200)                             # la primera de sus semillas: atlas_comunes.py
    cerro(m); boca(m)
    O.cerrar(m, 4)                              # tuerce todo un poco y hornea lo chico
    return {"mina": m}                          # nodo -> malla
if __name__ == "__main__":
    taller.sacar("mina", armar, (1024, 1024), 4, salida=taller.COMUNES)
```
`arte/normandos/construir.sh mina` deja en `frente3d/arte/edificios/` los dos `.glb`, el mapa propio y `mina.tres`, y dice cuántos triángulos lleva. En una copia nueva hay que correr antes `construir.sh` entero una vez. Medidas en celdas, **frente al sur (-Y)**, centro de la huella en el origen; en Godot, el sur es +Z. Lo que gira va en otra malla, armada alrededor de su eje, con su nodo (`gira_y_anillos`) y su lugar en `lugares`: `guia.md`, «Lo que gira».

**Una franja nueva del atlas:** cada edificio común tiene un cuadro de 352 x 320 y una tira de 576 x 128 (`atlas.LIBRE`), su renglón en `atlas_comunes.py`, su lugar en `pintar_comunes.py` y diez semillas. Después, `construir.sh texturas`. Las que hay no se mudan. Antes de sumar una, probá con otro tono de las que están: `roca`, `mampo` y `sillar` se vuelven cualquier piedra.

## Varios a la vez, sin pisarse
Cada uno toca `arte/edificios/NOMBRE.py`, `frente3d/arte/edificios/NOMBRE*`, `edificioTIPO.tscn` y sus renglones de `atlas_comunes.py` y `pintar_comunes.py`. Lo demás no se toca: la pieza que quede corta se copia al archivo propio, con otro nombre, y se cambia ahí. El atlas (`normando_*.webp`) se comitea sólo si sumaste una franja, después de un `construir.sh` entero.

**Para unir:** `arte/normandos/unir.sh RAMA`. Une los guiones con git, se queda con cualquiera de las dos texturas y las vuelve a hacer todas. Así se unieron el fuerte y el pueblo: salió, byte por byte, lo que tenía cada uno.

## Mirarlo
- **Un edificio común:** `./sk godot revisar_edificio --nombre x -- --cual=mina`, y `--hoja` al lado del original (`guia.md`, «Cómo se mira»).
- `VISTA=piezas ./sk godot revision_edificios --nombre x --tamano 1920x1200`: todas las piezas del pueblo. También `aldea`, `pueblo` y `pueblo_grande` (3, 7 y 10 casas, en distribuciones del juego), `fuerte`, o el nombre de una pieza. `LEJOS=1` muestra la versión de lejos; `LUZ=dorada`, `REINO=1..7`, `GIRO=`, `ANCHO=`.
- Lo que vale es la partida, a la distancia de entrada.

## Lo que costó aprender
- Donde se va la pintura tiene que quedar madera oscura: en gris claro, el techo de lejos se pica.
- La paja nueva tiene el color de la tierra pisada. Se despega más clara o más oscura, nunca igual; y hay que mirarla con las dos luces. Pero si todos los techos son claros, cuatro casas juntas se leen como una sola: la herrería lleva la tablilla ahumada para ir entre dos claras. A la distancia de entrada, un techo se recorta con 11 puntos de claridad (L*) o más sobre la tierra; con 4 se pierde.
- La madera tapa la cal: con un poste cada cuarto de celda, la fachada de lejos es parda. Pocos postes y finos, como en los dibujos del juego.
- Al lado de la cumbrera la paja queda chata y más baja de lo que da la cuenta de la pendiente: el burlete se sienta ahí, y abajo lleva un paño que tapa el hueco. Si flota, de frente no se nota, pero el juego pone de costado la mitad de las casas. **Todo techo se mira girado 80 grados** (`GIRO=80`).
- La cara de una piedra va casi plana y el canto, corto y vivo: redonda parece una bolsa de arena.
- Con mucho metal, el hierro refleja el cielo y parece piedra azul. Con poco y muy claro, parece hueso: lo que lo vuelve acero es el cuerpo gris medio contra el filo casi blanco.
- Una junta oscura y pareja hace papel pintado. La torre clara dejó de parecerlo con hiladas muy distintas, juntas del color de la piedra y un encalado viejo que las tapa a manchones.
- Un techo se hunde al medio: lo que va debajo se tiene que hundir igual, o asoma.
- Las fachadas miran a la cámara y casi siempre están en sombra: la cal se pinta más clara de lo que parece razonable.
- El mapa propio puede ser chico porque el sombreador mete la mugre en los huecos del relieve: 1024 y 2048 no se distinguen ni de cerca.
