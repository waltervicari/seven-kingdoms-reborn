# Building

The build runs on Linux (tested on Ubuntu 24.04), and also makes the Windows version. Run `./sk ayuda` for every command and `./sk COMMAND -h` for its options.

## The game

1. `./sk revisar` lists missing packages. Install them with your package manager.
2. `./sk motor` installs Godot 4.8 and godot-cpp in `~/.local/share/7k-moderno`, with checksums. Nothing is installed system-wide.
3. `./sk compilar` builds the original game and the translations.
4. `./sk puente` builds the C++ bridge.
5. `./sk ver3d` opens the game. The first time, Godot imports the models and textures, which takes several minutes.

Rust is optional for development: without it, scripts do the same work more slowly. To use it, put a toolchain in `~/.local/share/7k-moderno/rust`; see [frente3d/rust/LEEME.md](frente3d/rust/LEEME.md).

## Tests

```bash
./sk probar rapido                        # what is written in Rust against the scripts
./sk probar simulacion                    # reference games, which must come out identical
./sk probar todo                          # everything; it takes long and needs a graphics card
python3 pruebas/actualizador/probar.py    # updates: download, signature, and that nothing breaks when something fails
```

## Installers

```bash
./sk instalador linux
./sk instalador windows     # needs MinGW-w64 and NSIS; it says what is missing
```

They end up in `instaladores/`.

## Publishing a version

1. Change `config/version` in `frente3d/project.godot`.
2. Say what is new in `docs/novedades/VERSION.json`, in one or two lines per language.
3. Build both installers.
4. `python3 herramientas/instalador/publicar.py preparar` makes small updates from the last three versions and signs the notice the game reads.
5. `python3 herramientas/instalador/publicar.py subir` uploads everything. Installed games see the new version the next time they are opened.

Signing needs the private key, which is never in this repository.
