# Lo que el 3D calcula en cada cuadro, en Rust

Acá, cómo se usa y cómo se suma una pieza.

## Usarlo
- `./sk compilar` (y todo lo que abre Godot) lo compila y deja en `frente3d/bin/rapido/`: `librapido.so` y `rapido.gdextension`. Lo intermedio, en `.sk/rust3d` (600 MB). La primera vez, un minuto y medio; después de cambiar algo, unos 35 segundos. No baja nada de internet.
- Sin Rust en la PC, o sin la biblioteca, el juego usa las cuentas de los guiones y no dice nada. Para probar lo de Rust, acá: `env SK_A_LA_VEZ=2 ./sk probar partida3d` (sin `SK_A_LA_VEZ`, a esta PC no le alcanza la memoria).
- Se elige al arrancar, después de `--`: `--cuentas=guion`, `--cuentas=rust` o `--cuentas=las_dos` (o `SK_CUENTAS=`). Con las dos se ve la del guion, y cada número distinto se avisa con cuadro, unidad y qué número es. Sin decir nada, van en Rust sólo las piezas de la lista `DE_FABRICA`, en `guiones/rapido.gd`.
- `./sk probar rapido` (un minuto): cuatro partidas (de todo, guerra, ciudad y nieve) con las dos a la par; las mismas con cada una por su lado, comparando todo lo que va a la placa; y una con un error a propósito, que tiene que encontrar.
- **Para repartir:** el instalador tiene que copiarla, que sola no va: la carpeta `bin/rapido` entera, al lado del programa, con ese nombre. En Windows, `rapido.dll` en vez del `.so`; falta la parte de Rust para Windows, y mientras tanto anda con los guiones. Sumar a las licencias la MPL 2.0 de `godot` y las MIT o Apache 2.0 de lo que usa.

## Sumar una pieza
Un archivo `.rs` y un guion por pieza: dos personas en dos piezas sólo comparten un renglón de `lib.rs`.

1. **Medí primero** en qué se va el tiempo. Cruzar de un lado al otro cuesta: una llamada por cuadro con todo junto gana; una por unidad, casi nada.
2. `src/PIEZA.rs`, con su clase `#[derive(GodotClass)] #[class(init, base = RefCounted)]`, y `mod PIEZA;` en `lib.rs`. Las cuentas de Godot (`wrapf`, `fposmod`, `lerp`...) están en `cuentas.rs`.
3. `guiones/PIEZA_rapido.gd`, el lado de Godot. Pide la clase con `Rapido.pieza(&"Pieza")`: si da `null`, se sigue como siempre. **Nunca nombrar la clase de Rust en un guion:** sin la biblioteca no compilaría.
4. En el guion de siempre, las llamadas justas. Con `Rapido.RUST` manda la pieza; con `Rapido.LAS_DOS` se hacen las dos y se pasa todo por `Rapido.comparar(qué, cuadro, quién, del_guion, de_rust)`.
5. Sumala a `guiones/probar_rapido.gd`: `_huella()` tiene que incluir lo que la pieza manda a dibujar.
6. Mientras se hace, sólo corre si se la pide. Para que sea la de fábrica, se suma a la lista `DE_FABRICA` de `guiones/rapido.gd` cuando da igual y no es más lenta (`--prueba=rapido --cuentas=rust --medir --lugares="nombre=x,z,ancho;..."`, que alterna las dos en la misma partida; con `--velocidad=60`, una foto por cuadro).

**Para que dé igual hasta el último decimal:** en GDScript un número suelto es de 64 bits, y lo de adentro de `Vector2`, `Vector3`, `Color` y `PackedFloat32Array`, de 32. Hay que convertir en el mismo lugar y sumar en el mismo orden. Un arreglo que cruza se copia: lo que Rust le escribe no se ve del otro lado; un `Dictionary` sí.

## Las piezas
| Pieza | Qué hace | Qué reemplaza |
|---|---|---|
| `ubicar.rs`, `ubicar_rapido.gd` | dónde se ve cada persona en pie, su pose y su fila para la placa | `Entidades3D`: la vuelta de `dibujar()`, `_poner_ser()` y `_poner_soldado()`; `Gestos` entero; `Pelea3D.sacudida()` |
| `marcas.rs`, `marcas_rapido.gd` | dónde va la marca de cada unidad (vida e insignia), de qué tamaño, y dibujarla cuando cambia | `MarcasInterfaz._poner_unidades()`, `_leer()`, `_dibujar_barra()`, `_dibujar_rango()` y `_estirar_rango()`; de `CoronillaInterfaz`, lo que se hace en cada cuadro |
| `minimapa.rs` | los puntos de cada foto y sus íconos, que manda a dibujar de a todos | `Minimapa3D`: `_leer_puntos()`, `_poner_iconos()`, `_chico()`, `_lugar()`, `_en_pixeles()` |
| `mapa.rs` | qué sectores se siembran y cuáles se borran al mover la cámara | `Mapa3DVegetacion._que_sembrar()` |

Estas dos no tienen guion aparte: son dos o tres llamadas, en `minimapa3d.gd` y `mapa3d_vegetacion.gd`. Con Rust, `Minimapa3D._puntos` está vacío: los lugares se piden con `lugares()`. Se miden con la placa: `--prueba=rapido --cuentas=rust --medir_mapa`.

Lo de `ubicar` que hay que saber:
- El que cae, los monstruos, los barcos, las armas y los dioses siguen en el guion. Al que cae se le devuelve todo por donde iba (`soltar()`).
- Mientras Rust mueve a alguien, sus `visto_en`, `rumbo`, `clip` y su `gesto` no se actualizan solos: el que los lea llama antes a `s.al_dia()`.
- Una `Lucha` nueva de una persona se crea con `Pelea3D.nueva_lucha()`, y el que le cambie el cuerpo, la vida o el tiro la suma a `ubicar.cambian`: así Rust se entera.
- Mientras estén las dos versiones, lo que se cambie en `gestos.gd` o en `_poner_soldado()` se cambia en `ubicar.rs`.

Lo de `marcas`:
- Toma a las personas en pie directo de `Ubicar`, adentro de Rust: por eso, si a la gente la ubican los guiones, las marcas también van con los guiones. Caravanas, armas, barcos y monstruos le llegan juntos en una tira.
- La prueba que mire las marcas pide `marcas.de_unidades()`; `_marcas` está vacío cuando manda Rust.
- Nombres de pueblos, vida de edificios, rutas, `suelo.gd` e `indice.gd` siguen en los guiones: se midieron y no valía.
- Medir: `--prueba=marcas --cuentas=rust --lugares="nombre=x,z,ancho;..."`, que alterna las dos. Con `--iguales` y `--fixed-fps 60`, compara lo que se dibuja, píxel por píxel. Las dos necesitan la placa.
