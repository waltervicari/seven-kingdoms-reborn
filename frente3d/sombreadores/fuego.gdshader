// El fuego de un edificio muy dañado: un cartel que gira sólo alrededor del eje vertical, con varias lenguas de ruido que suben y se cortan.
// Sin texturas. La niebla del ambiente va apagada: con esta mezcla se suma también donde no hay llama, y se veía el recuadro del cartel.
// GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "ruido_fuego.gdshaderinc"

uniform vec3 color_borde : source_color = vec3(0.80, 0.10, 0.01);
uniform vec3 color_medio : source_color = vec3(1.0, 0.36, 0.05);
uniform vec3 color_centro : source_color = vec3(1.0, 0.78, 0.30);
uniform float energia = 1.5;
uniform float tapa : hint_range(0.0, 1.0) = 0.85;

varying flat float fase;

void vertex() {
	fase = fract(MODEL_MATRIX[3].x * 7.3 + MODEL_MATRIX[3].z * 11.9) * 40.0;
	vec3 lado = normalize(cross(vec3(0, 1, 0), INV_VIEW_MATRIX[2].xyz));
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(vec4(lado, 0), vec4(0, 1, 0, 0), vec4(cross(lado, vec3(0, 1, 0)), 0), MODEL_MATRIX[3]);
}

void fragment() {
	vec2 p = vec2((UV.x - 0.5) * 2.0, 1.0 - UV.y);
	float n = ruido(vec2(p.x * 2.6 + fase, p.y * 2.2 - TIME * 2.2)) * 0.62 + ruido(vec2(p.x * 6.0 - fase, p.y * 5.0 - TIME * 4.4)) * 0.38;
	// qué tan alta es la llama en cada parte: tres o cuatro lenguas que van cambiando
	float lengua = 0.30 + 0.75 * ruido(vec2(p.x * 2.4 + fase * 1.7, TIME * 1.1)) * (1.0 - p.x * p.x);
	float k = smoothstep(lengua, lengua * 0.35, p.y + (n - 0.5) * 0.75) * smoothstep(0.95, 0.45, abs(p.x) + (n - 0.5) * 0.5) * smoothstep(0.0, 0.14, p.y);
	vec3 c = mix(color_borde, mix(color_medio, color_centro, smoothstep(0.55, 1.0, k) * smoothstep(0.55, 0.05, p.y)), smoothstep(0.05, 0.6, k));
	ALBEDO = c * energia * k;
	PREMUL_ALPHA_FACTOR = 1.0;
	ALPHA = k * tapa;
}
