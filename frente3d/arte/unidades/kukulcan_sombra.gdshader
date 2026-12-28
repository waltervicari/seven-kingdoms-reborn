// La sombra de Kukulcán: su silueta, que se deshace con él. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode cull_disabled, unshaded;

#include "../normandos/huesos.gdshaderinc"
#include "kukulcan_deshace.gdshaderinc"

varying flat float se_fue;
varying vec3 quieto;

void vertex() {
	quieto = VERTEX;
	se_fue = hueso_mezclado(0.0, INSTANCE_CUSTOM)[3].y;
	VERTEX = (piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM) * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	if (se_fue > 0.0 && aguanta(quieto) < se_fue) {
		discard;
	}
}
