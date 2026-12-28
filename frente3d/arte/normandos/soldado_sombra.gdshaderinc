// La tropa vista por el sol: sólo la silueta. Es la misma animación que soldado_tropa.gdshader sin nada de lo que
// cambia el color, que en la pasada de sombra no se ve. 7k-moderno. GPL-3.0-or-later.
#include "huesos.gdshaderinc"
#ifdef PUDRE
#include "../restos/pudrir.gdshaderinc"
#endif

void vertex() {
	vec4 h = floor(CUSTOM0 * 255.0 + 0.5);
	mat4 m = piel(h, CUSTOM1, INSTANCE_CUSTOM);
	VERTEX = (m * vec4(VERTEX, 1.0)).xyz;
	NORMAL = normalize(mat3(m) * NORMAL);
#ifdef PUDRE
	vec3 q_donde = VERTEX;
	pudrir_sombra(q_donde, CUSTOM0.x * 255.0, COLOR.a, INSTANCE_CUSTOM);
	VERTEX = q_donde;
#endif
}
