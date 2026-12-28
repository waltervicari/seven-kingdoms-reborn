// La silueta de una persona para el sol, algo más flaca que la persona: la hace el modelo liviano, y si asoma por fuera del que se ve le deja puntitos de
// sombra en la cara y la ropa. 7k-moderno. GPL-3.0-or-later.
#include "personas.gdshaderinc"
#ifdef PUDRE
#include "../restos/pudrir.gdshaderinc"
#endif

void vertex() {
	int otra = cual_otra(COLOR.a);
	vec3 donde = VERTEX + (otra == 0 ? vec3(0.0) : otra == 1 ? CUSTOM2.xyz : CUSTOM3.xyz) - NORMAL * 0.007;
	mat4 m = piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM);
	VERTEX = (m * vec4(donde, 1.0)).xyz;
	NORMAL = normalize(mat3(m) * NORMAL);
#ifdef PUDRE
	vec3 q_donde = VERTEX;
	pudrir_sombra(q_donde, CUSTOM0.x * 255.0, COLOR.a, INSTANCE_CUSTOM);
	VERTEX = q_donde;
#endif
	if (sobra(floor(UV2.x * 8.0 + 0.5), COLOR.a)) { VERTEX = vec3(0.0); }
}
