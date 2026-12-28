// Hasta dónde llega la cura del Gran Sanador, en el suelo: los casilleros justos de UnitGod::cast_power (cuatro para cada lado, y una fila sí y una no, uno menos). Del medio
// se abre una roseta como las de Persépolis, hecha de luz en el agua; una onda la lleva hasta el borde, y el borde queda marcado hasta el final.
// COLOR: el suyo. INSTANCE_CUSTOM: x cuánto hace, de 0 a 1; y el azar. reloj: se para en la pausa. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "mundo.gdshaderinc"
#include "ruido_fuego.gdshaderinc"

const float ALCANCE = 4.5;
uniform float agua = -0.18;
uniform float reloj = 0.0;
varying vec2 aca;
varying flat vec4 suyo;
varying flat vec3 tinte;

// a cuánto del borde de lo que alcanza está, en casilleros: más de 0, adentro.
float adentro_de(vec2 p) {
	vec2 q = abs(p);
	return max(max(min(4.5 - q.x, 1.5 - q.y), min(3.5 - q.x, 3.5 - q.y)), min(2.5 - q.x, 4.5 - q.y));
}

// la red de luz del fondo de una pileta
float red(vec2 p, float t) {
	vec2 q = p + vec2(ruido(p * 0.9 + t * 0.35), ruido(p * 0.9 + 17.0 - t * 0.30)) * 1.5;
	float a = abs(ruido(q * 1.7 + vec2(t * 0.22, 0.0)) - 0.5), b = abs(ruido(q * 1.9 - vec2(0.0, t * 0.25) + 31.0) - 0.5);
	return pow(1.0 - clamp(min(a, b) * 8.5, 0.0, 1.0), 3.0);
}

void vertex() {
	suyo = INSTANCE_CUSTOM;
	tinte = COLOR.rgb * COLOR.rgb;
	vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	aca = p.xz - MODEL_MATRIX[3].xz;
	p.y = max(textureLod(mapa_alturas, uv_mundo(p.xz), 0.0).x, agua) + 0.05;
	VERTEX = p;
	MODELVIEW_MATRIX = VIEW_MATRIX;
}

void fragment() {
	float h = suyo.x, filo = adentro_de(aca), lejos = length(aca), a = atan(aca.y, aca.x);
	if (filo <= 0.0) {
		discard;
	}
	float d = lejos / ALCANCE / 1.12;                              // redonda, como en el agua: los casilleros los dice el filo
	float t = reloj + suyo.y * 40.0;
	float n = ruido(aca * 1.3 + vec2(suyo.y * 50.0, -t * 0.5));
	float va = 1.0 - pow(1.0 - clamp(h * 2.3, 0.0, 1.0), 2.2), se_va = smoothstep(1.0, 0.62, h);
	float entro = smoothstep(va + 0.03, va - 0.16, d + (n - 0.5) * 0.06);
	// la onda: un lomo de luz ancho y blando, con la espuma adelante
	float dn = d + (n - 0.5) * 0.05;
	float viva = smoothstep(0.40, 0.22, h);
	float onda = (exp(-pow((dn - va) / 0.045, 2.0)) + 0.30 * exp(-pow((dn - va + 0.09) / 0.060, 2.0)) + 0.14 * exp(-pow((dn - va + 0.22) / 0.04, 2.0))) * viva * (0.35 + 0.65 * smoothstep(1.02, 0.55, d));
	// la roseta: dos vueltas de pétalos
	float giro = a + 0.10 * sin(h * 3.0) , abre = 1.0 - pow(1.0 - clamp(h * 1.9, 0.0, 1.0), 3.0);
	float p1 = abs(cos(giro * 6.0)), p2 = abs(sin(giro * 6.0));
	float r1 = 2.35 * abre * (0.42 + 0.58 * pow(p1 + 1e-4, 0.55)), r2 = 3.35 * abre * (0.55 + 0.45 * pow(p2 + 1e-4, 0.6));
	// cada trazo, un hilo de luz con su halo, que se corta y se mueve como un reflejo
	float tiembla = (ruido(aca * 3.1 + t * 0.5) - 0.5) * 0.16;
	float e1 = lejos - r1 + tiembla, e2 = lejos - r2 - tiembla, e3 = lejos - 0.55 * abre + tiembla * 0.4;
	float petalo = exp(-pow(e1 / 0.035, 2.0)) + 0.30 * exp(-pow(e1 / 0.16, 2.0)) + (0.6 * exp(-pow(e2 / 0.040, 2.0)) + 0.22 * exp(-pow(e2 / 0.18, 2.0))) * step(r1 - 0.1, lejos) + 0.6 * exp(-pow(e3 / 0.04, 2.0));
	petalo += 0.16 * smoothstep(r1, r1 * 0.2, lejos) * pow(p1, 2.0);
	petalo *= (0.15 + 1.5 * n * n + 0.35 * ruido(aca * 5.0 - t)) * smoothstep(0.04, 0.20, h) * smoothstep(0.92, 0.55, h);
	float brilla = red(aca * 1.15, t * 1.6);
	float borde = (0.42 * smoothstep(0.075, 0.0, abs(filo - 0.075)) + 0.42 * pow(smoothstep(0.62, 0.0, filo), 2.0) * (0.25 + 1.5 * brilla)) * smoothstep(0.30, 0.44, h) * (0.15 + 1.25 * ruido(aca * 1.7 + t * 0.7));
	float k = (entro * (0.020 * n + 0.26 * brilla * n * n * 1.6 * smoothstep(1.05, 0.2, h + d * 0.3)) + onda * 0.42 * (0.40 + 0.8 * n) + petalo * 0.95 + borde * 0.50) * se_va * smoothstep(0.0, 0.05, filo);
	vec3 c = mix(tinte, vec3(1.0, 0.93, 0.70), clamp(petalo * 0.55 - onda * 0.2, 0.0, 0.55));      // los pétalos, dorados
	ALBEDO = mix(c, vec3(1.0), clamp(onda * 0.30 + brilla * 0.12, 0.0, 0.4)) * k * 1.25;
	ALPHA = clamp(k * 0.30, 0.0, 0.6);
	PREMUL_ALPHA_FACTOR = 1.0;
}
