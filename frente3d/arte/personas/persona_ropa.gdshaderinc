// La ropa y lo que lleva: el color del reino donde lo diga la textura, y telas que cambian de tinte de uno a otro. 7k-moderno. GPL-3.0-or-later.
#include "personas.gdshaderinc"
#include "sangre.gdshaderinc"
#ifdef PUDRE
#include "../restos/pudrir.gdshaderinc"
#endif

uniform sampler2D tex_color : source_color, FILTRO, repeat_disable;
uniform sampler2D tex_normal : hint_normal, FILTRO, repeat_disable;
uniform sampler2D tex_orm : hint_default_white, FILTRO, repeat_disable;      // oclusión, rugosidad, metal (más de 0,55) o tinte (hasta 0,5), reino

varying flat vec3 tela;
varying flat vec3 tinte;
varying flat vec3 usada;             // la misma tela, más nueva o más curtida, en cada uno

void vertex() {
	parte = floor(UV2.x * 8.0 + 0.5);
	if (sobra(parte, COLOR.a)) {
		VERTEX = vec3(0.0);
	} else {
		int otra = cual_otra(COLOR.a);
		vec3 donde = VERTEX + (otra == 0 ? vec3(0.0) : otra == 1 ? CUSTOM2.xyz : CUSTOM3.xyz);      // el gorro y el cuello siguen a esa cabeza
		en_reposo = donde;
		mat4 m = piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM);
		herido = vec2(herida_de(INSTANCE_CUSTOM.w), fresca_de(INSTANCE_CUSTOM.w));
		quien = COLOR.a;
		VERTEX = (m * vec4(donde, 1.0)).xyz;
		NORMAL = normalize(mat3(m) * NORMAL);
		TANGENT = normalize(mat3(m) * TANGENT);
		BINORMAL = normalize(mat3(m) * BINORMAL);
#ifdef PUDRE
		PUDRIR_VERTICE(donde, COLOR.a)
		herido = vec2(herido.x * (1.0 - restos.z) * smoothstep(0.30, 0.20, r_va), max(herido.y - (restos.x - INSTANCE_CUSTOM.y) / 16.0, 0.0));      // Sangre3D.SECA; y la mancha se vuelve mugre antes de pasar al GASTADO
#endif
		tela = su_tela(COLOR.a, COLOR.rgb);
		float k = azar(COLOR.a, 9.0) * 4.0;
		tinte = k < 1.0 ? vec3(1.0) : k < 2.0 ? vec3(0.80, 0.84, 0.70) : k < 3.0 ? vec3(1.12, 0.88, 0.72) : vec3(0.78, 0.80, 0.90);
		float calida = azar(COLOR.a, 12.0) - 0.5;
		usada = mix(0.84, 1.12, azar(COLOR.a, 11.0)) * vec3(1.0 + 0.10 * calida, 1.0, 1.0 - 0.12 * calida);
	}
}

void fragment() {
	vec4 o = texture(tex_orm, UV);
	vec3 c = texture(tex_color, UV, NITIDEZ).rgb;
	float metal = smoothstep(0.55, 0.90, o.b);
	ALBEDO = mix(c * mix(usada, vec3(1.0), metal * 0.7) * mix(vec3(1.0), tinte, min(o.b * 2.0, 1.0) * (1.0 - metal)), c * tela, o.a);
#ifdef GASTADO                       // lo que ya son jirones: sin relieve ni manchas, que a esa altura no se distinguen. A la placa le cuesta la quinta parte
	float rugosa = o.g, brilla = 0.4;
	AO = o.r;
	AO_LIGHT_AFFECT = 0.35;
	ROUGHNESS = rugosa;
#else
	float rugosa = o.g, brilla = 0.4, relieve = 1.0;
	vec3 color = ALBEDO;
	metal *= 1.0 - 0.85 * ensangrentar(color, rugosa, brilla, relieve, quien);
	ALBEDO = color;
	NORMAL_MAP = texture(tex_normal, UV).rgb;
	NORMAL_MAP_DEPTH = relieve;
#ifdef PUDRE
	NORMAL_MAP_DEPTH *= smoothstep(0.31, 0.20, r_va);
#endif
	AO = o.r;
	AO_LIGHT_AFFECT = 0.35;
	ROUGHNESS = rugosa;
#endif
	METALLIC = metal;
	SPECULAR = brilla;
#ifdef PUDRE
	PUDRIR
#endif
}
