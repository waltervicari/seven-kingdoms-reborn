// Las luces sueltas del Dominamentes, de cara a la cámara, que se suman a lo que hay atrás. COLOR: el suyo. INSTANCE_CUSTOM: x cuánto brilla; y el azar; w la edad, de 0 a 1;
// z qué es: 0 humo que da luz, 1 una mota (nítida en el medio, con un halo flojo), 2 un halo sin borde, 3 el corazón de la luz de la mano: filamentos que se retuercen.
// Lo pone guiones/dominamentes3d.gd. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "ruido_fuego.gdshaderinc"

uniform sampler2D humo : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D fondo : hint_depth_texture, repeat_disable, filter_nearest;
uniform float claro = 0.0;                                        // 1 sobre la nieve: sumar luz ahí no se ve, y va de su color y tapando más
varying flat vec4 suyo;
varying flat vec3 tinte;
varying flat float talla;

void vertex() {
	suyo = INSTANCE_CUSTOM;
	tinte = COLOR.rgb * COLOR.rgb;
	talla = length(MODEL_MATRIX[0].xyz);
	VERTEX = vec3(VERTEX.xy * talla, 0.0);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
}

void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	float r = length(p), k = 0.0, blanco = 0.0, tapa = 0.70;
	if (suyo.z < 0.5) {
		float a = suyo.y * 6.28 + TIME * (suyo.y - 0.5) * 0.6, c = cos(a), s = sin(a);
		vec4 h = texture(humo, mat2(vec2(c, s), vec2(-s, c)) * p * 0.5 + 0.5);
		k = smoothstep(suyo.w * 0.45, suyo.w * 0.45 + 0.95, h.a * (0.5 + 0.7 * h.r)) * smoothstep(1.0, 0.3, r) * (0.5 + h.r);
		tapa = 0.85;
	} else if (suyo.z < 1.5) {
		float titila = 0.72 + 0.28 * sin(TIME * (6.0 + 5.0 * suyo.y) + suyo.y * 40.0);
		k = (0.55 * exp(-r * r * 38.0) * 2.2 + 0.30 * pow(max(1.0 - r, 0.0), 3.0)) * titila;
		blanco = exp(-r * r * 55.0);
	} else if (suyo.z < 2.5) {
		float a = atan(p.y, p.x);
		float rayos = ruido(vec2(a * 2.2 + suyo.y * 30.0, TIME * 0.35)) * ruido(vec2(-a * 3.8 + 9.0, TIME * 0.5 + suyo.y * 9.0));      // apenas desparejo: un halo parejo parece dibujado
		k = pow(max(1.0 - r, 0.0), 2.4) * (0.78 + 0.75 * rayos);
		blanco = exp(-r * r * 26.0) * 0.8;
	} else {
		float t = TIME * 0.9 + suyo.y * 20.0, a = atan(p.y, p.x);
		vec2 q = p + 0.32 * (vec2(ruido(p * 2.6 + t), ruido(p * 2.6 - t + 7.0)) - 0.5);
		float gira = a + 2.6 * r - t * 1.6;
		q = mat2(vec2(cos(t + r * 2.5), sin(t + r * 2.5)), vec2(-sin(t + r * 2.5), cos(t + r * 2.5))) * q;
		float hebra = 0.0;
		for (int i = 0; i < 3; i++) {
			float f = float(i);
			float n = abs(ruido(q * (3.2 + f * 2.4) + vec2(t * (0.6 + 0.3 * f), f * 5.0)) * 2.0 - 1.0);
			hebra += 0.055 / (n + 0.055) * (1.0 - 0.25 * f);
		}
		float bola = sqrt(max(1.0 - r * r, 0.0));
		k = smoothstep(1.0, 0.15, r + 0.35 * (ruido(q * 2.0 + t) - 0.5)) * (0.55 * hebra + 0.10 + 0.08 * sin(gira * 3.0) * bola);
		blanco = clamp(hebra * 0.32 - 0.25, 0.0, 0.8);
		tapa = 0.45;
	}
	vec4 q = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, textureLod(fondo, SCREEN_UV, 0.0).r, 1.0);
	k *= suyo.x * clamp((VERTEX.z - q.z / q.w) / (0.16 * talla) + 0.35, 0.0, 1.0);
	ALBEDO = mix(tinte, vec3(1.0, 0.93, 1.0), clamp(blanco, 0.0, 1.0)) * k * 2.3;
	ALPHA = clamp(k * tapa, 0.0, 0.85);
	ALPHA = mix(ALPHA, clamp(ALPHA * 1.7, 0.0, 0.92), claro);
	ALBEDO = mix(ALBEDO, tinte * ALPHA * 0.85, claro * 0.85);
	PREMUL_ALPHA_FACTOR = 1.0;
}
