# La gente de las diez etnias

Nueve aspectos por etnia, hechos por código: un cuerpo, un vestuario por piezas y una tabla por etnia. Todos usan el esqueleto y los movimientos del soldado normando (`arte/normandos/soldado`, que no se toca: se importa).

```bash
arte/gente/construir.sh maya               # rehace maya: 1 o 2 minutos. RAPIDO=1 adelante para probar formas (no comitear)
arte/gente/construir.sh movimientos        # rehace los movimientos: 3 minutos
arte/gente/construir.sh                    # todo. Corrido dos veces da lo mismo, byte por byte
arte/gente/originales.py maya hoja.png     # sus dibujos de 1997, juntos: mapa, íconos, lámina y retrato
./sk godot revision_gente --nombre x -- --etnias=maya --nivel=cerca         # más opciones en revision_gente.gd
./sk probar gente                          # sin placa, menos de un minuto
```

| Archivo | Qué tiene |
|---|---|
| `etnias/NOMBRE.py` | **lo único que toca quien mejora una etnia** |
| `piezas.py` | `Pieza`, las formas (`anillos`, `cinta`, `barra`, `caja`, `manto_abierto`, `pano`), los pesos (`p_ropa`, `p_capa`…) y el cuerpo sin ropa: `torso`, `brazo`, `antebrazo`, `mano`, `pierna`, `pie`, `cabeza` |
| `vestuario.py` | ropa, armaduras, cabeza, escudos, armas y herramientas |
| `pinceles.py` | los materiales y las zonas donde se pintan |
| `movimientos.py` | cómo anda, pelea y tira cada uno |
| `coser.py`, `a_webp.py` | arma el `.glb`, hornea las texturas y las convierte |

Sale en `frente3d/arte/gente/`: `NOMBRE.glb` (18 mallas), cuatro texturas de 1024, `NOMBRE.tres`, y un `movimientos.glb` para todos. En la partida: `gente.gd` elige el aspecto, `tropa.gd` lo dibuja, `hornear_tropa.gd` lo prepara al importar.

## Vestir una etnia
En `etnias/NOMBRE.py`, además de `ASPECTOS`:
- `TEZ`: por cuánto se multiplica la piel, del más claro al más oscuro. `PELO`: hasta cuatro colores. `CON_BARBA`, `CON_BIGOTE`: qué parte los lleva.
- `ASPECTOS = {"minero": (maneras, [piezas])}`, con `soldado, general, rey, aldeano, constructor, minero, obrero, cientifico`. (`espia` quedó en los archivos y ya no se usa: un espía se ve como lo que finge ser.) Las listas se pueden anidar.

```python
faldellin = falda(tela("reino", [(ruedo(.018), CREMA)]), .400, .592, .128)      # la pintura, y después las medidas
"minero": (("hombro", "suelto"), [cuerpo, faldellin, vincha, de_minero()]),
```
**Maneras** (en orden: gana la primera que tenga el movimiento). Al andar: `arma` (colgando en la mano), `escudo_arma`, `asta`, `escudo_asta`, `libre`, `hombro`, `carga` (tablas), `rollo`. Al pelear: nada si lleva escudo, `suelto`, `dos` (asta a dos manos), `sable`. Al tirar: `arco`, `jabalina`, `ballesta`; sólo las cinco etnias de `Gente.TIRAN`.

**Piezas de `vestuario.py`**
- Tronco: `tunica` (corta o hasta el suelo), `falda`, `coraza`, `cinto`, `cuello`, `capa`, `capita`, `delantal`, `taparrabo`, `hombreras`.
- Cabeza: `casquete`, `copa`, `turbante`, `corona`, `cresta`, `cuernos`, `media_luna`, `penacho`, `pluma`, `capucha`, `velo`, `carrilleras`, `nasal`, `sombrero_cono`, `alas`, `tabla_de_corona`, `melena`, `rodete`, `barba`.
- Escudos: `escudo_redondo` (también a la espalda), `escudo_oval`.
- Armas: `asta`, `moharra`, `hoja_curva`, `hoja_hacha`, `maza_puas` y `puas`, `puno`, `guarda`, `arco_de_tiro`, `cuerda_de_arco`, `flecha`, `aljaba`, `vaina_al_cinto`, `puno_al_cinto`.
- Oficios completos: `de_constructor`, `de_minero`, `de_obrero`, `de_cientifico`, `de_espia`, `garrote`. Sueltos: `mazo`, `pico`, `tenazas`, `pieza_al_rojo`, `tablas`, `canasto`, `bulto`, `rollos`, `pliego`, `varas`.
- `Z.del_soldado("manto", "yelmo"...)`: las del soldado normando.

**Pinceles:** `tela`, `cuero`, `metal`, `piel`, `laminillas`, `escamas`, `pelaje`, `plumas`, `paja`, `madera`, `mineral`, `color`, `pelo`, `cara`. Se pintan por zonas: `ruedo`, `arriba`, `bordes`, `altura`, `delante`, `franjas`, `aros`, `bandolera`, `rombos`, `zigzag`, `manchas`, `ocelos`; se combinan con `y` y `menos`.

**Reglas**
- **El color del reino** es `"reino"`: por lo menos el 10 % de lo que se ve desde arriba (lo mide la prueba). Mejor en hombros, espalda y cabeza.
- A la cámara de juego una persona son unos 60 puntos y se la ve desde arriba: manda la cabeza, los hombros y lo que asoma. 0,02 es un punto.
- Dos piezas distintas no pueden llamarse igual; la misma pieza en varios aspectos ocupa textura una sola vez.
- Hasta 3.300 triángulos de cerca y 800 de lejos. Hoy el que más tiene llega a 3.196 y 800 (el general normando): los generales están al tope.
- El que mejora una etnia no toca los otros archivos: si a una pieza le falta algo, la copia a su `etnias/NOMBRE.py`.

## Lo que se ve y lo que se oculta
Rey y general, por el rango; el espía propio, por `UNIDAD_ESPIA`; los demás, por el oficio. La foto ya trae el oficio en 0 cuando el 2D no lo muestra: por eso **todo ajeno que no sea rey, general o soldado se ve como un aldeano**, también un espía. Es el mismo orden que el del ícono (`interfaz/marcas.gd`).

## Otra cosa que no sea gente
`Tropa` dibuja cualquier `.glb` con huesos: armas, barcos, caravana, monstruos, dioses. Hace falta:
1. **Un esqueleto**, y cada parte rígida pesada entera a su hueso (hasta cuatro por vértice).
2. Mallas `cerca` y `lejos` (sin `lejos`, usa la otra); si trae varios aspectos, `NOMBRE_cerca`, `NOMBRE_lejos`.
3. Movimientos con los nombres de siempre; alcanza con `quieto-loop`, `caminar-loop`, `atacar_1` y `morir` (`Tropa.SUPLENTES`). El golpe llega a los 0,355 s.
4. Un `.tres` al lado con el mismo nombre. Puede usar `gente_tropa.gdshader`: máscara roja = color del reino. Uno propio se tiene que llamar `ALGO_tropa.gdshader` e incluir `soldado_tropa.gdshaderinc`.
5. En su `.import`, `import_script/path="res://guiones/importar_tropa.gd"` (como lo hace `a_webp.py`): sin eso anda, pero se prepara al empezar la partida.
6. Anotarlo en `Entidades3D.TROPAS`, por forma. Hoy `_forma` da una sola "arma" y un solo "barco": hay que separarlas por `UNIDAD_TIPO`.

La segunda UV es opcional: U, la clase de pieza sobre 8 (`gente.gdshaderinc`); V, 1 si no hace falta en la sombra. La mancha en el suelo sale sola si hay huesos `pie_d`, `pie_i`, `punta_d`, `punta_i`, `cadera` y `cabeza`.

**Si cambia `hornear_tropa.gd`,** Godot no se entera de que tiene que volver a importar los `.glb`: hay que borrar `frente3d/.godot/imported/*.glb-*` de esta carpeta y correr `./sk godot ... --importar`.

## Para la segunda vuelta
- **El rojo es también un color de reino.** Confunden el rey normando (túnica roja), el rey chino y el mogol, y el peto del general japonés: pasarlos a otro color.
- El color del reino se mide de los cuatro lados. De frente, algunos lo muestran poco: `./sk probar gente` dice cuáles.
- Todos golpean en el mismo tiempo (7/12 s), y en el 2D el golpe de cada etnia dura de 3 a 9 cuadros. Los golpes especiales (vikingo, japonés, griego, mogol) se ven como los comunes.
- La cuerda del arco no se estira. El persa no se arrodilla para tirar.
- La lanza zulú se va de la mano a los 0,60 s; el proyectil es una flecha.
- La guarnición de la propuesta (`guarnicion.gd`) sigue siendo normanda.
- Cuando se retome G-10 (`gestos.gd`): mezcla poses en `huesos.gdshaderinc`, que ya comparten todos; tiene que tomar la tropa nueva cuando alguien cambia de aspecto, y correr `construir.sh movimientos` para que todos ganen los pasos nuevos.
