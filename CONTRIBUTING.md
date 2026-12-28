# Contributing

Found a bug? Open an [issue](https://github.com/waltervicari/seven-kingdoms-reborn/issues) and say what you were doing, your system and your graphics card. A saved game helps a lot. On Linux, saved games are in `~/.local/share/7kfans.com/7kaa`; on Windows, in `%APPDATA%\7kfans.com\7kaa`.

For code:

- The simulation must not change. `./sk probar simulacion` compares whole games with reference ones, and a different result breaks saved games and network play.
- The 3D side reads the simulation and never writes to it.
- Every new asset needs its line in `docs/LICENCIAS-ARTE.md`: only your own work, CC0, or a GPL-compatible licence.
- Comments are in Spanish. English is welcome in issues and pull requests.
