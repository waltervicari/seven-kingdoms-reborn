#!/bin/bash
# Simula los derrumbes de un edificio, repartidos en varios procesos. Uso: arte/armado/simular.sh arte/normandos/fuerte.py [procesos: 4] [nodos: todos]
#   arte/armado/simular.sh arte/normandos/pueblo.py 4 chica_arco,alta_tres        sólo esas dos casas
# Al final dice cuántos megas de la placa se llevan. Lo que sale queda en .sk/obra: lo que no cambió no se vuelve a simular, y después se corre el
# módulo del edificio como siempre (arte/normandos/construir.sh) y lo encuentra hecho. GPL-3.0-or-later. Parte de 7k-moderno.
B="${BLENDER:-blender}"
n=${2:-4}
sale=$(mktemp); trap 'rm -f "$sale"' EXIT
for v in $(seq 0 $((n - 1))); do      # BORRADOR: la oclusión no importa acá, y es lo que más tarda
	BORRADOR=1 OBRA_SOLO="$v/$n${3:+:$3}" nice "$B" --background --factory-startup -t 1 --python-exit-code 1 --python "$1" 2>&1 |
		grep -E "variante|derrumbe:|simulado|achicado|OJO|Error|error|File " | sed -u "s/^ */$v: /" | tee -a "$sale" &
done
wait
grep -q "Error\|error" "$sale" && { echo "falló"; exit 1; }
sed -n 's/.*achicado: .* cuadros, \([0-9.]*\) MB.*/\1/p' "$sale" | LC_ALL=C awk '{ s += $1 } END { printf "En la placa, los movimientos de %d derrumbes: %.2f MB. La cuenta entera, con las tablas, la da el módulo del edificio al terminar\n", NR, s }'
