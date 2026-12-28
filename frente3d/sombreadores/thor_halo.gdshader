// Una luz en el aire alrededor de Mjölnir y donde pega un rayo: un cartel de cara a la cámara que no se corta contra lo que toca. COLOR: el color y, en alfa, cuánto.
// INSTANCE_CUSTOM: x qué tan junto al medio; y el giro de los destellos; z cuántos destellos (0, ninguno). GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform sampler2D fondo : hint_depth_texture, repeat_disable, filter_nearest;
varying flat vec4 suyo;
varying flat vec4 tinte;
varying flat float talla;

void vertex() {
	suyo = INSTANCE_CUSTOM;
	tinte = vec4(COLOR.rgb * COLOR.rgb, COLOR.a);
	talla = length(MODEL_MATRIX[0].xyz);
	VERTEX = vec3(VERTEX.xy * talla, 0.0);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
}

void fragment() {
	vec2 q = (UV - 0.5) * 2.0;
	float r = length(q), a = atan(q.y, q.x) + suyo.y;
	float d = pow(clamp(1.0 - r, 0.0, 1.0), suyo.x);
	float puas = pow(abs(sin(a * 2.5)), 90.0) * 0.35 + pow(abs(sin(a * 3.5 + 1.3)), 130.0) * 0.25;
	d += suyo.z * puas * pow(clamp(1.0 - r, 0.0, 1.0), 1.6) * smoothstep(0.0, 0.2, r);
	vec4 p = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(fondo, SCREEN_UV).r, 1.0);
	d *= clamp((-p.z / p.w + VERTEX.z) / (talla * 0.25) + 0.75, 0.0, 1.0);
	ALBEDO = (tinte.rgb + vec3(0.8) * pow(clamp(1.0 - r, 0.0, 1.0), suyo.x * 3.0)) * d * tinte.a;
	ALPHA = clamp(d * tinte.a * 0.12, 0.0, 1.0);
	PREMUL_ALPHA_FACTOR = 1.0;
}
