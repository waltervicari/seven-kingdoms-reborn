// Lo que una llama le hace al techo o a la pared donde nace: el hollín que sube y se deshilacha, la brasa del medio y su resplandor en lo de alrededor. Una caja alrededor de la llama; pinta
// lo que ya se dibujó adentro leyendo la profundidad, y así la llama sale de algo quemado y no de un recorte. "fuerza" y "reloj", los de la llama (fuego_obra.gdshader).
// GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, depth_test_disabled, cull_front, shadows_disabled, fog_disabled;

#include "ruido_fuego.gdshaderinc"

uniform sampler2D hondo : hint_depth_texture, filter_nearest, repeat_disable;
global uniform sampler2D mapa_ruido : filter_linear_mipmap, repeat_enable;
instance uniform float reloj = 0.0;
instance uniform float fuerza = 1.0;
varying flat vec4 medio;

void vertex() {
	medio = vec4(MODEL_MATRIX[3].xyz, 0.72 * length(MODEL_MATRIX[0].xyz));      // la mitad de Piezas3D.PIE
}

void fragment() {
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, textureLod(hondo, SCREEN_UV, 0.0).r, 1.0);
	vec3 p = ((INV_VIEW_MATRIX * vec4(v.xyz / v.w, 1.0)).xyz - medio.xyz) / medio.w;
	p.y += 0.10;
	float r = length(p * vec3(1.0, p.y > 0.0 ? 0.80 : 1.35, 1.0));      // el hollín sube más de lo que baja
	if (r > 1.0) {
		discard;
	}
	vec3 w = p * medio.w + medio.xyz;
	vec2 q = mat2(vec2(0.80, 0.60), vec2(-0.60, 0.80)) * w.xz + w.y * vec2(0.83, 0.57);
	float n = texture(mapa_ruido, q * 0.55).x, f = texture(mapa_ruido, q * 1.7 + n * 0.12).y;
	float va = r + (n - 0.5) * 0.75 + (f - 0.5) * 0.45, hay = smoothstep(0.0, 0.5, fuerza);
	float negro = smoothstep(0.98, 0.42, va) * hay;
	// casi todo es negro: la llama se tiene que recortar contra él. La brasa son vetas sueltas en el medio, y el resplandor, un tinte apagado en el borde
	float late = 0.6 + 0.4 * ruido(vec2(reloj * 2.2 + medio.x * 9.0, medio.z * 7.0 + w.x * 3.0));
	float brasa = smoothstep(0.48, 0.15, r) * smoothstep(0.66, 0.90, ruido(q * 26.0) * 0.75 + 0.35 * f) * late * fuerza;
	float titila = 0.72 + 0.28 * ruido(vec2(reloj * 7.0, medio.x * 13.0 + medio.z));
	float cerca = (1.0 - r) * (1.0 - negro);
	ALBEDO = vec3(0.012, 0.010, 0.009) * (0.6 + 1.6 * f * n) * negro + vec3(1.05, 0.17, 0.008) * brasa + vec3(0.10, 0.026, 0.003) * cerca * titila * fuerza;
	ALPHA = negro * 0.90;
	PREMUL_ALPHA_FACTOR = 1.0;
}
