# Una etnia: sus casas, su atlas y sus edificios

El estilo y la vara son los de `docs/propuestas/edificios/guia.md` («Estilo» y «Las casas de un pueblo»); cómo anda el taller, `arte/normandos/LEEME.md`. Acá, lo que hace falta para sumar una etnia. **Se toca sólo la carpeta propia:** nueve se hacen al mismo tiempo, en nueve copias, sin chocar.

Nombres y `race_id`: maya 2, griega 3, vikinga 4, persa 5, china 6, japonesa 7, egipcia 8, mogola 9 (INDIAN), zulu 10.

## Los pasos
1. **Mirar el original:** `python3 arte/edificios/original.py --etnia vikinga` deja `docs/propuestas/edificios/original-etnia-vikinga.png`: las doce casas del mapa sobre la cuadrícula, con sus medidas, la sede, las láminas y el retrato. De ahí sale la silueta; de las láminas, los materiales.
2. **Empezar:** `arte/etnias/construir.sh nueva vikinga` copia `esqueleto/`: un pueblo de barro entero, que ya anda. `arte/etnias/construir.sh vikinga` lo hace, y desde ahí se ve en la partida. Se cambia pieza por pieza.
3. **Modelar** con `BORRADOR=1 arte/etnias/construir.sh vikinga pueblo` (medio minuto) y `construir.sh vikinga texturas:adobe` para una franja sola. Siempre con el turno de Blender.
4. **Mirar:** `./sk godot revision_edificios --nombre x --tamano 1920x1200 -- --raza=4 --vista=piezas` (también `aldea`, `pueblo`, `pueblo_grande` o el nombre de una pieza; `--lejos=1`, `--luz=dorada`, `--reino=6`, `--giro=80`, `--ancho=9`); con `--raza=1,4 --vista=pueblo_grande`, mezclado con los normandos.
5. **Acomodar:** `python3 arte/normandos/revisar_pueblos.py vikinga --ordenar` elige qué casa va en cada código. Se corre cuando las casas están listas; `construir.sh` respeta ese orden mientras no cambien los nombres.
6. **Terminar:** `construir.sh vikinga` sin `BORRADOR`, dos veces, y que git no vea diferencias. Una franja sola (`texturas:adobe`) deja las tres texturas algo distintas, por redondeo: antes de comitear, la corrida entera. `./sk probar partida3d`. Los `.glb` y `.webp`, un solo commit.

## Los archivos
| En `arte/etnias/NOMBRE/` | Qué va |
|---|---|
| `datos.py` | nombre, número, franjas del atlas, alto del mástil, adornos, plantas, qué casas llevan el color del reino |
| `pintores.py` | una función por franja, con el mismo nombre y su semilla |
| `viviendas.py` | `CASAS`, una función por casa, y `COSAS`: `huerta`, `mastil`, adornos y plantas |
| `partes.py` | opcional: piezas propias que comparten las casas y los edificios |
| `fabrica.py`, `posada.py`... | opcional: la variante de un edificio común (abajo) |

Sale en `frente3d/arte/etnias/NOMBRE/` y en `frente3d/escenas/pueblos/puebloRAZA.tscn`, que se escribe sola: **no se edita a mano.** De sólo lectura, para todos: `etnia.py`, `pintar.py`, `construir.sh`, `pinturas.py` (paredes, bloques, tejas, paja y telas ya hechas, con los colores como parámetros), `comunes.py` (`paredes` con talud, `azotea`, `dos_aguas`, `cuatro_aguas` con curva y puntas, `faldon`, `cupula`, `columna`, `palmera`, `cana`, `arbol`) y todo `arte/normandos/`. Si una pieza queda corta, se copia a `partes.py` con otro nombre.

## Dos atlas en un mismo modelo
- **El de base** (`normando_*`, 4096 x 3072) tiene madera, piedra, paja, cal, hierro y telas: se usa con sus nombres (`viga`, `tabla`, `sillar`, `revoque`...) y cambiando el tono. **No cuesta memoria.**
- **El propio** es de 2048 x 2048 o menos, y lleva sólo lo que no está en el otro: la teja, el adobe pintado, el junco, la bandera. Sus franjas se usan igual, `uvr("junco", u, v)` o `reg="junco"`, también en la misma pieza que las de base: `malla.py` manda esas caras a un segundo material, `NOMBRE_pueblo_suyo.tres`, con el mismo mapa propio. En lo que mueve el viento, `NOMBRE_viento.tres`.
- Una franja del ancho entero (2048 píxeles, 4,57 casilleros) se repite de costado; las demás, no. 448 píxeles por casillero, igual que el de base.
- El quinto dato de cada franja dice cómo envejece (`piedra`, `revoque`, `madera`, `paja`, `teja`, `tierra` o nada): de ahí salen el musgo, la mugre y las chorreaduras del mapa propio. En un pueblo seco, `piedra` y `sillar` en lo ancho se ponen verdes: mejor `yeso`, `adobe` o una franja propia sin envejecer.
- Cada atlas de más es otra orden de dibujo por casa: dos es lo máximo.

## Las casas
- El nombre dice el tamaño: `chica_`, `media_`, `alta_`. **Para la primera versión, cuatro chicas, tres medias y dos altas.** Un pueblo junta hasta nueve, cinco y cuatro: con menos piezas, en los grandes alguna se repite.
- Se modelan un 11 % más grandes de lo que quedan. De alero a alero, hasta 1,16 x 1,16; la alta, 1,38. `construir.sh` avisa de la que se pasa. Más alto que la casa más alta, el mástil (`MASTIL`).
- Frente al sur (-Y). **El este se ve tanto como el frente:** los códigos que terminan en 3 y 4 ponen la casa de costado.
- El color del reino, en una casa de cada tamaño: un toldo (`O.toldo`), una colgadura (`O.colgadura`), vigas o tablas con `x=1.0`. Nada de techos enteros.
- Triángulos: hasta 9.000 de cerca y 3.000 de lejos por casa, contando lo que tiene al pie; un pueblo de siete, 66.000 y 22.000.
- Una chimenea lleva su mancha, `m.mancha(p, "hollin", ...)`: de ahí sale el humo.
- `PLANTAS`: qué crece en los lugares de planta. Un árbol del monte por su nombre (`"abeto"`) no cuesta nada; una pieza propia (`"palmera"`; hay `K.palmera`, `K.cana` y `K.arbol`) la pone el pueblo: hasta 350 triángulos de lejos, que puede haber doce. El 2D pone las mismas en todos.

## Un edificio de la etnia
Con `escenas/edificios/edificioTIPO_etniaRAZA.tscn` (`edificio2_etnia4.tscn`, la fábrica vikinga), lo llevan los reinos cuyo rey es de esa etnia; sin ella, el neutro. Es sólo aspecto, y no cambia si después cambia el rey. La sede es otra cosa: tiene modelo propio en el juego, `edificio1_RAZA.tscn`.
```python
"""La fábrica vikinga ... GPL-3.0-or-later. Parte de 7k-moderno."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia
D = etnia.abrir(__file__)                  # antes que malla, casas u obra
import taller
def armar(): ...                           # como arte/edificios/NOMBRE.py: {"vikinga_fabrica": m}
if __name__ == "__main__":
    taller.sacar("vikinga_fabrica", armar, (1024, 1024), 4, salida=etnia.carpeta(D))
```
`construir.sh vikinga fabrica`, y la escena se copia de la del neutro, con sus dos `.glb`. Se mira con `./sk godot revisar_edificio --nombre x --tamano 1920x1500 -- --cual=fabrica --etnia=4 --hoja`. Mismo contrato y mismos límites que el neutro (`guia.md`). La construcción se hace sola.

## Memoria
12 MB por atlas de 2048 x 2048 y 2,7 por el mapa del pueblo. `python3 arte/normandos/memoria.py` lleva la cuenta: con las nueve ya hechas quedan 269 MB de 1.024.
