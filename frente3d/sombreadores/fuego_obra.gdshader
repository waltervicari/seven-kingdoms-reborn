// Fuego de un edificio que arde: un cartel con cinco lenguas, cada una con su base, su alto y su paso, brasas al pie y chispas. "fuerza" de 0 a 1: en 0 no
// se ve nada. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled;

#include "ruido_fuego.gdshaderinc"

uniform sampler2D profundidad : hint_depth_texture, filter_nearest, repeat_disable;
instance uniform float reloj = 0.0;
instance uniform float fuerza = 1.0;

varying flat float fase;

void vertex() {
	fase = MODEL_MATRIX[3].x * 7.3 + MODEL_MATRIX[3].z * 11.9;
	vec3 lado = normalize(cross(vec3(0, 1, 0), INV_VIEW_MATRIX[2].xyz));
	vec3 arriba = normalize(mix(vec3(0, 1, 0), INV_VIEW_MATRIX[1].xyz, 0.45));      // algo recostado hacia la cámara: parado, visto de arriba, es una mancha chata
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(vec4(lado, 0), vec4(arriba, 0), vec4(cross(lado, arriba), 0), MODEL_MATRIX[3]);
}

// Una lengua: ancha abajo, en punta arriba, con la base en y = pie. Devuelve cuánto adentro está (0 a 1) y a qué altura
vec2 lengua(vec2 p, float i, float t) {
	float a = dado(vec2(i, floor(fase * 31.0))), b = dado(vec2(i + 9.0, floor(fase * 17.0)));
	float cx = ((i + 0.5) / 5.0 - 0.5) * 1.15 + (a - 0.5) * 0.18;
	float pie = 0.05 + 0.13 * b;
	float alto = (0.42 + 0.40 * a) * (0.62 + 0.62 * ruido(vec2(i * 5.3 + fase, t * 2.1))) * (1.0 - 0.45 * abs(cx)) * fuerza;
	float y = (p.y - pie) / max(alto, 0.03);
	if (y < -0.12 || y > 1.0) {
		return vec2(0.0);
	}
	float s = max(y, 0.0);
	float x = p.x - cx - (ruido(vec2(fase + i * 3.1, s * 2.2 - t * 3.4)) - 0.5) * 0.42 * s - (ruido(vec2(fase - i, s * 5.0 - t * 6.0)) - 0.5) * 0.14 * s;
	float ancho = (0.20 + 0.12 * b) * smoothstep(0.0, 0.7, fuerza) * 1.75 * sqrt(s + 0.06) * pow(1.0 - s, 0.85);
	float k = 1.0 - abs(x) / max(ancho, 0.004);
	k -= (0.25 + 0.75 * s) * 0.75 * ruido(vec2(p.x * 8.0 + fase, p.y * 6.0 - t * 5.5));      // se deshilacha, y arriba se parte y se suelta
	return vec2(clamp(k, 0.0, 1.0) * smoothstep(-0.12, 0.08, y), s);
}

void fragment() {
	vec2 p = vec2((UV.x - 0.5) * 2.0, 1.0 - UV.y);
	float t = reloj;
	float k = 0.0, y = 0.0;
	for (int i = 0; i < 5; i++) {
		vec2 l = lengua(p, float(i), t);
		y = mix(y, l.y, l.x / max(l.x + k, 1e-4));
		k = 1.0 - (1.0 - k) * (1.0 - l.x);                         // donde se tocan, son una
	}
	float cuerpo = smoothstep(0.0, 0.50, k) * (1.0 - 0.45 * smoothstep(0.5, 1.0, y)) * smoothstep(0.0, 0.25, fuerza);
	vec3 c = mix(vec3(0.62, 0.045, 0.004), vec3(0.95, 0.20, 0.015), smoothstep(0.05, 0.45, k));
	c = mix(c, vec3(1.0, 0.50, 0.10), smoothstep(0.35, 0.85, k) * (1.0 - 0.6 * y));
	// las brasas de donde salen
	float brasa = (1.0 - smoothstep(0.35, 1.0, length(vec2(p.x / 0.72, (p.y - 0.10) / 0.085)))) * (0.35 + 0.65 * ruido(vec2(p.x * 8.0 + fase, t * 1.3))) * min(fuerza * 1.6, 1.0);
	c = mix(vec3(0.95, 0.22, 0.02), c, clamp(cuerpo + 1.0 - brasa, 0.0, 1.0));
	cuerpo = max(cuerpo, brasa * 0.65);
	// y las chispas que suben
	for (int i = 0; i < 5; i++) {
		float a = dado(vec2(float(i) + 3.0, floor(fase * 13.0)));
		float va = fract(t * (0.42 + 0.30 * a) + a * 7.0);
		vec2 q = vec2((a - 0.5) * 0.9 + 0.16 * sin(t * 3.0 + a * 40.0) * va, 0.12 + 0.86 * va);
		float d = 1.0 - smoothstep(0.006, 0.020, length((p - q) * vec2(0.5, 1.0)));
		d *= (1.0 - va) * step(0.3, fuerza) * smoothstep(0.0, 0.1, va);
		c = mix(c, vec3(1.0, 0.62, 0.20), d);
		cuerpo = max(cuerpo, d);
	}
	float d = texture(profundidad, SCREEN_UV).r;
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, d, 1.0);
	cuerpo *= clamp((VERTEX.z - v.z / v.w) / 0.08 + 0.35, 0.0, 1.0);
	ALBEDO = c * 1.45 * cuerpo;
	ALPHA = cuerpo * 0.75;
	PREMUL_ALPHA_FACTOR = 1.0;
}
