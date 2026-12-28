# Referencia ampliada de la simulación

Una tabla por partida, comprimida. Cada renglón es un momento (cada 10 cuadros, un día de juego) y cada columna, una suma de comprobación de una parte del estado: mapa, clima, sitios, tecnologías, unidades... La escribe el juego con `-teststate` (`juego/src/StateHash.cpp`) y la compara `./sk probar simulacion`, que dice qué parte cambió primero y entre qué cuadros. El renglón 0 es antes del primer cuadro: el mapa recién generado.

- Se crearon el 2026-12-24 con la simulación de siempre, antes de separar el dibujo (G-01). Las cuatro de 3 reinos son las mismas partidas que las de `pruebas/referencia/`.
- `persona-*` tienen el reino de una persona que no da órdenes: niebla, mapa por explorar y contactos entre reinos.
- `./sk crear-referencia` crea las que falten (la lista es `PARTIDAS_DE_REFERENCIA`, en `sk`), después de comprobar que dos corridas dan lo mismo. **Nunca pisa una que existe**: reemplazarla es aceptar otra simulación, y eso se decide aparte.
- Para mirar una: `zcat 7-reinos-dificil-7.tsv.gz | column -t | less -S`
- Las sumas se calculan sobre lo mismo que guarda una partida. Si una tarea aprobada cambia el formato de las partidas guardadas, también cambian, aunque la simulación sea igual.
