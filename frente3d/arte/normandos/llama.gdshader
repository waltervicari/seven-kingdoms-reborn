// Llama de antorcha: un cartel que siempre mira a la cámara, con lengüetas de ruido que suben. No usa texturas.
// Se mezcla en parte tapando y en parte sumando: si sólo sumara, contra una pared al sol no se vería.
// GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled;

#include "../../sombreadores/ruido_fuego.gdshaderinc"

uniform vec3 color_base : source_color = vec3(1.0, 0.36, 0.06);
uniform vec3 color_punta : source_color = vec3(1.0, 0.78, 0.30);
uniform vec3 color_borde : source_color = vec3(0.86, 0.12, 0.01);
uniform float energia = 1.5;
uniform float tapa : hint_range(0.0, 1.0) = 0.85;

instance uniform vec2 reloj_propio = vec2(0.0);      // ver viento.gdshader

varying flat float fase;

void vertex() {
	fase = MODEL_MATRIX[3].x * 7.3 + MODEL_MATRIX[3].z * 11.9;
	// gira sólo alrededor del eje vertical
	vec3 lado = normalize(cross(vec3(0, 1, 0), INV_VIEW_MATRIX[2].xyz));
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(vec4(lado, 0), vec4(0, 1, 0, 0), vec4(cross(lado, vec3(0, 1, 0)), 0), MODEL_MATRIX[3]);
}

void fragment() {
	vec2 p = vec2((UV.x - 0.5) * 2.0, 1.0 - UV.y);
	float t = reloj_propio.y > 0.5 ? reloj_propio.x : TIME;
	float n = ruido(vec2(p.x * 2.2 + fase, p.y * 3.0 - t * 3.4)) * 0.65 + ruido(vec2(p.x * 5.0 - fase, p.y * 6.0 - t * 5.8)) * 0.35;
	p.x += (n - 0.5) * 0.9 * p.y;
	float ancho = 0.62 * sqrt(p.y + 0.02) * (1.0 - p.y) * 1.9;
	float k = smoothstep(ancho, ancho * 0.25, abs(p.x)) * smoothstep(0.0, 0.10, p.y);
	k *= smoothstep(0.05, 0.5, 1.0 - p.y + (n - 0.5) * 0.9);
	float nucleo = smoothstep(0.35, 1.0, k) * smoothstep(0.75, 0.1, p.y);
	vec3 c = mix(color_borde, mix(color_base, color_punta, nucleo), smoothstep(0.05, 0.6, k));
	ALBEDO = c * energia * k;
	PREMUL_ALPHA_FACTOR = 1.0;
	ALPHA = k * tapa;
}
