// La sombra de un dios esculpido: su silueta, con el recorte de las plumas, y que se deshace con él. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode cull_disabled, unshaded;

#include "../normandos/huesos.gdshaderinc"

varying flat float se_fue;
varying vec3 quieto;

void vertex() {
	quieto = VERTEX;
	mat4 m = piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM);
	VERTEX = (m * vec4(VERTEX, 1.0)).xyz;
	se_fue = fract(INSTANCE_CUSTOM.w);
}

void fragment() {
	vec3 p = floor(quieto * 28.0);
	if (fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453) < se_fue * 1.15 - 0.05) {
		discard;
	}
}
