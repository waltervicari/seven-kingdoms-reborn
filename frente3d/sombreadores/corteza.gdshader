// Troncos y ramas: el dibujo de la corteza, más oscuro y con musgo al pie, y la penumbra de abajo de la copa.
// GPL-3.0-or-later
shader_type spatial;
render_mode specular_schlick_ggx, diffuse_lambert;
#include "mundo.gdshaderinc"

uniform sampler2D corteza_color : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D corteza_normal : filter_linear_mipmap_anisotropic, repeat_enable;      // normal xy y oclusión
uniform float parado = 1.0;        // 0 en un tronco caído: no tiene pie
uniform vec3 tinte = vec3(1.0);
uniform float lisa = 0.0;          // 1: sin el dibujo de la corteza, del color de "tinte". Un cardón, un hueso

#if defined(NEVADO)
const float MUSGO = 0.35;
#elif defined(ARIDO)
const float MUSGO = 0.0;
#else
const float MUSGO = 1.0;
#endif

varying vec3 lugar;
varying float alto;                // sobre el suelo, en celdas
varying float cara;                // cuánto mira para arriba

void vertex() {
	lugar = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	alto = VERTEX.y;
	cara = normalize(MODEL_NORMAL_MATRIX * NORMAL).y;
}

void fragment() {
	vec3 c = texture(corteza_color, UV).rgb;
	vec3 t = texture(corteza_normal, UV).xyz;
	vec4 r = texture(mapa_ruido, vec2(lugar.x + lugar.z, lugar.y * 0.6) * 0.55);
	float ao = clamp(COLOR.r, 0.0, 1.0);
	float cielo = texture(mapa_alturas, uv_mundo(lugar.xz)).a;                     // cuánta luz llega al suelo de acá
	float pie = parado * smoothstep(0.62, 0.05, alto + (r.x - 0.5) * 0.55);
	c = mix(c, vec3(0.16 + 0.55 * dot(c, vec3(0.33))), lisa) * tinte;
	c = mix(c, vec3(dot(c, vec3(0.33))) * vec3(0.42, 0.37, 0.28), pie * 0.80);       // tierra, humedad y corteza vieja
	c = mix(c, vec3(0.075, 0.095, 0.030), smoothstep(0.45, 0.80, r.y) * (0.25 + 0.75 * pie) * 0.65 * MUSGO);
	c *= mix(0.50, 1.05, ao);
#ifdef NEVADO
	c = mix(c, NIEVE, smoothstep(0.30, 0.75, max(cara, parado * smoothstep(0.16, 0.02, alto)) + (r.y - 0.5) * 0.9) * 0.9);
#endif
	if (nieve > 0.0)
		c = mix(c, NIEVE, smoothstep(1.02, 1.32, nieve + cara * 0.7 + (r.y - 0.5) * 0.6));
	NORMAL_MAP = vec3(t.xy, 1.0);
	NORMAL_MAP_DEPTH = 1.0;
	ALBEDO = c;
	AO = ao * t.z * mix(0.45, 1.0, cielo);
	AO_LIGHT_AFFECT = 0.25;
	ROUGHNESS = 0.95;
	SPECULAR = 0.2;
}
