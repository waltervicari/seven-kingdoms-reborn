// Hasta dónde llega el miedo del genio, en el suelo (poder_genio.gd): una malla que sigue el relieve, con las UV en casilleros desde el medio. La arena corre en caracol y
// llena los casilleros que alcanza (los de UnitGod::cast_power) y ni uno más; en la orilla se amontona, con brasas de colores. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "ruido_fuego.gdshaderinc"

uniform float hace = 0.0;                     // segundos desde que salió
uniform float dura = 3.0;

float nubes(vec2 p) { return ruido(p) * 0.46 + ruido(p * 2.1 + 7.3) * 0.27 + ruido(p * 4.3 + 3.1) * 0.16 + ruido(p * 9.1 + 1.7) * 0.11; }

// con las esquinas gastadas: es arena que se amontona, no un cuadriculado
float caja(vec2 p, vec2 b) { vec2 q = abs(p) - b + 0.55; return 0.55 - length(max(q, vec2(0.0))) - min(max(q.x, q.y), 0.0); }
float une(float a, float b) { float h = max(0.45 - abs(a - b), 0.0) / 0.45; return max(a, b) + h * h * 0.11; }

// a cuánto del borde de lo que alcanza está, en casilleros: más de 0, adentro. Una fila sí y una no, un casillero menos
float adentro(vec2 p) {
	return une(une(caja(p, vec2(4.5, 1.5)), caja(p, vec2(3.5, 3.5))), caja(p, vec2(2.5, 4.5)));
}

void fragment() {
	vec2 p = UV;
	float r = length(p), a = atan(p.y, p.x), se_va = smoothstep(dura, dura * 0.66, hace);
	float frente = (1.0 - pow(1.0 - clamp(hace / 0.55, 0.0, 1.0), 2.2)) * 5.6;
	if (adentro(p) < -0.10 || r > frente + 1.4) {
		discard;
	}
	float g = a + 1.9 * log(r + 0.40) - hace * 1.9;                 // en caracol, y gira
	vec2 q = vec2(cos(g), sin(g)) * r;
	float n = nubes(q * 1.25 + vec2(0.0, hace * 0.2));
	vec2 z = q * vec2(4.2) + n * 2.0;
	float fino = ruido(z) * 0.50 + ruido(z * 2.1 + 7.3) * 0.30 + ruido(z * 4.3 + 3.1) * 0.20;      // más fino que esto no se ve desde la cámara
	float brazos = 0.5 + 0.5 * sin(g * 3.0 + n * 5.0);
	float d = adentro(p) + 0.16 * (fino - 0.5), va = smoothstep(frente, frente - 0.9, r + (n - 0.5) * 0.8);
	float hay = smoothstep(0.0, 0.20, d) * va;
	float polvo = smoothstep(0.34, 0.74, n * 0.62 + 0.22 * brazos + 0.26 * fino);
	float monton = smoothstep(0.80, 0.05, d) * step(0.0, d);       // contra la orilla se amontona
	float tapa = hay * (0.12 + 0.46 * polvo + 0.42 * monton * smoothstep(0.25, 0.7, fino)) * se_va;
	// un poco de relieve en la arena, como si le diera el sol de costado
	vec2 y0 = q * 1.25 + vec2(0.0, hace * 0.2), y1 = y0 + vec2(0.0875, 0.0625);
	float e = (ruido(y1) - ruido(y0)) * 0.46 + (ruido(y1 * 2.1 + 7.3) - ruido(y0 * 2.1 + 7.3)) * 0.30 + (ruido(y1 * 4.3 + 3.1) - ruido(y0 * 4.3 + 3.1)) * 0.16;
	vec3 c = mix(vec3(0.060, 0.062, 0.070), vec3(0.370, 0.285, 0.185), clamp(polvo * 0.8 + 0.35 * fino, 0.0, 1.0)) * (1.0 - 4.5 * e) * tapa;
	// el corazón, encendido, y las vetas
	float veta = smoothstep(0.080, 0.0, abs(fino - 0.50)) * smoothstep(0.50, 0.72, n) * hay * se_va;
	c += mix(vec3(0.10, 0.66, 0.34), vec3(0.70, 0.42, 0.12), smoothstep(0.45, 0.75, ruido(p * 0.8 + 3.0))) * veta * 0.45;
	c += vec3(0.08, 0.42, 0.24) * exp(-r * r * 0.55) * (0.3 + 0.9 * n) * hay * se_va * 0.8;
	// la orilla: fina y despareja, y le corren brasas
	float corre = 0.35 + 0.65 * smoothstep(0.35, 0.75, ruido(vec2(a * 7.0 - hace * 3.2, r * 1.3)));
	float brasa = smoothstep(0.60, 0.86, ruido(vec2(a * 11.0 - hace * 2.6, d * 9.0 + hace)));
	float orilla = exp(-pow((d - 0.13) / 0.10, 2.0)) * (0.25 + 0.75 * smoothstep(0.35, 0.65, fino)) * smoothstep(dura, dura * 0.55, hace);
	c += (vec3(0.16, 0.50, 0.30) * orilla * corre * 0.60 + vec3(0.85, 0.36, 0.07) * orilla * brasa * smoothstep(0.35, 0.75, fino)) * va;
	// el golpe: un frente de polvo y luz que sale del medio y muere en la orilla
	c += vec3(0.34, 0.44, 0.34) * exp(-pow((r - frente + 0.3 * n) / 0.28, 2.0)) * smoothstep(0.0, 1.2, d) * smoothstep(0.75, 0.2, hace) * (0.3 + 0.9 * fino);
	ALBEDO = c;
	ALPHA = clamp(tapa + 0.30 * orilla * va, 0.0, 1.0);        // y tapa un poco: en la nieve, la luz sola no se vería
	PREMUL_ALPHA_FACTOR = 1.0;
}
