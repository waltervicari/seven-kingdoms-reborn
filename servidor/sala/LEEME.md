# El servidor de la sala: jugar por Internet

Un Worker de Cloudflare con un solo Durable Object. Lleva la lista de partidas, las contraseñas y los mensajes de cada partida, y guarda lo que hace falta para que otros la miren con dos minutos de atraso. No sabe nada del juego: cada PC corre la partida entera, como en la red local, y acá sólo pasan las órdenes.

- `sala.js`: el servidor. Arriba está explicado cada mensaje.
- `wrangler.jsonc`: cómo se instala. Sin la cuenta ni la llave.
- `probar.mjs`: lo prueba solo. `./sk probar internet` lo prueba además con partidas de verdad.

Del lado del juego: `juego/include/Relay.h` (el orden, y qué se manda de nuevo tras un corte), `frente3d/puente/sim/red.cpp` (`red_por_internet`) y `frente3d/guiones/interfaz/internet.gd` (la conexión, en un hilo).

## Correrlo en esta PC

Hace falta Node y Wrangler, en `~/.local/share/7k-moderno/cloudflare` (`npm install wrangler` ahí).

    cd servidor/sala
    ~/.local/share/7k-moderno/cloudflare/node_modules/.bin/wrangler dev --local --port 8791
    ./sk ver3d partida3d --sala=ws://127.0.0.1:8791/sala

## Ponerlo en Internet

La llave va en `CLOUDFLARE_API_TOKEN`, sólo con permiso para Workers, y el número de cuenta en `CLOUDFLARE_ACCOUNT_ID`. Nunca en el repositorio.

    wrangler deploy

La dirección, `7kreborn.vicari.ar`, se le puso una sola vez en el panel de Cloudflare (el Worker, pestaña Dominios); `wrangler deploy` no la toca. El juego la tiene en `internet.gd`, `DIRECCION`.

## Límites

Con el plan gratuito son 100 000 pedidos por día, y cada 20 mensajes cuentan como uno. Cada jugador manda un mensaje por paso, y a la velocidad normal son unos 12 por segundo. Al llegar a 85 000 no deja crear partidas nuevas, y las que están siguen. Una misma dirección no puede gastar más de 50 000: ahí se la corta hasta el otro día, para que nadie solo deje a los demás sin jugar. De cada partida se guardan hasta 200 MB para mirarla; si se pasa, o si se acabó lo que se puede escribir por día, la partida sigue pero ya no se mira. Con todo esto, lo peor que puede hacer alguien de afuera es que no se pueda jugar por Internet hasta el otro día: en el plan gratuito no hay nada que se cobre. Por qué es un solo objeto para todo: los objetos se pagan por tiempo prendidos, y uno solo prendido el día entero entra en lo gratuito; uno por partida, no.

Desde una misma dirección se aceptan 12 conexiones y 4 partidas.

No se guarda la dirección de nadie, y las contraseñas se guardan cifradas. Al terminar una partida se borra todo.
