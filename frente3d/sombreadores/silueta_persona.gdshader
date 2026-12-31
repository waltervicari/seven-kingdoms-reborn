// La silueta de lo tapado, para las personas: cada una con su cara y su sombrero, como en arte/personas/persona_sombra.gdshader. Ver silueta.gdshaderinc.
// GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
#include "silueta.gdshaderinc"
#include "res://arte/personas/personas.gdshaderinc"

uniform vec2 muere = vec2(-9.0);

void vertex() {
	pinta = color_de_silueta(COLOR.rgb);
	bool no = (fila_de(INSTANCE_CUSTOM.x) >= muere.x && fila_de(INSTANCE_CUSTOM.x) <= muere.y) || sobra(floor(UV2.x * 8.0 + 0.5), COLOR.a) || afuera_de_la_pantalla(MODELVIEW_MATRIX, PROJECTION_MATRIX);
	se_marca = no ? 0.0 : cuanto_se_marca(MODELVIEW_MATRIX, PROJECTION_MATRIX, INV_PROJECTION_MATRIX);
	if (se_marca <= 0.0) {
		POSITION = vec4(0.0, 0.0, 0.0, 1.0);
	} else {
		int otra = cual_otra(COLOR.a);
		vec3 donde = VERTEX + (otra == 0 ? vec3(0.0) : otra == 1 ? CUSTOM2.xyz : CUSTOM3.xyz);
		mat4 m = piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM);
		orilla = de_costado(mat3(m) * NORMAL, MODELVIEW_MATRIX);
		POSITION = silueta((m * vec4(donde, 1.0)).xyz, mat3(m) * NORMAL, MODELVIEW_MATRIX, PROJECTION_MATRIX, VIEWPORT_SIZE);
	}
}

void fragment() {
	ALBEDO = pinta;
	ALPHA = opacidad();
}
