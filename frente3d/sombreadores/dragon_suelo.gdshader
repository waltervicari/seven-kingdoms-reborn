// Donde pegó la bola de fuego: la onda que llega justo hasta donde hace daño, y el suelo chamuscado, con grietas que siguen encendidas y se apagan. Se pinta sobre lo que se ve ahí
// (el suelo y también el pasto, hasta medio casillero de alto), leyendo la profundidad; en el agua no queda nada. INSTANCE_CUSTOM: x segundos que hace; y el azar; z cuánto dura la mancha; w el alcance, en casilleros. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, depth_test_disabled, cull_disabled, shadows_disabled;

#include "mundo.gdshaderinc"
#include "ruido_fuego.gdshaderinc"
#include "dragon_fuego.gdshaderinc"

uniform float agua = -0.18;
uniform sampler2D hondo : hint_depth_texture, filter_nearest, repeat_disable;
varying flat vec3 medio;
varying flat vec4 suyo;

void vertex() {
	suyo = INSTANCE_CUSTOM;
	vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	medio = MODEL_MATRIX[3].xyz;
	float y = textureLod(mapa_alturas, uv_mundo(p.xz), 0.0).x;
	p.y = max(y, agua) + 0.10;
	VERTEX = p;
	MODELVIEW_MATRIX = VIEW_MATRIX;
}

// a qué distancia está la grieta más cercana, en un suelo que se partió
float grieta(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	float a = 9.0, b = 9.0;
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 g = vec2(float(x), float(y));
			float d = length(g + vec2(dado(i + g + 40.0), dado(i + g + 171.0)) - f);
			b = d < a ? a : min(b, d);
			a = min(a, d);
		}
	}
	return b - a;
}

void fragment() {
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, textureLod(hondo, SCREEN_UV, 0.0).r, 1.0);
	vec3 w = (INV_VIEW_MATRIX * vec4(v.xyz / v.w, 1.0)).xyz;
	vec2 aca = w.xz - medio.xz;
	float suelo = textureLod(mapa_alturas, uv_mundo(w.xz), 0.0).x;
	float seco = smoothstep(agua, agua + 0.10, suelo) * smoothstep(0.62, 0.36, w.y - suelo), sobre = smoothstep(0.62, 0.36, w.y - max(suelo, agua));
	float r = length(aca) / suyo.w, t = suyo.x;
	if (r > 1.32) {
		discard;
	}
	vec2 q = aca + suyo.y * 60.0 + 80.0;
	float n = ruido(q * 2.3) * 0.6 + ruido(q * 6.1) * 0.4, rayos = ruido(normalize(aca + 0.0001) * 3.1 + r * 0.7 + suyo.y * 20.0 + 30.0);
	// la mancha: negra en el medio, deshilachada afuera
	float moja = smoothstep(0.98, 0.36, r + (n - 0.5) * 0.50 + (rayos - 0.5) * 0.50) * smoothstep(1.32, 1.05, r) * smoothstep(0.05, 0.30, t) * smoothstep(suyo.z, suyo.z * 0.55, t);
	float fina = ruido(q * 17.0);
	float mancha = moja * (0.62 + 0.30 * fina) * seco;
	vec3 c = mix(vec3(0.040, 0.030, 0.024), vec3(0.010, 0.008, 0.007), smoothstep(0.7, 0.2, r + 0.3 * (n - 0.5)));
	// las grietas, que laten y se apagan de afuera para adentro
	vec2 tuerce = vec2(ruido(q * 3.1 + 11.0), ruido(q * 3.1 + 47.0)) - 0.5;
	float queda = clamp(1.0 - t / (suyo.z * 0.42) - r * 0.85 + 0.22 * sin(TIME * 2.1 + n * 9.0), 0.0, 1.0), g = 0.0;
	if (moja * queda > 0.002) {        // donde ya se apagó no hay grieta que buscar
		g = 0.45 * smoothstep(0.16, 0.0, grieta(q * 8.5 + tuerce * 3.0)) * smoothstep(0.50, 0.85, ruido(q * 3.7 + 23.0)) * (0.3 + 0.7 * fina) + smoothstep(0.62, 0.90, ruido(mat2(vec2(0.83, 0.56), vec2(-0.56, 0.83)) * q * 27.0 + tuerce * 9.0) * 0.7 + 0.3 * fina) * smoothstep(0.45, 0.8, n);      // de a tramos, y rescoldos sueltos
	}
	float arde = g * moja * queda * seco;
	// la onda: sale rápido, frena en el alcance justo y ahí se borra
	float va = 1.0 - exp(-t * 6.5), filo = r - va;
	float onda = (0.8 * smoothstep(0.03, -0.03, filo) * exp(filo * 8.0) + 0.35 * exp(-pow(filo / 0.03, 2.0))) * smoothstep(0.75, 0.20, t) * (0.25 + 1.5 * rayos * n);
	onda *= step(r, 1.06) * sobre;
	ALBEDO = c * mancha + de_fuego(0.30 + 0.60 * queda) * arde * 1.25 + de_fuego(0.72 - 0.4 * smoothstep(0.1, 0.9, t)) * onda * 0.85;
	ALPHA = clamp(mancha + onda * 0.45, 0.0, 0.94);
	PREMUL_ALPHA_FACTOR = 1.0;
}
