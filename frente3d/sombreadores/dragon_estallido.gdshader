// La bola de fuego del dragón que revienta, y los jirones de humo: un cuadro de la simulación (dragon_estallido.webp, 64) en un cartel de cara a la cámara, que se apaga suave donde
// toca el suelo o una pared. COLOR: el del humo, y en alfa cuánto se ve. INSTANCE_CUSTOM: x qué cuadro, de 0 a 1; y el azar (gira un poco y se espeja); z cuánto fuego (0, sólo humo);
// w cuánto gira. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled;

#include "dragon_fuego.gdshaderinc"
#include "ruido_fuego.gdshaderinc"
#include "cerca_de_la_camara.gdshaderinc"

uniform sampler2D lamina : filter_linear_mipmap, repeat_disable;
uniform sampler2D hondo : hint_depth_texture, filter_nearest, repeat_disable;
varying flat vec4 suyo;
varying flat vec4 tinte;
varying flat float blando;
varying vec2 aca;

void vertex() {
	suyo = INSTANCE_CUSTOM;
	tinte = vec4(COLOR.rgb * COLOR.rgb, COLOR.a);
	float t = length(MODEL_MATRIX[0].xyz), g = suyo.w;
	blando = t * 0.16;
	aca = vec2(suyo.y > 0.5 ? 1.0 - UV.x : UV.x, UV.y);
	VERTEX = vec3(mat2(vec2(cos(g), sin(g)), vec2(-sin(g), cos(g))) * VERTEX.xy * t, 1.3 * step(0.5, suyo.z));      // lo que revienta, un poco hacia la cámara: si no, el edificio al que le pegó lo tapa
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
}

void fragment() {
	// el detalle fino que la simulación no llega a tener: el cuadro se arruga y el calor se parte en pliegues
	vec2 q0 = aca * 7.0 + suyo.y * 40.0 + 10.0;
	float arruga = ruido(q0 * 1.7 + vec2(0.0, suyo.x * 5.0)) * 0.6 + ruido(q0 * 4.1 + vec2(0.0, suyo.x * 9.0)) * 0.4;
	vec4 c = cuadro(lamina, aca + (vec2(arruga, ruido(q0 * 2.3 + 60.0)) - 0.5) * 0.045, vec2(8.0), suyo.x * 63.0, false);
	c.ga *= mix(1.0, smoothstep(1.0, 0.76, aca.y + 0.06 * sin(aca.x * 23.0)), step(0.5, suyo.z));      // el pie, deshecho contra el suelo
	vec4 q = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, textureLod(hondo, SCREEN_UV, 0.0).r, 1.0);
	float toca = smoothstep(0.0, blando, VERTEX.z - q.z / q.w), claro = se_aclara(length(VERTEX));
	float k = c.a * tinte.a * toca, f = smoothstep(0.0, 0.72, c.g) * suyo.z;
	vec3 humo = tinte.rgb * (0.10 + 1.15 * c.r * c.r) * (0.72 + 0.50 * arruga) * k;
	ALBEDO = humo * (1.0 - 0.75 * f) + de_fuego(clamp(c.b * (0.40 + 0.66 * arruga) * mix(0.62, 1.12, c.r) - 0.55 * smoothstep(0.10, 0.36, suyo.x) * (1.0 - arruga) + 0.02, 0.0, 1.0)) * f * 1.30 * tinte.a * mix(toca, 1.0, 0.35);
	ALPHA = clamp(max(k, smoothstep(0.0, 0.6, f) * 0.92 * toca * tinte.a), 0.0, 1.0);
	ALBEDO *= claro;
	ALPHA *= claro;
	PREMUL_ALPHA_FACTOR = 1.0;
}
