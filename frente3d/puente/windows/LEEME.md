# El puente en Windows

`make -f windows.mk` (lo llama `./sk instalador windows`) compila lo mismo que el `Makefile`, con mingw-w64, y deja `7ksim.dll` y `libpuente.windows.*.dll` en `../bin`.

- `compat/`: iconv y libintl chicos, para no bajar esas dos bibliotecas. El juego lee sus catálogos él mismo y sólo convierte a los cuatro ISO-8859 de sus letras. Lo usa también el 2D.
- `SDL.h`: los pocos tipos y cuentas de SDL que nombran las reglas. La simulación nunca llamó a SDL.
- `config.h`: lo que en Linux arma `configure`.
- `forzado.h`, `windows.h` y `sistema.cpp`: lo que en Linux hace `--wrap` en `sim/aislar.cpp`: cada ruta relativa va a la carpeta de los datos, sin cambiar la carpeta actual. Las rutas son UTF-8 (una carpeta de usuario puede tener tildes) y al sistema se le pide todo en su versión ancha.
- `ensayo/`: un Windows de mentira para compilar y correr en Linux las ramas `USE_WINDOWS` de las reglas: `make -f windows.mk ensayo` y después `obj/probar_sim`. No prueba `sistema.cpp`: de ése sólo mira que se deje leer.
