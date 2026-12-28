// Una brasa en el aire: un pedacito de ceniza encendida, desparejo, que se estira para donde va y se apaga de a pedazos. Un cartel que gira sobre su eje (para donde vuela).
// INSTANCE_CUSTOM: x cuánto calor le queda, de 0 a 1; y el azar. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "dragon_fuego.gdshaderinc"
#include "ruido_fuego.gdshaderinc"

varying flat vec2 suyo;

void vertex() {
	suyo = INSTANCE_CUSTOM.xy;
	vec3 eje = MODEL_MATRIX[1].xyz;
	vec3 lado = normalize(cross(eje, INV_VIEW_MATRIX[3].xyz - MODEL_MATRIX[3].xyz)) * length(MODEL_MATRIX[0].xyz);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(vec4(lado, 0), vec4(eje, 0), vec4(normalize(cross(lado, eje)), 0), MODEL_MATRIX[3]);
}

void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	float n = ruido(p * 2.6 + suyo.y * 91.0) - 0.5, r = length(p * vec2(1.0, 0.92)) + n * 0.75;
	float copo = smoothstep(0.52, 0.20, r), halo = pow(clamp(1.0 - length(p), 0.0, 1.0), 2.6);
	float late = 0.75 + 0.25 * sin(TIME * (9.0 + 14.0 * suyo.y) + suyo.y * 40.0);
	float calor = clamp(suyo.x * 0.72 * late - 0.35 * r * (1.0 - suyo.x) + n * 0.25, 0.0, 1.0);
	vec3 c = de_fuego(calor);
	ALBEDO = c * copo * 1.5 + de_fuego(0.35) * halo * 0.40 * suyo.x;
	ALPHA = clamp(copo * smoothstep(0.0, 0.12, suyo.x + 0.1), 0.0, 1.0) * 0.9;
	PREMUL_ALPHA_FACTOR = 1.0;
}
