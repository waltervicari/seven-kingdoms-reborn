// El material de los monstruos esculpidos (arte/unidades/bichos.py): una textura propia con el color y el recorte, otra con el relieve y otra con la oclusión, la
// rugosidad y el metal. CUSTOM0 y CUSTOM1 = huesos y pesos; CUSTOM2.r = luz propia (los ojos); con RECORTE,
// CUSTOM2.g = el tono de cada mechón (0,5: como está pintado). No lleva color de reino. La luz es la de la piel de las personas
// (persona_piel.gdshaderinc), que se mete un poco en la sombra, y además sabe de metal. GPL-3.0-or-later. Parte de 7k-moderno.
#include "../normandos/huesos.gdshaderinc"
#ifdef PUDRE
#include "../restos/pudrir.gdshaderinc"
#endif

uniform sampler2D propio : source_color, FILTRO, repeat_disable;
uniform sampler2D propio_normal : hint_normal, FILTRO, repeat_disable;
uniform sampler2D propio_orm : hint_default_white, FILTRO, repeat_disable;
uniform vec3 mete = vec3(0.17, 0.10, 0.08);          // cuánto pasa la luz el borde de la sombra, por color

varying float brilla;
varying float es_metal;
varying float tono;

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
	brilla = CUSTOM2.r;
	tono = CUSTOM2.g * 2.0;
}

void fragment() {
	vec4 c = texture(propio, UV, NITIDEZ);
	vec3 o = texture(propio_orm, UV).rgb;
	es_metal = o.b;
	ALBEDO = c.rgb * mix(vec3(0.62, 0.56, 0.54), vec3(1.0), smoothstep(0.0, 0.85, o.r));
	NORMAL_MAP = texture(propio_normal, UV).rgb;
	AO = o.r;
	AO_LIGHT_AFFECT = 0.35;
	ROUGHNESS = o.g;
	METALLIC = o.b;
	SPECULAR = 0.35;
	EMISSION = c.rgb * brilla * 1.3;
#ifdef PUDRE
	PUDRIR
	EMISSION *= smoothstep(0.10, 0.0, r_va);
	es_metal = METALLIC;
#endif
#ifdef RECORTE
	ALBEDO *= tono;
	if (!FRONT_FACING) {               // la hoja de atrás recibe la luz como la de adelante
		NORMAL = -NORMAL;
	}
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = 0.45;
	ALPHA_ANTIALIASING_EDGE = 0.05;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(propio, 0));
#endif
}

void light() {
	float nl = dot(NORMAL, LIGHT);
	vec3 pasa = mete * (1.0 - es_metal);
	DIFFUSE_LIGHT += clamp((vec3(nl) + pasa) / (1.0 + pasa), 0.0, 1.0) * ATTENUATION * LIGHT_COLOR * (1.0 - es_metal) / PI;
	if (nl > 0.0) {
		vec3 h = normalize(VIEW + LIGHT);
		float nh = clamp(dot(NORMAL, h), 0.0, 1.0), nv = max(dot(NORMAL, VIEW), 0.05), lh = clamp(dot(LIGHT, h), 0.0, 1.0);
		float a = ROUGHNESS * ROUGHNESS, a2 = a * a;
		float d = nh * nh * (a2 - 1.0) + 1.0;
		float v = 0.25 / mix(nl * nv, 0.5 * (nl + nv), a);
		vec3 f0 = mix(vec3(0.028), ALBEDO, es_metal);
		SPECULAR_LIGHT += a2 / (PI * d * d) * v * (f0 + (1.0 - f0) * pow(1.0 - lh, 5.0)) * nl * ATTENUATION * LIGHT_COLOR * SPECULAR_AMOUNT;
	}
}
