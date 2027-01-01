# Seven Kingdoms: Ancient Adversaries Reborn

*[Español](README.es.md)*

The 1997 real-time strategy classic, in 3D. The rules, the computer players and the economy are those of the original game; the world, the people, the buildings, the menus and the panels are new.

![A Japanese town](docs/fotos/ciudad.jpg)

| | |
|---|---|
| ![Battle](docs/fotos/batalla.jpg) | ![A summoned god](docs/fotos/dioses.jpg) |
| ![Mogul town](docs/fotos/mogoles.jpg) | ![Main menu](docs/fotos/menu.jpg) |

## Download

Get it from **[Releases](https://github.com/waltervicari/seven-kingdoms-reborn/releases/latest)**. One file, about 1.5 GB, no administrator rights needed.

- **Windows 10 or 11, 64-bit:** open the `.exe`. It is not signed, so Windows may show a warning first: *More info → Run anyway*.
- **Linux, 64-bit:** make the file executable and open it, or run `sh seven-kingdoms-ancient-adversaries-reborn-linux`.
- **Linux Mint 22, Ubuntu 24.04 or Debian 13, and newer:** you can use the `.deb` instead. Double-click it, or run `sudo apt install ./seven-kingdoms-reborn_*_amd64.deb`. It asks for your password and adds this page to your software sources, so new versions arrive with your system updates. Each one downloads the whole game again, about 1.4 GB.

You need a graphics card with Vulkan. There are four quality levels, and the game picks one by measuring your PC.

When a new version comes out, the main menu shows a button. If you accept, the game downloads only what changed and restarts. Updates are signed and checked before anything is replaced, and your saved games stay where they are. You can turn this off under *Options → Graphics quality*.

## What is in it

- Ten nations, each with its own houses, buildings, clothing and faces, plus their gods, the monsters and their lairs.
- Buildings go up in stages and collapse when they are destroyed.
- Every menu, panel, report and encyclopedia page, in the style of the original.
- English, Spanish, German, French, Italian, Polish, Brazilian Portuguese, Russian and Esperanto.
- Opens saved games of the original 2.15.7.

- Internet games, with a list of games to join or watch and optional passwords.
- Local network games for up to seven people, with Windows and Linux together. Everyone needs the same version, and UDP ports 19255 and 19383 open.

**Known limits of this version:** the original 2D view (from the options menu) is only in the Linux version. The original music has a separate licence and is not included; if you have it, copy its `MUSIC` folder next to your saved games and the game will play it.

## Build it

On Ubuntu 24.04 or similar. Everything goes through one tool, `./sk` (its help and the code comments are in Spanish).

```bash
./sk revisar      # tells you which packages are missing
./sk motor        # downloads Godot 4.8 and godot-cpp from their official pages
./sk compilar     # the game
./sk puente       # the link between the game and Godot
./sk ver3d        # play
```

Details, tests and installers: [BUILDING.md](BUILDING.md).

## How it is made

| Folder | |
|---|---|
| `juego/` | the original game in C++ (2.15.7), with its data |
| `frente3d/` | the 3D side: Godot 4.8 scenes and scripts, the C++ bridge (`puente/`) and the parts that run every frame in Rust (`rust/`) |
| `arte/` | the programs that make the models, textures and menus, mostly with Blender |
| `herramientas/` | installers, updates, languages and other tools |
| `pruebas/` | automatic tests, with reference games that must come out identical |
| `docs/` | how the original code works, file formats, visual guide, and the origin and licence of every asset |

The 3D side only *reads* the simulation. Orders go in through the same path as in the original, so a game played in 3D gives exactly the same result as in 2D.

## Credits

**Reborn version: Walter Vicari** · [walter.vicari.ar](https://walter.vicari.ar)

Original game: Trevor Chan and Enlight Software, 1997. Enlight released it under the GPL in 2009, and the [7kfans](https://7kfans.com) community has kept it alive since. This version is built on their 2.15.7. The full list of authors is in the game's credits and in [`juego/`](juego/).

## Licence

New code and art: GPL-3.0-or-later. Original code: GPL-2.0-or-later. Original data: GPL-2.0. More in [LICENSES.md](LICENSES.md).

*Seven Kingdoms* is a trademark of Enlight Software. This project is not made or endorsed by Enlight.
