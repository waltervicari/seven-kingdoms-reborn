// Lo que un barco le hace al agua: la sombra y el hilo de espuma contra el casco, los dos bigotes que abre la proa, la estela que deja la popa y, cuando se
// hunde, el remolino. Va en un plano acostado al ras del agua, uno por barco (guiones/estelas3d.gd), y se dibuja después del agua, que no se toca.
// La espuma sale de las mismas texturas que la del agua y está quieta en el mundo: el barco pasa y la deja atrás. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back, shadows_disabled;
#include "mundo.gdshaderinc"

uniform sampler2D olas : filter_linear_mipmap_anisotropic, repeat_enable;     // la del agua: normal xy, burbujas, altura
const vec3 ESPUMA = vec3(0.74, 0.78, 0.76);
const vec3 HONDO = vec3(0.012, 0.040, 0.050);

varying vec2 p;                 // respecto del barco: x a babor, y hacia la proa
varying vec2 mundo;
varying flat vec4 casco;        // hasta dónde llega a flote: hacia proa, hacia popa, medio ancho; y dónde van los flotadores (0 = no tiene)
varying flat vec4 hace;         // marcha de 0 a 1; segundos desde que se empezó a hundir, o -1; azar

void vertex() {
	p = VERTEX.xz;
	mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
	casco = COLOR;
	hace = INSTANCE_CUSTOM;
}

// Cuánto falta para la línea de flotación: negativo, adentro. proa y popa = su largo para cada lado; ancho = la mitad
float borde(vec2 q, float proa, float popa, float ancho) {
	float l = q.y > 0.0 ? proa : popa, e = q.y > 0.0 ? 1.9 : 3.2;
	vec2 u = max(abs(q) / vec2(ancho, l), vec2(0.02));
	float f = pow(u.x, 1.7) + pow(u.y, e) - 1.0;
	return f / length(vec2(1.7 * pow(u.x, 0.7) / ancho, e * pow(u.y, e - 1.0) / l));
}

void fragment() {
	float marcha = hace.x, muere = hace.y;
	float t = TIME;
	float n1 = texture(mapa_ruido, mundo * 0.47 + t * vec2(0.010, -0.007)).x, n2 = texture(mapa_ruido, mundo * 1.7 - t * 0.02).y;
	float burbuja = texture(olas, mundo * 0.55 + t * vec2(0.006, 0.004)).b * 0.6 + texture(olas, mundo * 1.27 - t * 0.009).b * 0.4;
	float vivo = muere < 0.0 ? 1.0 : smoothstep(0.5, 0.0, muere);
	float d = borde(p, casco.x, casco.y, casco.z);
	float flota = 9.0;
	if (casco.w > 0.0) {
		flota = borde(vec2(abs(p.x) - casco.w, p.y + 0.08), 0.33, 0.50, 0.095);
		d = min(d, flota);
	}

	// contra el casco: un hilo que se afina y se corta, y burbuja donde pega la ola
	float hilo = smoothstep(0.018 + 0.050 * smoothstep(0.30, 0.70, n1) * (0.6 + 0.8 * marcha), 0.0, abs(d)) * smoothstep(0.20, 0.60, n1 * 0.6 + n2 * 0.4);
	float ruedo = smoothstep(0.05 + (0.10 + 0.10 * marcha) * n1, 0.01, abs(d)) * smoothstep(0.44, 0.66, burbuja);
	float cuanta = max(hilo * 0.80, ruedo * mix(0.45, 0.75, marcha)) * vivo;

	// los bigotes: nacen en la proa y se abren para atrás
	float atras = casco.x - p.y;
	float abre = 0.03 + 0.30 * atras + 0.02 * sin(atras * 7.0 + t * 2.0);
	float grueso = 0.030 + 0.045 * atras;
	float bigote = exp(-pow((abs(p.x) - abre) / grueso, 2.0)) * smoothstep(-0.02, 0.10, atras) * smoothstep(2.6, 0.3, atras);
	float ola = smoothstep(0.30, 0.75, texture(olas, vec2(atras * 0.9 - t * 0.10, p.x * 0.5)).b * 0.6 + n2 * 0.5);
	// la estela: revuelta, del ancho de la popa, y se va deshaciendo
	float sale = -casco.y - p.y;
	float ancha = casco.z * (0.75 + 0.16 * sale);
	float cola = smoothstep(ancha + 0.08, ancha * 0.55, abs(p.x) + 0.10 * (n1 - 0.5)) * smoothstep(-0.15, 0.10, sale) * exp(-max(sale, 0.0) * 0.95);
	float revuelta = smoothstep(0.62 - 0.42 * exp(-max(sale, 0.0) * 1.4), 0.86, burbuja * 0.75 + n2 * 0.35);
	cuanta = max(cuanta, max(bigote * ola * 0.72, cola * revuelta * 0.80) * marcha * vivo);

	// se hunde: hierve en el medio y se abre un aro
	if (muere >= 0.0) {
		float r = length(p * vec2(1.0, 0.72)), aro = 0.45 + 0.42 * pow(max(muere, 0.0), 0.7);
		float hierve = smoothstep(aro * 0.95, 0.10, r + 0.30 * (n1 - 0.5)) * smoothstep(0.30 + 0.16 * muere, 0.62 + 0.10 * muere, burbuja * 0.7 + n2 * 0.4);
		float anillo = smoothstep(0.13, 0.0, abs(r - aro - 0.22 * (n1 - 0.5))) * smoothstep(0.42, 0.66, n1 * 0.45 + burbuja * 0.35 + n2 * 0.2);
		cuanta = max(cuanta, max(hierve * 0.95, anillo * 0.36) * smoothstep(0.0, 0.25, muere) * smoothstep(3.6, 1.3, muere));
	}

	// el reflejo oscuro de la madera, que es lo que lo apoya en el agua
	float sombra = smoothstep(0.24, -0.02, d) * 0.50 * vivo;
	float espuma = clamp(cuanta, 0.0, 1.0);
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	ALBEDO = mix(HONDO, ESPUMA, espuma / max(espuma + sombra * (1.0 - espuma), 0.001));
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
	ALPHA = espuma + sombra * (1.0 - espuma);
}
