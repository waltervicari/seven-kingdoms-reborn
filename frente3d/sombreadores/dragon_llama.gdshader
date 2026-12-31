// Una llama en el suelo, simulada (dragon_llama.webp, 32 cuadros que se repiten). La usa todo lo que arde en un casillero, no sólo lo que prendió el dragón: reemplaza a llama_suelta.
// Un cartel que gira alrededor del eje vertical, algo recostado hacia la cámara. INSTANCE_CUSTOM: x el azar de cada una (por qué cuadro va, si está espejada y qué tan rápido), y la
// fuerza (0 a 1), z cuánto se adelanta hacia la cámara: la de un árbol sale de la copa, y no queda adentro. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "dragon_fuego.gdshaderinc"
#include "ruido_fuego.gdshaderinc"

uniform sampler2D lamina : filter_linear_mipmap, repeat_disable;
varying flat vec2 suyo;

void vertex() {
	suyo = INSTANCE_CUSTOM.xy;
	vec3 lado = normalize(cross(vec3(0, 1, 0), INV_VIEW_MATRIX[2].xyz)) * (fract(suyo.x * 7.0) > 0.5 ? -1.0 : 1.0);
	vec3 arriba = normalize(mix(vec3(0, 1, 0), INV_VIEW_MATRIX[1].xyz, 0.50));
	mat4 cartel = mat4(vec4(lado * length(MODEL_MATRIX[0].xyz) * 0.98, 0), vec4(arriba * length(MODEL_MATRIX[1].xyz) * 1.85, 0), vec4(cross(lado, arriba), 0), MODEL_MATRIX[3] + vec4(INV_VIEW_MATRIX[2].xyz * INSTANCE_CUSTOM.z, 0));
	MODELVIEW_MATRIX = VIEW_MATRIX * cartel;
}

void fragment() {
	// las lenguas: el cuadro se tuerce, más cuanto más arriba, y se parte en hebras que suben
	float alto = 1.0 - UV.y, t = TIME * (1.0 + 0.3 * suyo.x), z = suyo.x * 60.0 + 20.0;
	// abajo se abre: nace de todo un pedazo de suelo, y no de un punto
	vec2 uv = vec2(0.5 + (UV.x - 0.5) * mix(0.62, 1.12, smoothstep(0.0, 0.55, alto)), UV.y) + vec2((ruido(vec2(UV.x * 3.0 + z, UV.y * 4.0 + t * 2.6)) - 0.5) * 0.34 * smoothstep(0.02, 0.5, alto), 0.0);
	vec4 c = cuadro(lamina, uv, vec2(8.0, 4.0), TIME * (19.0 + 6.0 * suyo.x) + suyo.x * 157.0, true);
	float hebra = ruido(vec2(uv.x * 15.0 + z, UV.y * 5.0 + t * 5.2)) * 0.65 + ruido(vec2(uv.x * 31.0 + z, UV.y * 10.0 + t * 8.0)) * 0.35;
	float lejos = abs(UV.x - 0.5) * 2.0;
	// el pie, redondo y deshecho entre el pasto: nunca una raya derecha
	float pie = smoothstep(0.0, 0.15, alto - 0.20 * lejos * lejos - 0.13 * hebra - 0.01);
	float g = c.g * pie * smoothstep(0.10, 0.62, hebra + 0.62 * c.b + 0.25 * (1.0 - alto) - 0.15) * smoothstep(0.0, 0.35, suyo.y);
	float calor = clamp(c.b * 1.15 * (0.55 + 0.75 * hebra) + 0.26 * smoothstep(0.40, 0.05, alto) * (1.0 - lejos) - 0.42 * smoothstep(0.15, 0.75, alto) - 0.25 * lejos, 0.0, 1.0);
	float humo = c.a * pie * smoothstep(0.0, 0.35, suyo.y);
	ALBEDO = vec3(0.07, 0.06, 0.055) * (0.25 + 0.8 * c.r) * humo * 0.35 * (1.0 - g) + de_fuego(calor) * g * 1.7;
	ALPHA = clamp(max(humo * 0.35, smoothstep(0.0, 0.34, g) * 0.80), 0.0, 1.0);
	PREMUL_ALPHA_FACTOR = 1.0;
}
