// El material de los monstruos de cuerpo entero (arte/unidades/brutos.py): todo pintado en sus tres texturas, sin atlas y sin color de reino. La piel es la de las
// personas (persona_piel.gdshaderinc): la luz se mete por el borde de la sombra y pasa por las orejas; el metal, el cuero y el hueso van en la misma cuenta.
// propio = color y, en el alfa, metal; orm = oclusión, rugosidad y cuánta luz deja pasar. CUSTOM0 y CUSTOM1 = huesos y pesos. 7k-moderno. GPL-3.0-or-later.
#include "../normandos/huesos.gdshaderinc"
#ifdef PUDRE
#include "../restos/pudrir.gdshaderinc"
#endif

uniform sampler2D propio : source_color, FILTRO, repeat_disable;
uniform sampler2D normal : hint_normal, FILTRO, repeat_disable;
uniform sampler2D orm : hint_default_white, FILTRO, repeat_disable;
uniform vec3 mete = vec3(0.17, 0.10, 0.08);          // cuánto se corre la luz del lado de la sombra: en la piel verde, más el verde
uniform vec3 trasluz = vec3(1.3, 0.34, 0.18);

varying flat vec3 suyo;
varying float pasa;
varying float metal;

void vertex() {
#ifdef PUDRE
	vec3 antes = VERTEX;
#endif
	mat4 m = piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM);
	VERTEX = (m * vec4(VERTEX, 1.0)).xyz;
	NORMAL = normalize(mat3(m) * NORMAL);
	TANGENT = normalize(mat3(m) * TANGENT);
	BINORMAL = normalize(mat3(m) * BINORMAL);
#ifdef PUDRE
	PUDRIR_VERTICE(antes, COLOR.a)
#endif
	float a = fract(COLOR.a * 13.7), b = fract(COLOR.a * 41.3);      // cada uno, apenas distinto: más claro, más rojizo
	suyo = vec3(0.88 + 0.22 * a) * mix(vec3(1.04, 0.99, 0.95), vec3(0.96, 1.01, 1.03), b);
}

void fragment() {
	vec4 c = texture(propio, UV, NITIDEZ);
	vec3 o = texture(orm, UV).rgb;
	metal = smoothstep(0.15, 0.85, c.a);
	pasa = o.b;
	ALBEDO = c.rgb * suyo;
	NORMAL_MAP = texture(normal, UV).rgb;
	AO = o.r;
	AO_LIGHT_AFFECT = 0.35;
	ROUGHNESS = o.g;
	METALLIC = metal * 0.85;
	SPECULAR = 0.35;
#ifdef PUDRE
	PUDRIR
	metal = METALLIC / 0.85;
	pasa *= smoothstep(0.35, 0.05, r_va);
#endif
}

void light() {
	float nl = dot(NORMAL, LIGHT);
	vec3 m = mete * (0.35 + 0.65 * pasa) * (1.0 - metal);
	vec3 dif = clamp((vec3(nl) + m) / (1.0 + m), 0.0, 1.0);
	float detras = pow(clamp(dot(VIEW, -normalize(LIGHT + NORMAL * 0.35)), 0.0, 1.0), 2.0) * max(pasa - 0.5, 0.0) * 2.0;
	DIFFUSE_LIGHT += (dif + detras * trasluz) * ATTENUATION * LIGHT_COLOR / PI;
	if (nl > 0.0) {
		vec3 h = normalize(VIEW + LIGHT);
		float nh = clamp(dot(NORMAL, h), 0.0, 1.0), nv = max(dot(NORMAL, VIEW), 0.05), lh = clamp(dot(LIGHT, h), 0.0, 1.0);
		float a = max(ROUGHNESS * ROUGHNESS, 0.02), a2 = a * a;
		float d = nh * nh * (a2 - 1.0) + 1.0;
		float v = 0.25 / mix(nl * nv, 0.5 * (nl + nv), a);
		vec3 f0 = mix(vec3(0.028), ALBEDO, metal);
		vec3 f = f0 + (vec3(1.0) - f0) * pow(1.0 - lh, 5.0);
		SPECULAR_LIGHT += a2 / (PI * d * d) * v * f * nl * ATTENUATION * LIGHT_COLOR * SPECULAR_AMOUNT;
	}
}
