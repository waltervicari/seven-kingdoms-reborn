// Hasta dónde llega el poder de Isis, en el suelo (poder_isis.gd): un charco de sol que se mueve como la luz en el fondo del agua, y alrededor del pueblo un cerco de
// jeroglíficos que se escribe solo. La malla sigue el relieve, con las UV en casilleros desde el medio. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform sampler2D hoja : filter_linear_mipmap, repeat_disable;
uniform float hace = 0.0;          // segundos desde que salió
uniform float dura = 3.4;
uniform float radio = 2.85;
uniform float signos = 28.0;       // cuántos en el cerco; 0, sin cerco

float dado(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

float ruido(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(dado(i), dado(i + vec2(1, 0)), f.x), mix(dado(i + vec2(0, 1)), dado(i + vec2(1, 1)), f.x), f.y);
}

float raya(float d, float ancho) { return exp(-pow(d / ancho, 2.0)); }

void fragment() {
	vec2 p = UV;
	float r = length(p), a = atan(p.y, p.x), q = r / radio;
	float se_va = smoothstep(dura, dura * 0.66, hace);
	float abre = 1.0 - pow(1.0 - clamp((hace - 0.12) / 0.75, 0.0, 1.0), 3.0);
	// el charco de sol
	vec2 s = p * 1.5;
	float n = ruido(s + vec2(hace * 0.5, -hace * 0.3) + 1.3 * ruido(s * 0.8 - hace * 0.4));
	float m = ruido(s * 1.9 - vec2(hace * 0.45, hace * 0.6) + 1.1 * ruido(s * 1.3 + hace * 0.3));
	float red = pow(1.0 - abs(n - m), 9.0);
	float charco = smoothstep(1.02, 0.30, q / max(abre, 0.05));
	vec3 c = vec3(1.0, 0.50, 0.12) * charco * 0.12 + vec3(1.0, 0.70, 0.28) * red * charco * 0.42;
	// la ola que lo abre
	c += vec3(1.0, 0.72, 0.30) * raya(q - 1.05 * abre, 0.07) * (0.6 + 0.8 * ruido(vec2(a * 5.0, hace * 3.0))) * smoothstep(1.1, 0.5, hace) * 0.55;
	float tapa = 0.0;
	if (signos > 0.5) {
		const float ALTO = 0.46;
		float g = a + hace * 0.07, u = fract(g / 6.28318) * signos, i = floor(u);
		vec2 uv = vec2(fract(u), 0.5 + (r - radio) / ALTO);
		uv.x = (uv.x - 0.5) * (6.28318 * radio / signos) / ALTO + 0.5;
		float escrito = smoothstep(0.0, 0.22, hace - 0.30 - 0.75 * fract((i + 0.5) / signos * 2.0));      // de dos puntas a la vez
		float recien = escrito * smoothstep(0.9, 0.0, hace - 0.30 - 0.75 * fract((i + 0.5) / signos * 2.0));
		if (uv.x > 0.01 && uv.x < 0.99 && uv.y > 0.01 && uv.y < 0.99) {
			float cual = 5.0 + mod(i * 2.0 + 1.0, 9.0);      // el trono, no: sin saber, es una b
			vec2 h = texture(hoja, (vec2(mod(cual, 4.0), floor(cual / 4.0)) + vec2(1.0 - uv.x, 1.0 - uv.y)) * 0.25).rg;
			c += (vec3(1.0, 0.62, 0.20) * h.r * 1.25 + vec3(1.0, 0.42, 0.06) * h.g * 0.50) * escrito * (1.0 + 1.4 * recien);
			tapa = max(h.r * 0.92, h.g * 0.45) * escrito;
		}
		float vivo = 0.65 + 0.6 * ruido(vec2(a * 9.0 - hace * 2.0, 3.0));
		float aro = raya(r - radio - ALTO * 0.56, 0.028) + raya(r - radio + ALTO * 0.56, 0.028) + 0.22 * raya(r - radio, 0.34);
		c += vec3(1.0, 0.52, 0.12) * aro * vivo * smoothstep(0.35, 0.95, hace) * 0.85;
		tapa = max(tapa, 0.30 * smoothstep(ALTO * 0.62, ALTO * 0.48, abs(r - radio)) * smoothstep(0.35, 0.95, hace));      // la banda, apenas más oscura
		tapa = max(tapa, 0.45 * (aro - 0.22) * smoothstep(0.35, 0.95, hace));
	}
	ALBEDO = c * se_va;
	ALPHA = clamp(tapa * se_va, 0.0, 1.0);
	PREMUL_ALPHA_FACTOR = 1.0;
}
