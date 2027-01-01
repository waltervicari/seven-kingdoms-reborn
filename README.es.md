# Seven Kingdoms: Ancient Adversaries Reborn

*[English](README.md)*

El clásico de estrategia en tiempo real de 1997, en 3D. Las reglas, la computadora y la economía son las del juego original; el mundo, la gente, los edificios, los menús y los paneles son nuevos.

![Un pueblo japonés](docs/fotos/ciudad.jpg)

| | |
|---|---|
| ![Batalla](docs/fotos/batalla.jpg) | ![Un dios invocado](docs/fotos/dioses.jpg) |
| ![Pueblo mogol](docs/fotos/mogoles.jpg) | ![Menú principal](docs/fotos/menu.jpg) |

## Descargar

Está en **[Releases](https://github.com/waltervicari/seven-kingdoms-reborn/releases/latest)**. Es un solo archivo, de alrededor de 1,5 GB, y no hace falta ser administrador.

- **Windows 10 u 11 de 64 bits:** abre el `.exe`. No está firmado, así que Windows puede avisar antes: *Más información → Ejecutar de todas formas*.
- **Linux de 64 bits:** dale permiso de ejecución y ábrelo, o usa `sh seven-kingdoms-ancient-adversaries-reborn-linux`.
- **Linux Mint 22, Ubuntu 24.04 o Debian 13, y más nuevos:** también sirve el `.deb`. Doble clic, o `sudo apt install ./seven-kingdoms-reborn_*_amd64.deb`. Pide la contraseña y agrega esta página a las fuentes de programas: las versiones nuevas llegan con las actualizaciones del sistema. Cada una baja el juego entero, unos 1,4 GB.

Hace falta una placa de video con Vulkan. Hay cuatro niveles de calidad, y el juego elige uno midiendo tu PC.

Cuando sale una versión nueva, aparece un botón en el menú principal. Si aceptas, el juego baja sólo lo que cambió y se reinicia. Las actualizaciones van firmadas y se comprueban antes de cambiar nada, y las partidas guardadas quedan donde están. Se puede apagar en *Opciones → Calidad gráfica*.

## Qué trae

- Diez naciones, cada una con sus casas, sus edificios, su ropa y sus caras, y además sus dioses, los monstruos y sus guaridas.
- Los edificios se levantan por etapas y se derrumban al destruirlos.
- Todos los menús, paneles, informes y páginas de la enciclopedia, con el estilo del original.
- Español, inglés, alemán, francés, polaco, italiano, portugués de Brasil, ruso y esperanto.
- Abre las partidas guardadas del original 2.15.7.

- Partidas por Internet, con una lista para unirse o mirar y contraseña si se quiere.
- Partidas en red local para hasta siete personas, con Windows y Linux juntos. Todos necesitan la misma versión, y los puertos UDP 19255 y 19383 abiertos.

**Lo que falta en esta versión:** la vista original en 2D (desde las opciones) está sólo en la versión de Linux. La música original tiene otra licencia y no viene; si la tienes, copia su carpeta `MUSIC` junto a tus partidas guardadas y el juego la usa.

## Compilarlo

En Ubuntu 24.04 o parecido. Todo pasa por una sola herramienta, `./sk`.

```bash
./sk revisar      # dice qué paquetes faltan
./sk motor        # baja Godot 4.8 y godot-cpp de sus páginas oficiales
./sk compilar     # el juego
./sk puente       # lo que une el juego con Godot
./sk ver3d        # jugar
```

Los detalles, las pruebas y los instaladores están en [BUILDING.md](BUILDING.md) (en inglés).

## Cómo está hecho

| Carpeta | |
|---|---|
| `juego/` | el juego original en C++ (2.15.7), con sus datos |
| `frente3d/` | el 3D: escenas y guiones de Godot 4.8, el puente en C++ (`puente/`) y, en Rust, lo que corre en cada cuadro (`rust/`) |
| `arte/` | los programas que hacen los modelos, las texturas y los menús, casi todos con Blender |
| `herramientas/` | instaladores, actualizaciones, idiomas y otras herramientas |
| `pruebas/` | pruebas automáticas, con partidas de referencia que tienen que salir idénticas |
| `docs/` | cómo funciona el código original, los formatos, la guía visual, y el origen y la licencia de cada recurso |

El 3D sólo *lee* la simulación. Las órdenes entran por el mismo camino que en el original, así que una partida jugada en 3D da exactamente lo mismo que en 2D.

## Créditos

**Versión Reborn: Walter Vicari** · [walter.vicari.ar](https://walter.vicari.ar)

Juego original: Trevor Chan y Enlight Software, 1997. Enlight lo liberó con licencia GPL en 2009, y desde entonces lo mantiene la comunidad de [7kfans](https://7kfans.com). Esta versión parte de su 2.15.7. La lista completa de autores está en los créditos del juego y en [`juego/`](juego/).

## Licencia

Código y arte nuevos: GPL-3.0-or-later. Código original: GPL-2.0-or-later. Datos originales: GPL-2.0. Más en [LICENSES.md](LICENSES.md).

*Seven Kingdoms* es marca de Enlight Software. Este proyecto no es de Enlight ni tiene su respaldo.
