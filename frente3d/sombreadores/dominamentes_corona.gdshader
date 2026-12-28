// La corona de hilos que se le cierra en la cabeza a cada alcanzado por el Dominamentes: una faja que da la vuelta entera, con hebras que se cruzan y corren.
// La malla da x, el ángulo de 0 a 1, e y, el alto de 0 a 1. COLOR: el suyo. INSTANCE_CUSTOM: x cuánto brilla; y el azar; z cuánto hace, de 0 a 1: al final se desarma.
// Lo pone guiones/dominamentes3d.gd. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "ruido_fuego.gdshaderinc"

uniform float claro = 0.0;                                        // 1 sobre la nieve: sumar luz ahí no se ve, y va de su color y tapando más
varying flat vec3 suyo;
varying flat vec3 tinte;
varying vec2 en;

void vertex() {
	suyo = INSTANCE_CUSTOM.xyz;
	tinte = COLOR.rgb * COLOR.rgb;
	en = VERTEX.xy;
	float a = VERTEX.x * TAU;
	float r = 1.0 + 0.14 * sin(a * 3.0 + TIME * 3.0 + suyo.y * 20.0) * VERTEX.y;      // no es un aro de juguete: se ondea
	VERTEX = vec3(cos(a) * r, VERTEX.y + 0.22 * sin(a * 2.0 - TIME * 2.4 + suyo.y * 9.0), sin(a) * r);
	NORMAL = vec3(cos(a), 0.0, sin(a));
}

void fragment() {
	float u = en.x * TAU, y = en.y * 2.0 - 1.0, k = 0.0, az = suyo.y * 30.0;
	for (int i = 0; i < 4; i++) {
		float f = float(i);
		float c = 0.62 * sin(u * (2.0 + mod(f, 2.0)) * (mod(f, 2.0) < 0.5 ? 1.0 : -1.0) + TIME * (2.2 + f * 0.7) + az + f * 1.9);
		float viva = 0.35 + 0.65 * smoothstep(0.25, 0.75, ruido(vec2(en.x * 9.0 + f * 7.0 - TIME * 1.4, az + f)));
		k += 0.055 / (abs(y - c) + 0.055) * viva * (1.0 - 0.15 * f);
	}
	k = max(k - 0.20, 0.0) * smoothstep(1.0, 0.72, abs(y));
	float roto = ruido(vec2(en.x * 24.0, en.y * 5.0 + az));
	k *= smoothstep(suyo.z * 1.6 - 1.25, suyo.z * 1.6 - 1.05, roto) * suyo.x;
	k *= FRONT_FACING ? 1.0 : 0.7;
	ALBEDO = mix(tinte, vec3(1.0, 0.92, 1.0), clamp(k * 0.45 - 0.15, 0.0, 0.8)) * k * 1.7;
	ALPHA = clamp(k * 0.95, 0.0, 0.9);
	ALPHA = mix(ALPHA, clamp(ALPHA * 1.7, 0.0, 0.92), claro);
	ALBEDO = mix(ALBEDO, tinte * vec3(0.55, 0.40, 0.72) * ALPHA, claro * 0.85);
	PREMUL_ALPHA_FACTOR = 1.0;
}
