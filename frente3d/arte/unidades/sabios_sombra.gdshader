// Los dioses sabios vistos por el sol: como soldado_sombra.gdshader, y lo que se deshace deja de hacer sombra. Ver sabios.gdshaderinc. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode cull_disabled, unshaded;

#include "../normandos/huesos.gdshaderinc"

uniform float sube = 0.0;
varying flat float deshecho;
varying vec3 en_reposo;

void vertex() {
	mat4 m = piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM);
	deshecho = hueso_mezclado(0.0, INSTANCE_CUSTOM)[3].y;
	en_reposo = VERTEX;
	VERTEX = (m * vec4(VERTEX, 1.0)).xyz;
	NORMAL = normalize(mat3(m) * NORMAL);
}

void fragment() {
	vec3 p = floor(en_reposo * 14.0);
	if (deshecho > 0.001 && fract(sin(dot(p, vec3(12.99, 78.23, 37.72))) * 43758.5) < deshecho) {
		discard;
	}
}
