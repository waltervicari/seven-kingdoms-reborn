# Las caras de cada pueblo

Un archivo por etnia, con tres hombres (unos 20, 35 y 60 años) en `PERSONAS`, siempre en ese orden. Los arma `../cara.py`; `../pelo.py` y `../peinados.py` hacen el pelo.
**«mogola» es el Mughal de la India, no Mongolia:** en el juego su archivo se llama `INDIAN` y su lámina lleva turbante.

```bash
arte/personas/blender.sh arte/personas/mirar.py maya zulu      # deja .sk/caras/maya.glb: sólo cabeza, cuello y una cubierta lisa. maya:1 arma uno solo (maya_1.glb)
./sk godot revision_caras --nombre x --tamano 1800x1200 -- --etnias=maya,zulu --vistas=frente,tres,arriba,juego --luz=dorada
arte/personas/lamina.py maya x.png                             # al lado de su retrato y su lámina de 1997; «antes maya x.png», contra .sk/caras/antes_maya.glb
```
La escena usa la luz de la piel y del pelo de la partida (`persona_piel`, `persona_pelo`), y en la vista `juego` pone el pelo liviano.

## Son personas, no personajes
Cada uno tiene su gesto, su mirada, su edad y sus dos mitades de la cara distintas. Lo que separa a un pueblo de otro es la forma: cráneo, nariz, ojos, mandíbula, boca y tez, **con mesura**.
Nada de lo que ponían las películas viejas: ni bigotes de hilos, ni barbita larga de sabio, ni piel amarilla en los chinos; ni bigotes con punta en los mogoles.

## Usarlas en el cuerpo del juego
```python
q = base.leer("maya")[0]
c = cara.Cabeza(q)              # c.b es el cuerpo de MPFB; c.p, los puntos de esta persona (el cuero cabelludo ya inflado, o hundido si va un peinado encima); c.p0, los de la cabeza neutra
color, normal = c.piel()        # 2048 x 2048, con la distribución de MakeHuman. Fuera de cabeza y cuello no hay nada del cuerpo: sólo color de relleno
c.rugosidad()                   # después de piel(): la rugosidad en el verde. Frente, nariz y labios brillan; poros, barba y pelo pintado, no
c.tono()                        # por cuánto se multiplica, en luz lineal, la piel de los paquetes: sirve para manos y brazos
[c.ojos(), *c.pelo()]           # los demás objetos, hasta 1.500 triángulos de pelo y barba
c.pelo("juego")                 # lo mismo con unos 300
```
- Hay que usar `c.p` y no la malla de `c.b`.
- Material que empieza con `pelo_`: recortado por el alfa y de los dos lados. Uno por color y tipo de hebra, dos como mucho por persona. `adorno_` y `tela_`: opacos, de un color.
- La textura de las hebras (`pelo.hebras(tipo)`: `liso`, `ondas`, `rizo`, `motas`) son ocho columnas: tres mechones tupidos, dos sueltos, uno ralo, la trenza, y una maciza sin recorte. Acá va teñida; en el juego alcanza con el gris y el color de la ficha.
- MakeHuman hace más bajos a los de origen asiático (1,62 m) y más altos a los africanos (1,81): es su promedio, no el del juego. Hay que llevarlos a todos a 1,0.

## La ficha
Lo de `base.persona` (`origen`, `edad`, `musculo`, `peso`, `rasgos`, `piel`), y además:

| Clave | Qué es |
|---|---|
| `gesto` | `{"sonrisa": .2, "cejas_pena": .3, ...}`: los de `base.GESTOS`. Hasta 0,4; todos con la boca cerrada, porque adentro no hay dientes |
| `asimetria` | 0,3 a 0,5: cuánto difieren los dos lados; cuál, sale del nombre |
| `mirada` | (a su izquierda, abajo), en grados. Hasta 5 |
| `tez` | el color de la mejilla, como `"#7b5038"`. La piel de los paquetes se corrige hasta que da eso. En el juego el sol la aclara: elegirla más oscura de lo que se quiere ver, y medirla en la captura |
| `curtido`, `ojeras`, `manchas` | sol y viento; el cansancio; las manchas de la edad. De 0 a 1 |
| `piel_mezcla`, `contraste`, `relieve`, `poros`, `grasa` | otra piel encima (`{"old_asian_male": .4}`), marcas y arrugas más o menos hondas, cuánto brilla la frente |
| `rubor`, `pecas`, `labios` | de 0 a 1; `labios` multiplica el color |
| `ojos`, `iris`, `ojo_blanco` | el dibujo de los paquetes, y los colores de verdad |
| `cejas_forma` | `grosor`, `arco`, `alto`, `interno` (la punta de adentro más arriba: tranquilo; más abajo: severo), `cola`, `desigual`, `juntas`, `ralas`, `fuerza`, `color` |
| `delineado`, `pestanas` | el kohl; la línea del párpado |
| `pelo_color`, `barba_color`, `canas`, `canas_barba` | |
| `linea` | `frente`, `entradas`, `nuca`, `patilla`: dónde nace el pelo. La usan la pintura y los mechones |
| `corto` | lo pintado en la cabeza. `peinado`: lo que va debajo de un peinado, ralo en el nacimiento. `tazon`: eso, y la nuca rapada. `rapado`, `motas`, `rizos`, `sakayaki` |
| `sombra_barba` | `{"completa": .4, "bigote": .8, "perilla": .5}`: hasta 0,45, la afeitada de ayer; más, pelos. Va también debajo de la barba de verdad, que nace de ahí |
| `cuerpo_de` | la foto de la piel del cuerpo, si no sirve la de la cara (la adulta africana trae un calzón pintado) |
| `peinado`, `barba_forma`, `bigote`, `adornos` | geometría: `estilo` es una función de `peinados.py`, y el resto, sus medidas. Uno o una lista |

Los `rasgos` también son del cuerpo: el soldado maya lleva `FUERTE` (`upperarm-muscle-incr`, `torso-vshape-incr`, `stomach-tone-incr`...), porque se le ve. Con `musculo` solo, en el esqueleto común queda flaco.

`base.pelo_y_cara` busca `pelo` y `barba`, que acá no están a propósito: esos nombres son los de los paquetes.

## Cómo está hecho el pelo
Tres capas: el cuero cabelludo **pintado** con las hebras en la dirección del peinado, y el borde ralo y desparejo; un **casquete** bajo, que tapa huecos; y los **mechones**, tiras de dos centímetros de ancho que nacen en la piel y se tapan como las tejas.
- El que hizo más camino va más arriba, y dos vecinos nunca a la misma altura (`capa`): si se cruzan, se ven parches.
- Un tramo cada dos centímetros. Más largos, la cabeza, que es curva, los corta por el medio.
- `mirar.py` cuenta los triángulos y avisa si alguno se pasa de 1.500, o de 350 el liviano.
- Un mechón más ancho que largo se ve como una escama: los del bigote van finos.
- Mirar siempre también la vista `juego`: con pocos mechones se pierde lo que dice de qué pueblo es (el mechón japonés, el rodete chino), y ahí van un poco más grandes.

- Tipo `motas` en una trenza (`trenzado`, los zulúes): los costados del dibujo van más oscuros, para que dos trenzas negras que se tocan se vean dos. Y el negro no va del todo negro (`#1c1613`): si no, no se ve ninguna.

## Qué pelo sirve de los paquetes
Se probaron los diez y las cinco barbas. Son peinados de hoy, de 1.000 a 10.400 triángulos cada uno, y las barbas se ven de alambre: no se usa ninguno.
