// La sombra de Isis: su silueta, que se deshace con ella (el hueso aaa_luz; ver isis.gdshaderinc). GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode cull_disabled, unshaded;

#include "../normandos/huesos.gdshaderinc"

varying flat float se_fue;
varying vec3 quieto;

void vertex() {
	quieto = VERTEX;
	mat4 m = piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM);
	se_fue = hueso_mezclado(0.0, INSTANCE_CUSTOM)[3].y;
	VERTEX = (m * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	if (se_fue > 0.0 && fract(sin(dot(floor(quieto * 28.0), vec3(127.1, 311.7, 74.7))) * 43758.5453) < se_fue) {
		discard;
	}
}
