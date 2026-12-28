// Lo que hace la multitud, de cerca y de lejos. Con VESTUARIO_DE_GENTE, la de las diez etnias (arte/gente). 7k-moderno. GPL-3.0-or-later.
#ifdef VESTUARIO_DE_GENTE
#include "../gente/gente.gdshaderinc"
#else
#include "soldado.gdshaderinc"
#endif
#ifndef NITIDEZ
#define NITIDEZ 0.0
#endif
#include "huesos.gdshaderinc"
#ifdef PUDRE
#include "../restos/pudrir.gdshaderinc"
#endif

varying flat vec3 reino;

void vertex() {
#ifdef PUDRE
	vec3 antes = VERTEX;
#endif
	vec4 h = floor(CUSTOM0 * 255.0 + 0.5);
	mat4 m = piel(h, CUSTOM1, INSTANCE_CUSTOM);
	VERTEX = (m * vec4(VERTEX, 1.0)).xyz;
	NORMAL = normalize(mat3(m) * NORMAL);
	TANGENT = normalize(mat3(m) * TANGENT);
	BINORMAL = normalize(mat3(m) * BINORMAL);
#ifdef PUDRE
	PUDRIR_VERTICE(antes, COLOR.a)
#endif
	reino = COLOR.rgb;
	PREPARAR(UV2.x, COLOR.a, reino)
	if (sobra(parte, COLOR.a)) { VERTEX = vec3(0.0); }
}

void fragment() {
	vec3 o = texture(tex_orm, UV).rgb;
	float cuanto = relieve;
	ALBEDO = vestir(texture(tex_color, UV, NITIDEZ).rgb, texture(tex_mascara, UV, NITIDEZ).rgb, o, cuanto, reino);
	NORMAL_MAP = texture(tex_normal, UV).rgb;
	NORMAL_MAP_DEPTH = cuanto;
	AO = o.r;
	AO_LIGHT_AFFECT = 0.35;
	ROUGHNESS = o.g;
	METALLIC = o.b;
	SPECULAR = 0.4;
#ifdef PUDRE
	PUDRIR
#endif
}
