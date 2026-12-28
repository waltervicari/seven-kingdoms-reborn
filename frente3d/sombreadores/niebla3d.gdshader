// Niebla de guerra: una sola pasada sobre la pantalla que lee la profundidad, ve qué casillero hay en cada punto y lo
// tapa u oscurece. Así cubre suelo, árboles y edificios sin tocar ningún otro sombreador. GPL-3.0-or-later
shader_type spatial;
render_mode unshaded, blend_mix, depth_test_disabled, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "mundo.gdshaderinc"

uniform sampler2D profundidad : hint_depth_texture, filter_nearest, repeat_disable;
uniform sampler2D vista_antes : filter_linear, repeat_disable;      // R: explorado; G: cuánto se ve ahora
uniform sampler2D vista : filter_linear, repeat_disable;
uniform float mezcla = 1.0;                                         // entre la foto anterior y la última
uniform float orilla = 18.0;                                        // afuera del mapa, a cuántos casilleros ya no se ve nada

const vec3 OSCURO = vec3(0.010, 0.012, 0.015);
const vec3 RECUERDO = vec3(0.045, 0.055, 0.070);
const vec3 BRUMA = vec3(0.075, 0.090, 0.105);                      // lo de afuera del mapa: además de más oscuro, más gris

void vertex() {
	POSITION = vec4(VERTEX.xy, 1.0, 1.0);
}

vec2 se_ve(vec2 p) {
	vec2 uv = uv_mundo(p);
	return mix(textureLod(vista_antes, uv, 0.0).rg, textureLod(vista, uv, 0.0).rg, mezcla);
}

void fragment() {
	float d = texture(profundidad, SCREEN_UV).r;
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, d, 1.0);
	vec3 w = (INV_VIEW_MATRIX * vec4(v.xyz / v.w, 1.0)).xyz;
	float lejos = afuera(w.xz);
	vec2 borde = orilla_de(w.xz), e = se_ve(borde);
	// lo de afuera se copia de adentro (adentro(), en mundo.gdshaderinc), pero se ve sólo si se ve todo lo que hay desde la orilla hasta ahí: si no, del otro
	// lado de una franja sin explorar asomaba lo de más adentro
	if (lejos > 0.0) {
		vec2 copia = adentro(w.xz);
		for (int k = 1; k <= 4; k++)
			e = min(e, se_ve(mix(borde, copia, float(k) / 4.0)));
	}
	e.r *= float(d > 0.0);                                           // profundidad 0: ahí no hay nada dibujado
	// en el límite de dos casilleros e.r vale 0,5: de ahí para afuera no se ve nada, tampoco un poco
	float nube = texture(mapa_ruido, w.xz * 0.11 + TIME * 0.004).x;
	float explorado = smoothstep(0.52 + 0.16 * nube, 0.90, e.r);
	float sombra = (1.0 - smoothstep(0.0, 0.9, e.g)) * (0.50 + 0.14 * nube);
	// afuera, primero queda en sombra, para que se note dónde termina el mapa, y después se pierde. El borde de la sombra es blando y va y viene a lo largo
	// de la orilla, como el de una nube, para que no sea una raya; pero yendo derecho hacia afuera nunca vuelve a aclarar: eso dejaba manchas negras sueltas
	float bruma = 0.0;
	if (lejos > 0.0) {
		float onda = textureLod(mapa_ruido, borde * 0.021, 0.0).w, onda_chica = textureLod(mapa_ruido, borde * 0.057, 0.0).w;
		float queda = 1.0 - smoothstep(0.0, orilla * (0.72 + 0.28 * onda), lejos);
		explorado *= queda * queda;
		bruma = smoothstep(0.0, 2.4 + 2.8 * onda_chica, lejos);
		sombra = 1.0 - (1.0 - sombra) * (1.0 - 0.52 * bruma);
	}
	ALBEDO = mix(OSCURO, mix(RECUERDO, BRUMA, bruma), explorado);
	ALPHA = 1.0 - explorado * (1.0 - sombra);
}
