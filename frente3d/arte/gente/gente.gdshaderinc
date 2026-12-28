// Material de la gente de las diez etnias. Da lo mismo que soldado.gdshaderinc (sobra, PREPARAR y vestir), así que lo usa la misma multitud
// (soldado_tropa.gdshaderinc). De una textura por etnia salen los nueve aspectos, y del "tono" de cada uno, su gorro, tez, pelo y tinte.
// 7k-moderno. GPL-3.0-or-later.

#ifndef FILTRO
#define FILTRO filter_linear_mipmap_anisotropic
#endif
uniform sampler2D tex_color : source_color, FILTRO, repeat_disable;
uniform sampler2D tex_normal : hint_normal, FILTRO, repeat_disable;
uniform sampler2D tex_orm : hint_default_white, FILTRO, repeat_disable;
// En general: R = color del reino, G = piel, B = tela que cambia de tinte. En la cara: R = bigote, G = pelo, B = barba.
uniform sampler2D tex_mascara : hint_default_black, filter_linear_mipmap, repeat_disable;
uniform float relieve : hint_range(0.0, 2.0) = 1.0;
// lo propio de cada etnia (arte/gente/etnias/*.py)
uniform vec3 tez_clara = vec3(1.08, 1.02, 0.98);
uniform vec3 tez_oscura = vec3(0.72, 0.66, 0.60);
uniform vec3 pelo_1 = vec3(0.010);
uniform vec3 pelo_2 = vec3(0.016, 0.011, 0.008);
uniform vec3 pelo_3 = vec3(0.030, 0.016, 0.008);
uniform vec3 pelo_4 = vec3(0.010);
uniform float con_barba = 0.3;       // qué parte la lleva entera; con_bigote cuenta a los que llevan sólo bigote
uniform float con_bigote = 0.2;

const float CARA = 6.0;
const float PELO = 7.0;
const float BARBA = 8.0;

varying flat float parte;
varying flat vec3 tela;
varying flat vec3 pelo;
varying flat vec2 rasgo;             // barba, bigote
varying flat vec3 tez;
varying flat vec3 tinte;
varying flat float brillo;

float azar(float tono, float k) { return fract(fract(tono * (7.31 + k * 3.977) + k * 0.377) * (31.7 + k * 5.13)); }

// Clases 1, 2 y 3: tres gorros en el mismo lugar, de los que cada uno lleva uno; la 4 va con el 1 y el 2. La 8 es la barba.
bool sobra(float clase, float tono) {
	if (clase > 7.5) { return azar(tono, 4.0) >= con_barba; }
	if (clase < 0.5 || clase > 4.5) { return false; }
	float a = azar(tono, 1.0);
	float gorro = a < 0.45 ? 1.0 : (a < 0.75 ? 2.0 : 3.0);
	return clase > 3.5 ? gorro == 3.0 : clase != gorro;
}

vec3 su_tela(float tono, vec3 reino) {
	float luz = dot(reino, vec3(0.2126, 0.7152, 0.0722));
	return mix(reino, vec3(luz * 1.2), azar(tono, 2.0) * 0.05) * mix(0.78, 1.06, azar(tono, 3.0));      // casi sin gris: el naranja y el amarillo se lavan
}

vec2 su_rasgo(float tono) {
	float a = azar(tono, 4.0);
	return vec2(a < con_barba ? 1.0 : 0.0, a < con_barba + con_bigote ? 1.0 : 0.0);
}

vec3 su_pelo(float tono) {
	float p = azar(tono, 7.0);
	return p < 0.35 ? pelo_1 : p < 0.62 ? pelo_2 : p < 0.86 ? pelo_3 : pelo_4;
}

vec3 su_tez(float tono) {
	float a = azar(tono, 8.0);
	return mix(tez_clara, tez_oscura, a * a);
}

vec3 su_tinte(float tono) {
	float k = azar(tono, 9.0) * 4.0;
	return k < 1.0 ? vec3(1.0) : k < 2.0 ? vec3(0.74, 0.80, 0.62) : k < 3.0 ? vec3(1.16, 0.84, 0.66) : vec3(0.72, 0.76, 0.92);
}

#define PREPARAR(clase, tono, reino) parte = floor(clase * 8.0 + 0.5); tela = su_tela(tono, reino); rasgo = su_rasgo(tono); pelo = su_pelo(tono); tez = su_tez(tono); tinte = su_tinte(tono); brillo = mix(0.82, 1.08, azar(tono, 11.0));

vec3 vestir(vec3 c, vec3 m, inout vec3 o, inout float cuanto, vec3 reino) {
	if (parte == CARA) {
		float barba = m.b * rasgo.x, bigote = m.r * rasgo.y;
		float mechon = max(m.g, max(barba, bigote));
		float hay = max(smoothstep(0.10, 0.34, m.g), smoothstep(0.08, 0.30, max(barba, bigote)));
		cuanto *= mix(1.0, 0.25, smoothstep(0.1, 0.5, max(m.b, m.r)) * (1.0 - hay));
		o.g = mix(o.g, 0.80, hay);
		return mix(c * tez, pelo * (0.35 + 1.25 * mechon), hay * 0.96);
	}
	if (parte >= PELO) { return pelo * (0.25 + 1.6 * c.g); }
	vec3 propio = c * mix(vec3(1.0), tez, m.g) * mix(vec3(1.0), tinte, m.b) * mix(1.0, brillo, o.b);
	return mix(propio, c * tela, m.r);
}
