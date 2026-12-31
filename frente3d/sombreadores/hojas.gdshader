// Hojas en cartas: recorte por alfa, luz de volumen (las normales miran hacia afuera de la copa), algo de luz que
// atraviesa, oclusión por vértice y viento. Color por instancia en INSTANCE_CUSTOM (tono, azar). GPL-3.0-or-later
shader_type spatial;
render_mode cull_disabled, specular_schlick_ggx, diffuse_lambert_wrap, alpha_to_coverage;
#include "mundo.gdshaderinc"

uniform sampler2D lamina : source_color, filter_linear_mipmap, repeat_disable;
uniform vec3 color_a : source_color = vec3(0.9, 1.0, 0.8);
uniform vec3 color_b : source_color = vec3(1.1, 1.0, 0.7);
uniform float recorte = 0.42;
uniform float flexion = 0.05;

// Lo que deja pasar una hoja. La nieve deja pasar poco, y sin teñir. CARGA: cuánta nieve nueva se le junta; en el nevado ya la trae dibujada
#ifdef NEVADO
const vec3 TRASLUZ = vec3(0.10, 0.13, 0.17);
const float CARGA = 0.50;
#else
const vec3 TRASLUZ = vec3(0.38, 0.42, 0.16);
const float CARGA = 0.72;
#endif

varying vec4 tono;
varying float pelado;
varying float nevada;              // cuánta de la nieve que cayó le quedó encima

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float t = TIME * 1.1 + INSTANCE_CUSTOM.y * 6.28;
	float r = textureLod(mapa_ruido, o.xz * 0.02 - viento.xy * TIME * 0.035, 0.0).x;
	r = smoothstep(0.28, 0.72, r);                                   // rachas: ráfagas y calma, no un temblor parejo
	float mece = (sin(t) * 0.45 + 0.75) * mix(0.35, 1.25, r);
	vec3 d = vec3(viento.x, 0.0, viento.y) * mece * flexion * COLOR.b * COLOR.b * 2.4;
	d += vec3(sin(t * 3.1 + w.y * 5.0), cos(t * 2.7 + w.x * 4.0), sin(t * 2.3 + w.z * 5.0)) * mix(0.006, 0.016, r) * COLOR.b;
	VERTEX += (vec4(d * viento.z, 0.0) * MODEL_MATRIX).xyz / dot(MODEL_MATRIX[0].xyz, MODEL_MATRIX[0].xyz);
	nevada = nieve > 0.0 ? nieve * smoothstep(0.25, 0.85, normalize(MODEL_NORMAL_MATRIX * NORMAL).y + (INSTANCE_CUSTOM.y - 0.5) * 0.3) * smoothstep(0.35, 0.80, COLOR.r) : 0.0;
	pelado = 0.75 * smoothstep(0.45, 1.0, fract(COLOR.g * 5.3 + INSTANCE_CUSTOM.y * 9.7)) * mix(0.3, 1.0, fract(INSTANCE_CUSTOM.y * 23.0)) * (1.0 - 0.7 * nieve);
	float g = clamp(INSTANCE_CUSTOM.x * 0.75 + COLOR.g * 0.25, 0.0, 1.0);
	tono = vec4(mix(color_a, color_b, g) * mix(0.86, 1.14, INSTANCE_CUSTOM.y), COLOR.r);
}

void fragment() {
	vec4 c = texture(lamina, UV, -0.45);   // algo más nítida de lo que elegiría la placa: si no, las hojas se empastan; con más, cada hoja es un punto suelto
	if (!FRONT_FACING) NORMAL = -NORMAL;
	// una lámina de perfil se ve como una raya: se deshace antes de quedar de canto
	if (!IN_SHADOW_PASS) c.a *= smoothstep(0.10, 0.34, abs(dot(normalize(cross(dFdx(VERTEX), dFdy(VERTEX))), VIEW)));
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = IN_SHADOW_PASS ? recorte : recorte * 0.35;      // lo de en medio es el borde, que se reparte entre las muestras de cada píxel:
	ALPHA_ANTIALIASING_EDGE = recorte;      // cortado de una, de cerca las hojas eran cuadraditos
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(lamina, 0));
	vec3 k = c.rgb * tono.rgb;
#ifdef NEVADO
	k = mix(k, vec3(0.030, 0.062, 0.050) * tono.rgb, pelado * smoothstep(0.25, 0.60, c.g));      // a cada rama se le cayó una parte distinta de la nieve
#endif
	if (nevada > 0.0)      // en la hoja más clara de cada lámina, que es la de arriba
		k = mix(k, NIEVE, smoothstep(0.75, 0.25, abs(dot(c.rgb, vec3(0.3, 0.6, 0.1)) * 3.0 - 0.6)) * nevada * CARGA);
	ALBEDO = k * mix(0.52, 1.12, tono.a);
	BACKLIGHT = k * TRASLUZ * tono.a;
	AO = clamp(tono.a, 0.0, 1.0);        // en el filo, el suavizado de bordes puede dar un valor fuera de rango: punto negro
	AO_LIGHT_AFFECT = 0.35;
	ROUGHNESS = 0.72;
	SPECULAR = 0.25;
}
