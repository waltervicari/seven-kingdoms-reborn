#!/bin/bash
# Rehace las láminas de los menús con los modelos de hoy: arte/laminas/construir.sh [grupo...]      (sin nada, todas)
#   enciclopedia1 ... enciclopedia8, final, salon, escenarios, lecciones
#   botones: las fotos de «Construir», las armas y los barcos (guiones/fotos_botones.gd). REINOS=1 adelante, un solo color, para probar. SOLO="edificio6 edificio6_etnia3 canon",
#   nada más que ésas. Al agregar un edificio, o la variante de una etnia, alcanza con correr «construir.sh botones»: toma lo que haya en escenas/edificios
#   Muchas de una vez, en otra PC: un solo trabajo que las reparte adentro, y de vuelta sólo lo terminado. Las de los siete comunes de las diez etnias, sin rehacer las demás:
#     SOLO="$(ls frente3d/escenas/edificios | sed -n 's/^\(edificio[2-46-9]_etnia.*\)\.tscn$/\1/p' | paste -sd' ')"
#     (SALE, vacía: lo que ya está ahí no se saca de nuevo)
#     oficina.sh foto COPIA env JUNTAS=8 SOLO="$SOLO" SALE=$PWD/.sk/laminas arte/laminas/construir.sh botones && oficina.sh traer COPIA frente3d/arte/interfaz/edificios
#   (el salón tiene otras dos propuestas en laminas.gd: --cuales=salon:1 y salon:2)
# CON=camello adelante: sólo las que lo muestren, y queda dicho cuáles son (LISTA=1: nada más que decirlo); CON=gente, las que tienen gente, CON=mandos_y_oficios, las de los reyes, los generales y los de un oficio, y CON=isis, o el nombre de otro en guiones/unidades.gd, las suyas. Hay que correrlo cuando cambian un edificio, un dios, un monstruo o la gente. Las saca guiones/laminas.gd, de a pocas porque ./sk godot corta al minuto y medio, y
# quedan en frente3d/arte/laminas. GPL-3.0-or-later. Parte de 7k-moderno.
cd "$(dirname "$0")/../.."
SALE=${SALE:-$PWD/capturas/laminas/${VEZ:=$(date +%m%d%H%M)}}      # VEZ=... adelante, para seguir con una que quedó por la mitad
mkdir -p "$SALE"; rm -f "$SALE/mal.txt"
E='--sim={"semilla":124,"reinos":7,"dificultad":4}'
de_a_pocas() {      # espera su lugar, que se libera al terminar: cada una son dos gigas. JUNTAS=8 adelante, para más de cuatro a la vez
	local turno k
	while :; do for k in $(seq ${JUNTAS:-4}); do exec {turno}> "$SALE/.turno$k"; flock -n $turno && return; exec {turno}>&-; done; sleep 1; done
}
una() {      # tamaño, cuáles, y lo demás
	local tamano=$1 cuales=$2; shift 2
	de_a_pocas
	$TURNO ./sk godot partida3d --nombre .laminas-$RANDOM --tamano $tamano --cuadros 200000 -- "$E" --hasta=7700 --velocidad=0 --calidad=maxima --prueba=laminas --carpeta="$SALE" "--cuales=$cuales" "--hechas=$( (ls "$SALE" | sed 's/\.png$//'; cat "$SALE/no_hay.txt" 2>/dev/null) | paste -sd,)" ${CON:+--con=$CON} ${LISTA:+--lista} "$@" 2>&1 | tee >(grep -E "^LAMINA MAL" >> "$SALE/mal.txt") >(sed -n 's/^LAMINA \(.*\), .*: no hay$/\1/p' >> "$SALE/no_hay.txt") | grep -E "^LAMINA |SCRIPT ERROR|SHADER ERROR"
}
botones() {
	local REINOS=${REINOS:-1,2,3,4,5,6,7}
	mkdir -p "$SALE/botones"
	local todos=($SOLO) que=() k q r falta
	[ ${#todos[@]} -eq 0 ] && todos=($(ls frente3d/escenas/edificios | sed -n 's/^\(edificio[1-9]\(_.*\)\?\)\.tscn$/\1/p') catapulta balista canon puercoespin lanzallamas unicornio mercante transporte carabela galeon)
	for q in "${todos[@]}"; do      # las que están completas no se piden de nuevo
		falta=""
		case $q in
			edificio*) for r in ${REINOS//,/ } sombra; do [ -f "$SALE/botones/${q}_${r/#[1-7]/r$r}.png" ] || falta=1; done ;;
			mercante | transporte | carabela | galeon) [ -f "$SALE/botones/$q.png" ] || falta=1 ;;
			*) [ -f "$SALE/botones/$q.png" ] && [ -f "$SALE/botones/${q}_sombra.png" ] || falta=1 ;;
		esac
		[ -n "$falta" ] && que+=("$q")
	done
	for ((k = 0; k < ${#que[@]}; k += 3)); do
		{ de_a_pocas; $TURNO ./sk godot fotos_botones --nombre .botones-$RANDOM --tamano 640x360 --cuadros 200000 -- --carpeta="$SALE/botones" "--cuales=$(IFS=,; echo "${que[*]:k:3}")" --reinos=$REINOS \
			"--hechas=$(ls "$SALE/botones" | sed 's/\.png$//' | paste -sd,)" 2>&1 | grep -E "^FOTO |^ERROR: [^G]|SCRIPT ERROR|SHADER ERROR"; } &
	done
}
todas() { local clase=$1 hasta=$2 de=1 l k; while [ $de -le $hasta ]; do l=""; for ((k = de; k < de + 4 && k <= hasta; k++)); do l+="$clase:$k,"; done; una 1228x1152 "${l%,}" & de=$((de + 4)); done; }
[ $# -eq 0 ] && set -- enciclopedia{1,2,3,4,5,6,7,8} final salon escenarios lecciones botones
for pasada in $(seq ${PASADAS:-3}); do rm -f "$SALE/mal.txt"      # la que ya está no se repite
for q in "$@"; do
	case $q in
		enciclopedia1 | enciclopedia5 | enciclopedia6) todas ${q: -1} 10 ;;
		enciclopedia2) todas 2 6 ;;
		enciclopedia3) todas 3 4 ;;
		enciclopedia4) todas 4 7
			# el puerto necesita una costa: el de la partida de ejemplo
			mkdir -p .sk/menus; gzip -dc pruebas/recorrido/ELEN_001.SAV.gz > .sk/menus/EJEMPLO.SAV
			una 1228x1152 4:8 "--sim={\"partida\":\"$PWD/.sk/menus/EJEMPLO.SAV\"}" --hasta=0 & ;;
		enciclopedia7) todas 7 13 ;;
		enciclopedia8) for k in 1 2 3 4; do una 1228x1152 8:$k & done ;;
		final) una 2560x1440 final:0,final:1,final:2,final:3 & una 2560x1440 final:4,final:5,final:6,final:7 & una 2560x1440 final:8,final:9,final:10 & ;;
		salon) for t in 1920x1440 2304x1440 2560x1440 3360x1440; do una $t salon & done ;;      # una por forma de pantalla
		escenarios) for ((k = 1; k <= 38; k += 3)); do una 2220x372 escenarios --desde=$k --hasta_cual=$((k + 2)) & done ;;
		lecciones) for ((k = 1; k <= 13; k += 4)); do una 2220x372 lecciones --desde=$k --hasta_cual=$((k + 3)) & done ;;
		botones) botones ;;
	esac
done
wait
done
sleep 1; [ -s "$SALE/mal.txt" ] && { echo "Hay láminas que no se guardaron:"; sort -u "$SALE/mal.txt"; }
if [ -d "$SALE/botones" ]; then
	python3 arte/laminas/botones.py "$SALE/botones" | tee "$SALE/botones.txt"
	python3 arte/interfaz/retratos/marco.py $(sed -n 's/^icono //p' "$SALE/botones.txt")
fi
ls "$SALE"/*.png > /dev/null 2>&1 && python3 arte/laminas/a_webp.py "$SALE"
[ ! -s "$SALE/mal.txt" ]
