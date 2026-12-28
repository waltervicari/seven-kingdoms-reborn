// La nube de tormenta que lleva a Thor: copos que hierven y giran despacio, panza oscura, lomo al sol y relámpagos adentro. Ver thor_volumen.gdshaderinc.
// INSTANCE_CUSTOM: x el reloj; y el azar; z cuánto relampaguea; w la despedida: de 0 a 1 sube y lo tapa, y de 1 a 2 se deshace. COLOR: xz, cuánto se corre el viento; y, cuánto más grande es de lo que se modeló; alfa, cuánta hay.
// GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, depth_test_disabled, cull_front, shadows_disabled;

#include "thor_volumen.gdshaderinc"

vec2 hay(vec3 p) {
	float sube = clamp(suyo.w, 0.0, 1.0), se_va = clamp(suyo.w - 1.0, 0.0, 1.0);
	// en marcha, y al irse, la caja es más alta: el medio de la nube queda siempre abajo
	p /= 1.0 + tinte.g;
	vec3 q = p - vec3(0.0, mix(-mitad.y / (1.0 + tinte.g) + 0.62, 0.0, sube), 0.0);
	q.z += tinte.b * max(-q.z, 0.0) * 0.35;            // la cola que deja al andar
	vec3 r = mix(vec3(1.22, q.y < 0.0 ? 0.42 : 0.50, 1.00), vec3(0.92, 1.05, 0.92) * (1.0 - 0.45 * se_va), sube);
	float e = 1.0 - length(q / r);
	if (e < -0.35) {
		return vec2(0.0);
	}
	float g = suyo.x * mix(0.10, 1.2, sube) + suyo.y * 6.28;
	vec3 v = vec3(cos(g) * q.x - sin(g) * q.z, q.y, sin(g) * q.x + cos(g) * q.z);
	vec3 n = texture(ruido_, v * vec3(0.36, 0.42, 0.36) + vec3(suyo.y * 3.7, -suyo.x * 0.035, suyo.y)).rgb;
	float fino = texture(ruido_, v * 1.05 + vec3(0.0, -suyo.x * 0.09, suyo.y * 5.0)).g;
	// torres: copos grandes arriba, y la panza pareja
	float d = e * 1.85 + (n.r - 0.50) * 1.45;
	d -= (1.0 - fino) * 0.34 * (1.0 - clamp(d, 0.0, 1.0));
	return vec2(clamp(d * 1.8 - se_va * 1.9, 0.0, 1.0) * tinte.a, 0.0);
}

vec3 propia(vec3 p, float d) {
	p /= 1.0 + tinte.g;
	float k = floor(suyo.x * 1.7 + suyo.y * 9.0);
	vec3 c = vec3(sin(k * 12.9) * 0.62, -mitad.y / (1.0 + tinte.g) + 0.74 + 0.14 * sin(k * 7.3), cos(k * 5.1) * 0.50);
	float l = length((p - c) * vec3(1.0, 1.3, 1.0));
	float brillo_ = suyo.z * (2.2 * exp(-l * l * 9.0) + 0.50 * exp(-l * 2.2));
	// el relámpago mismo: un hilo quebrado que corre por adentro mientras alumbra
	if (suyo.z > 0.05 && l < 0.75) {
		vec2 h = texture(ruido_, p * 0.62 + vec3(k * 0.37, k * 0.11, suyo.y)).rg - vec2(0.5, 0.5);
		brillo_ += suyo.z * 9.0 * smoothstep(0.075, 0.0, abs(h.x)) * smoothstep(0.10, 0.0, abs(h.y)) * (1.0 - l / 0.75);
	}
	return vec3(0.40, 0.64, 1.0) * brillo_;
}

#include "thor_caminar.gdshaderinc"

void fragment() {
	vec4 c = caminar(SCREEN_UV, FRAGCOORD, INV_PROJECTION_MATRIX, 13.0, vec3(0.115, 0.118, 0.140), vec3(0.4));
	ALBEDO = c.rgb;
	ALPHA = c.a;
}
