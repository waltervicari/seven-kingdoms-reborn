// La piel: foto, poros, brillo distinto en la frente y los labios, y luz que se mete por debajo (el borde de la sombra se pone rojizo) y pasa por
// las orejas y la nariz. La luz se calcula acá y no con el difuso común, que la deja como plástico. 7k-moderno. GPL-3.0-or-later.
#include "personas.gdshaderinc"
#include "sangre.gdshaderinc"
#ifdef PUDRE
#include "../restos/pudrir.gdshaderinc"
#endif

uniform sampler2D tex_color : source_color, FILTRO, repeat_disable;
uniform sampler2D tex_normal : hint_normal, FILTRO, repeat_disable;
uniform sampler2D tex_orm : hint_default_white, FILTRO, repeat_disable;      // oclusión, rugosidad, cuánta luz deja pasar
uniform vec3 tez_clara[3];
uniform vec3 tez_oscura[3];

varying flat vec3 tez;
varying float pasa;
varying float ocluye;

void vertex() {
	int cara = cara_de(COLOR.a), otra = cual_otra(COLOR.a);
	tapado = UV2.y;
	vec3 donde = VERTEX, mira = NORMAL;
	if (otra > 0) {
		vec4 o = otra == 1 ? CUSTOM2 : CUSTOM3;
		donde += o.xyz;
		mira = otra_normal(o.w);
		tapado = mod(o.w, 256.0) / 255.0;
	}
	en_reposo = donde;
	herido = vec2(herida_de(INSTANCE_CUSTOM.w), fresca_de(INSTANCE_CUSTOM.w));
	quien = COLOR.a;
	mat4 m = piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM);
	VERTEX = (m * vec4(donde, 1.0)).xyz;
	NORMAL = normalize(mat3(m) * mira);
	UV.y = (UV.y + float(cara)) / float(caras);
	TANGENT = normalize(mat3(m) * TANGENT);
	BINORMAL = normalize(mat3(m) * BINORMAL);
#ifdef PUDRE
	PUDRIR_VERTICE(donde, COLOR.a)
	herido = vec2(herido.x * (1.0 - restos.z) * smoothstep(0.30, 0.20, r_va), max(herido.y - (restos.x - INSTANCE_CUSTOM.y) / 16.0, 0.0));      // Sangre3D.SECA; y la mancha se vuelve mugre antes de pasar al GASTADO
#endif
	parte = floor(UV2.x * 8.0 + 0.5);
	float a = azar(COLOR.a, 8.0);
	tez = parte == OJO ? vec3(1.0) : mix(tez_clara[cara], tez_oscura[cara], a);
}

void fragment() {
	vec3 o = texture(tex_orm, UV).rgb;
	ocluye = o.r * mix(0.45, 1.0, tapado);           // debajo del yelmo o del pelo hay sombra del sol además: con la oclusión entera, la cara quedaba negra
	pasa = o.b;
	ALBEDO = texture(tex_color, UV, NITIDEZ).rgb * tez * mix(vec3(0.74, 0.62, 0.58), vec3(1.0), smoothstep(0.0, 0.9, ocluye));      // en los rincones la piel se ve roja, no gris
	float rugosa = o.g, brilla = 0.35, relieve = 1.0;
	vec3 color = ALBEDO;
#ifndef GASTADO
	if (parte != OJO) { ensangrentar(color, rugosa, brilla, relieve, quien); }
	ALBEDO = color;
	NORMAL_MAP = texture(tex_normal, UV).rgb;
	NORMAL_MAP_DEPTH = relieve;
#ifdef PUDRE
	NORMAL_MAP_DEPTH *= smoothstep(0.31, 0.20, r_va);
#endif
#endif
	AO = ocluye;
	AO_LIGHT_AFFECT = 0.25;
	ROUGHNESS = rugosa;
	SPECULAR = brilla;
#ifdef PUDRE
	PUDRIR
	pasa *= smoothstep(0.35, 0.05, r_va);
#endif
}

void light() {
	float nl = dot(NORMAL, LIGHT);
	vec3 mete = vec3(0.17, 0.10, 0.08);
	vec3 dif = clamp((vec3(nl) + mete) / (1.0 + mete), 0.0, 1.0);
	float detras = pow(clamp(dot(VIEW, -normalize(LIGHT + NORMAL * 0.35)), 0.0, 1.0), 2.0) * pasa;
	DIFFUSE_LIGHT += (dif + detras * vec3(1.3, 0.34, 0.18)) * ATTENUATION * LIGHT_COLOR / PI;
	if (nl > 0.0) {
		vec3 h = normalize(VIEW + LIGHT);
		float nh = clamp(dot(NORMAL, h), 0.0, 1.0), nv = max(dot(NORMAL, VIEW), 0.05), lh = clamp(dot(LIGHT, h), 0.0, 1.0);
		float a = ROUGHNESS * ROUGHNESS, a2 = a * a;
		float d = nh * nh * (a2 - 1.0) + 1.0;
		float v = 0.25 / mix(nl * nv, 0.5 * (nl + nv), a);
		float f = 0.028 + 0.972 * pow(1.0 - lh, 5.0);
		SPECULAR_LIGHT += a2 / (PI * d * d) * v * f * nl * ATTENUATION * LIGHT_COLOR * SPECULAR_AMOUNT;
	}
}
