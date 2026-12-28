// Hasta dónde llega el Dominamentes, pintado en el suelo: la zona justa que alcanza en la simulación (UnitGod::cast_power: cuatro casilleros para cada lado, y cada dos filas uno
// menos en las puntas). Primero se junta hacia el medio; después una onda la recorre hasta el borde, seguida de otras más flojas que se cruzan como
// en el agua, y el borde queda marcado mientras tira de los hilos. COLOR: el suyo. INSTANCE_CUSTOM: x cuánto hace, de 0 a 1; y el azar.
// Lo pone guiones/dominamentes3d.gd. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "mundo.gdshaderinc"
#include "ruido_fuego.gdshaderinc"

const float GOLPE = 0.06;                                        // dominamentes3d.gd
uniform float agua = -0.18;
uniform float claro = 0.0;                                        // 1 sobre la nieve: sumar luz ahí no se ve, y va de su color y tapando más
varying vec2 aca;
varying flat vec2 suyo;
varying flat vec3 tinte;

float adentro_de(vec2 p) {
	vec2 q = abs(p);
	return max(max(min(4.5 - q.x, 1.5 - q.y), min(3.5 - q.x, 3.5 - q.y)), min(2.5 - q.x, 4.5 - q.y));
}

// el lomo de un ruido: hilos finos que se ramifican
float hebras(vec2 p, float fino) {
	return fino / (abs(ruido(p) * 2.0 - 1.0) + fino);
}

void vertex() {
	suyo = INSTANCE_CUSTOM.xy;
	tinte = COLOR.rgb * COLOR.rgb;
	vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	aca = p.xz - MODEL_MATRIX[3].xz;
	p.y = max(textureLod(mapa_alturas, uv_mundo(p.xz), 0.0).x, agua) + 0.05;
	VERTEX = p;
	MODELVIEW_MATRIX = VIEW_MATRIX;
}

void fragment() {
	float h = suyo.x, filo = adentro_de(aca), lejos = length(aca), az = suyo.y * 50.0;
	if (filo <= 0.0) {
		discard;
	}
	vec2 corre = 0.55 * vec2(ruido(aca * 0.9 + az + TIME * 0.25), ruido(aca * 0.9 - az - TIME * 0.21)) - 0.27;
	vec2 p = aca + corre;
	float l = length(p), a = atan(p.y, p.x);
	// 1: se junta. Hilos que corren hacia el medio
	float junta = smoothstep(0.0, 0.03, h) * smoothstep(GOLPE + 0.03, GOLPE - 0.01, h);
	float hacia = junta <= 0.0 ? 0.0 : hebras(vec2(a * 3.5 + 1.2 * l, l * 1.1 + TIME * 3.2 + az), 0.06) * smoothstep(4.6, 0.6, l + 4.0 * (1.0 - junta));
	// 2: el golpe
	float va = 5.6 * (1.0 - pow(1.0 - clamp((h - GOLPE) / 0.24, 0.0, 1.0), 2.0)), sale = step(GOLPE, h);
	float gasta = smoothstep(GOLPE + 0.30, GOLPE + 0.10, h);
	float onda = sale * gasta <= 0.0 ? 0.0 : (exp(-pow((l - va) / mix(0.13, 0.09, claro), 2.0)) * (0.45 + 0.75 * ruido(vec2(a * 7.0 + az, l * 1.6 - TIME * 1.5))) + 0.55 * exp(-pow((l - va + 0.30) / 0.10, 2.0)) * hebras(vec2(a * 6.0, l * 2.0 + az), 0.10) + 0.20 * smoothstep(va - 1.3, va, l) * step(l, va) * (0.45 + 0.9 * ruido(p * 2.2 + az))) * sale * gasta;
	// 3: queda tirando. Anillos que vuelven hacia el medio, cruzados con otros corridos: aguas de seda
	float queda = smoothstep(GOLPE + 0.05, GOLPE + 0.22, h) * smoothstep(1.0, 0.72, h) * step(l, va + 0.3);
	float aguas = sin(l * 7.5 + TIME * 5.0) + sin(length(p - vec2(0.9, 0.5)) * 7.1 + TIME * 4.2) + sin(length(p + vec2(0.6, 0.9)) * 6.6 + TIME * 4.6);
	float seda = smoothstep(1.1, 2.6, abs(aguas)) * (0.35 + 0.65 * ruido(aca * 1.8 + az));
	float red = hebras(p * 1.5 + vec2(0.0, TIME * 0.35), 0.045) * hebras(p * 2.6 - vec2(TIME * 0.4, az), 0.16);
	float borde = (0.050 / (abs(filo - 0.09 - 0.05 * corre.x) + 0.050) * smoothstep(0.55, 0.05, filo) + 0.17 * smoothstep(0.7, 0.0, filo)) * smoothstep(0.01, 0.08, h) * smoothstep(1.0, 0.80, h);
	borde *= 0.60 + 0.55 * ruido(vec2(a * 5.0 + TIME * 0.9, az));
	float k = hacia * junta * 0.75 + onda * 0.95 + queda * (0.13 * seda + 0.42 * red) * (0.55 + 0.45 * smoothstep(0.0, 3.0, lejos)) + borde * (0.24 + 0.14 * sale);
	k *= smoothstep(0.0, 0.06, filo);
	ALBEDO = mix(tinte, vec3(1.0, 0.88, 1.0), clamp(onda * 0.45 + borde * 0.06, 0.0, 0.6)) * k * 1.35;
	ALPHA = clamp(k * 1.05 + 0.04 * (queda + junta) * smoothstep(0.0, 0.5, filo), 0.0, 0.88);
	ALPHA = mix(ALPHA, clamp(ALPHA * 1.7, 0.0, 0.92), claro);
	ALBEDO = mix(ALBEDO, tinte * ALPHA * 0.62, claro * 0.85);
	PREMUL_ALPHA_FACTOR = 1.0;
}
