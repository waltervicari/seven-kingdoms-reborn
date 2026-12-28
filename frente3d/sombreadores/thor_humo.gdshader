// Una bocanada de humo o de polvo: se abre, gira y se deshace en jirones, con el lado del sol claro. COLOR: el suyo y, en alfa, cuánto tapa. INSTANCE_CUSTOM: x cuánto hace, de 0 a
// 1; y el azar; z cuánto la enciende un rayo. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

#include "cerca_de_la_camara.gdshaderinc"
uniform sampler2D humo : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D fondo : hint_depth_texture, repeat_disable, filter_nearest;
uniform vec3 sol = vec3(0.4, 0.8, 0.3);
uniform vec3 luz = vec3(1.0, 0.94, 0.84);
varying flat vec4 suyo;
varying flat vec4 tinte;
varying flat float talla;
varying vec2 derecho;      // sin el giro: para saber de qué lado le da el sol

void vertex() {
	suyo = INSTANCE_CUSTOM;
	tinte = vec4(COLOR.rgb * COLOR.rgb, COLOR.a);
	float g = suyo.y * 6.28 + suyo.x * (suyo.y - 0.5) * 2.4;
	talla = length(MODEL_MATRIX[0].xyz);
	VERTEX = vec3(mat2(vec2(cos(g), sin(g)), vec2(-sin(g), cos(g))) * VERTEX.xy, 0.0);
	derecho = VERTEX.xy * 2.0;
	VERTEX *= talla;
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
}

void fragment() {
	vec4 h = texture(humo, UV);
	float medio = 1.0 - smoothstep(0.10, 0.98, length(derecho));
	float cuerpo = clamp(h.a * 1.25, 0.0, 1.0) * medio, quema = suyo.x * 0.62;
	float a = smoothstep(quema, quema + 0.34, cuerpo) * smoothstep(0.0, 0.06, suyo.x + 0.01);
	vec4 p = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(fondo, SCREEN_UV).r, 1.0);
	a *= clamp((-p.z / p.w + VERTEX.z) / (talla * 0.25), 0.0, 1.0);
	vec3 bulto = normalize(vec3(derecho + (h.rg - 0.5) * 0.9, 0.75));
	float da = clamp(dot(bulto, normalize((VIEW_MATRIX * vec4(sol, 0.0)).xyz)) * 0.55 + 0.45, 0.0, 1.0);
	ALBEDO = tinte.rgb * (luz * da * 1.25 + vec3(0.18, 0.21, 0.26)) * (0.65 + 0.6 * h.r) + vec3(0.42, 0.64, 1.0) * suyo.z * cuerpo;
	ALPHA = a * tinte.a * se_aclara(length(VERTEX));
}
