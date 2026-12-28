// El suelo donde uNkulunkulu siembra su poder (poder_unkulunkulu.gd): raíces de luz que se abren desde el medio del casillero, y el casillero, que reverdece. Es una malla que
// sigue el relieve, con las UV en casilleros desde el medio. venas: rojo, dónde hay; verde, cuándo le toca. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "ruido_fuego.gdshaderinc"

uniform sampler2D venas : hint_default_black, filter_linear_mipmap, repeat_disable;
uniform float hace = 0.0;
uniform float seca = 0.0;

void fragment() {
	vec2 p = UV;
	vec4 v = texture(venas, p / 3.2 + 0.5);
	float abre = 1.15 * (1.0 - exp(-hace * 2.6));
	float llega = smoothstep(v.g - 0.02, v.g + 0.06, abre), frente = exp(-pow((abre - v.g) / 0.07, 2.0));
	float n = ruido(p * 6.0) * 0.6 + ruido(p * 15.0) * 0.4;
	float queda = 1.0 - smoothstep(0.0, 0.85, seca + 0.25 * (n - 0.5) * step(0.01, seca));
	float corre = 0.55 + 0.75 * pow(0.5 + 0.5 * sin(v.g * 22.0 - hace * 8.0), 3.0);
	float raiz = pow(v.r, 3.6) * llega, halo = textureLod(venas, p / 3.2 + 0.5, 4.0).r * llega;
	vec3 c = mix(vec3(0.10, 0.70, 0.02), vec3(0.95, 0.72, 0.10), smoothstep(0.55, 1.0, v.r)) * raiz * (corre * 0.95 + 1.8 * frente) * 0.80;
	c += vec3(0.05, 0.30, 0.02) * halo * (0.25 + 0.5 * corre);
	// el casillero: verde vivo hasta el borde, que se deshilacha apenas
	float d = 0.5 - max(abs(p.x), abs(p.y)) + 0.05 * (n - 0.5);
	float en = smoothstep(0.0, 0.05, d) * smoothstep(0.0, 0.55, hace);
	float orilla = smoothstep(0.16, 0.0, abs(d - 0.05)) * smoothstep(0.1, 0.7, hace);
	c += vec3(0.16, 0.34, 0.05) * en * (0.25 + 0.85 * n) * 0.22 + vec3(0.62, 0.85, 0.20) * orilla * (0.35 + 0.65 * n) * 0.20;
	c += vec3(1.0, 0.86, 0.45) * exp(-dot(p, p) * 7.0) * (0.06 + 0.9 * exp(-hace * 5.0));
	// y la tierra, removida donde salen
	float tierra = smoothstep(0.62, 0.25, length(p) + 0.35 * (n - 0.5)) * smoothstep(0.0, 0.15, hace);
	float tapa = clamp(0.68 * tierra + 0.34 * en + 0.40 * raiz + 0.85 * halo, 0.0, 0.88);       // la tierra oscura alrededor es lo que hace que la raíz brille, en el pasto y en la nieve
	c += vec3(0.055, 0.036, 0.020) * tierra;
	ALBEDO = c * queda;
	ALPHA = tapa * queda;
	PREMUL_ALPHA_FACTOR = 1.0;
}
