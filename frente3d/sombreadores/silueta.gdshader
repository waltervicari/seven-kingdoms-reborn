// La silueta de lo tapado, para lo que se mueve con huesos y no es una persona de arte/personas. Ver silueta.gdshaderinc. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
#include "silueta.gdshaderinc"
#include "res://arte/normandos/huesos.gdshaderinc"

uniform vec2 muere = vec2(-9.0);      // en qué filas está cayendo o caído: los muertos no se marcan

void vertex() {
	pinta = color_de_silueta(COLOR.rgb);
	bool no = (INSTANCE_CUSTOM.x >= muere.x && INSTANCE_CUSTOM.x <= muere.y) || afuera_de_la_pantalla(MODELVIEW_MATRIX, PROJECTION_MATRIX);
	se_marca = no ? 0.0 : cuanto_se_marca(MODELVIEW_MATRIX, PROJECTION_MATRIX, INV_PROJECTION_MATRIX);
	if (se_marca <= 0.0) {
		POSITION = vec4(0.0, 0.0, 0.0, 1.0);
	} else {
		mat4 m = piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM);
		orilla = de_costado(mat3(m) * NORMAL, MODELVIEW_MATRIX);
		POSITION = silueta((m * vec4(VERTEX, 1.0)).xyz, mat3(m) * NORMAL, MODELVIEW_MATRIX, PROJECTION_MATRIX, VIEWPORT_SIZE);
	}
}

void fragment() {
	ALBEDO = pinta;
	ALPHA = opacidad();
}
