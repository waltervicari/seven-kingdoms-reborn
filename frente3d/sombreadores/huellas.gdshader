// Lo que deja en la nieve el que camina: un paño corto por cada pedazo de camino, con las pisadas o las dos rodadas adentro. Se apoya en el relieve, y sólo se ve
// donde hay nieve: en el nevado, siempre, menos en los caminos; en los otros, donde la que cayó tapa el suelo. Se borran solas, y si nieva, antes.
// INSTANCE_CUSTOM: x cuándo se hizo; y cuánto llevaba andado; z qué lo hizo (guiones/huellas3d.gd). El largo, el de la base. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, skip_vertex_transform;

#include "mundo.gdshaderinc"

uniform float ahora = 0.0;
uniform float dura = 45.0;
uniform float agua = -0.35;
const float DESPEGUE = 0.012;

// de cada una: a cuánto va un pie del otro a lo largo, y a lo ancho; y la mitad del ancho y del largo del pie. Las rodadas no tienen paso
const vec4 PIES[4] = vec4[](vec4(0.17, 0.055, 0.026, 0.052), vec4(0.13, 0.085, 0.036, 0.042), vec4(0.0, 0.20, 0.034, 0.0), vec4(0.30, 0.13, 0.062, 0.095));

varying vec2 q;                     // en casilleros: x a lo ancho, y a lo largo
varying flat vec3 suyo;             // edad de 0 a 1, lo andado, qué es
varying vec2 en;

void vertex() {
	float largo = length(MODEL_MATRIX[2].xyz);
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec4 m = textureLod(mapa_alturas, uv_mundo(w.xz), 0.0);
	suyo = vec3((ahora - INSTANCE_CUSTOM.x) / dura, INSTANCE_CUSTOM.yz);
	q = vec2(VERTEX.x, VERTEX.z * largo + INSTANCE_CUSTOM.y);
	en = w.xz;
	bool nada = suyo.x < 0.0 || suyo.x > 1.0 || m.x < agua + 0.03;
	w.y = m.x + DESPEGUE;
	VERTEX = (VIEW_MATRIX * vec4(w, 1.0)).xyz;
	NORMAL = normalize(mat3(VIEW_MATRIX) * normalize(vec3(m.y, 1.0, m.z)));
	POSITION = nada ? vec4(0.0, 0.0, 0.0, 1.0) : PROJECTION_MATRIX * vec4(VERTEX, 1.0);
}

// adentro 1, y afuera 0; en el borde, blando
float pisada(vec2 p, vec4 pie) {
	if (pie.x == 0.0)
		return smoothstep(pie.z * 1.3, pie.z * 0.6, abs(abs(p.x) - pie.y));
	float cual = floor(p.y / pie.x), lado = mod(cual, 2.0) * 2.0 - 1.0;
	vec2 d = vec2(p.x - lado * pie.y, p.y - (cual + 0.5) * pie.x) / pie.zw;
	return smoothstep(1.35, 0.65, length(d));
}

void fragment() {
	vec4 r = texture(mapa_ruido, en * 1.7);
	vec4 pie = PIES[int(suyo.z)];
	vec2 p = q + (r.xy - 0.5) * 0.030;
	float hundido = pisada(p, pie);
	float alto = pisada(p - vec2(0.0, 0.024), pie);      // el reborde, del lado de donde se mira
	vec2 um = uv_mundo(en);
	float tierra = textureLod(mapa_mascaras, um, 0.0).x;
#ifdef NEVADO
	float hay = 1.0 - smoothstep(0.25, 0.60, tierra);
#else
	float hay = nieve > 0.0 ? smoothstep(0.25, 0.75, capa_de_nieve(se_junta(um), donde_nieva(en, 0.0, textureLod(mapa_zonas, um, 0.0).b) + 0.58 * tierra)) : 0.0;
#endif
	float queda = smoothstep(1.0, 0.45, suyo.x + 0.25 * (r.z - 0.5));
	ALBEDO = mix(NIEVE * 1.12, NIEVE * vec3(0.30, 0.37, 0.50), hundido);
	ALPHA = max(hundido * 0.92, alto * 0.45) * hay * queda;
	ROUGHNESS = 0.95;
	SPECULAR = 0.1;
	if (ALPHA < 0.01) { discard; }
}
