// La silueta de lo tapado, para lo que todavía es un marcador (marcadores3d.gd). Ver silueta.gdshaderinc. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
#include "silueta.gdshaderinc"

void vertex() {
	pinta = color_de_silueta(INSTANCE_CUSTOM.rgb);
	// el que cae, se acuesta: a ése no se lo marca
	bool no = normalize(MODEL_MATRIX[1].xyz).y < 0.9 || afuera_de_la_pantalla(MODELVIEW_MATRIX, PROJECTION_MATRIX);
	se_marca = no ? 0.0 : cuanto_se_marca(MODELVIEW_MATRIX, PROJECTION_MATRIX, INV_PROJECTION_MATRIX);
	if (se_marca <= 0.0) {
		POSITION = vec4(0.0, 0.0, 0.0, 1.0);
	} else {
		orilla = de_costado(NORMAL, MODELVIEW_MATRIX);
		POSITION = silueta(VERTEX, NORMAL, MODELVIEW_MATRIX, PROJECTION_MATRIX, VIEWPORT_SIZE);
	}
}

void fragment() {
	ALBEDO = pinta;
	ALPHA = opacidad();
}
