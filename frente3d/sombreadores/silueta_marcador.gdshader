// La silueta de lo tapado, para lo que todavía es un marcador (marcadores3d.gd). Ver silueta.gdshaderinc. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
#include "silueta.gdshaderinc"

void vertex() {
	pinta = color_de_silueta(INSTANCE_CUSTOM.rgb);
	// el que cae, se acuesta: a ése no se lo marca
	if (normalize(MODEL_MATRIX[1].xyz).y < 0.9 || afuera_de_la_pantalla(MODELVIEW_MATRIX, PROJECTION_MATRIX)) {
		POSITION = vec4(0.0, 0.0, 0.0, 1.0);
	} else {
		POSITION = silueta(VERTEX, NORMAL, MODELVIEW_MATRIX, PROJECTION_MATRIX, VIEWPORT_SIZE);
	}
}

void fragment() {
	ALBEDO = pinta;
	ALPHA = borde > 0.5 ? CONTORNO : RELLENO;
}
