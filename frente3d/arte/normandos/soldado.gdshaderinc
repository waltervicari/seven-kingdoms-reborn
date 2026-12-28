// Material del soldado: lo comparten el modelo con esqueleto y la multitud con animación en textura.
// Un solo modelo y una sola textura dan soldados distintos: cada uno trae un "tono" de 0 a 1 y de ahí salen su
// yelmo, barba, piel, tela y golpes del escudo. La segunda UV dice de qué clase es cada pieza (malla.py).
// 7k-moderno. GPL-3.0-or-later.

// de lejos no hace falta el filtro caro (soldado_tropa_lejos.gdshader)
#ifndef FILTRO
#define FILTRO filter_linear_mipmap_anisotropic
#endif
uniform sampler2D tex_color : source_color, FILTRO, repeat_disable;
uniform sampler2D tex_normal : hint_normal, FILTRO, repeat_disable;
uniform sampler2D tex_orm : hint_default_white, FILTRO, repeat_disable;
// En general: R = color del reino, G = cota de malla, B = lana y lino, que cambian de tinte.
// En la cara: R = bigote, G = cota, B = barba. En el escudo: R = reino, G y B = altura de la pintura saltada.
uniform sampler2D tex_mascara : hint_default_black, filter_linear_mipmap, repeat_disable;
uniform float relieve : hint_range(0.0, 2.0) = 1.0;

const float NASAL = 4.0;
const float ESCUDO = 5.0;
const float CARA = 6.0;

varying flat float parte;
varying flat vec3 tela;          // color del reino como le quedó a su túnica
varying flat vec3 pelo;
varying flat vec4 rasgo;         // barba, bigote, corte del escudo, mezcla de los dos dibujos de golpes
varying flat vec3 piel_;
varying flat vec3 lana;
varying flat vec2 metal_;        // claridad de la cota y del acero

float azar(float tono, float k) { return fract(fract(tono * (7.31 + k * 3.977) + k * 0.377) * (31.7 + k * 5.13)); }

// Los tres yelmos están en el modelo; acá se elige uno y los otros se encogen a nada.
bool sobra(float clase, float tono) {
	if (clase < 0.5 || clase > 4.5) { return false; }
	float a = azar(tono, 1.0);
	float yelmo = a < 0.45 ? 1.0 : (a < 0.75 ? 2.0 : 3.0);
	return clase == NASAL ? yelmo == 3.0 : clase != yelmo;
}

vec3 su_tela(float tono, vec3 reino) {
	float luz = dot(reino, vec3(0.2126, 0.7152, 0.0722));
	return mix(reino, vec3(luz * 1.2), azar(tono, 2.0) * 0.20) * mix(0.74, 1.14, azar(tono, 3.0));
}

vec4 su_rasgo(float tono) {
	float a = azar(tono, 4.0);       // barba entera, bigote solo, afeitado o barba corta
	return vec4(a < 0.34 ? 1.0 : (a < 0.68 ? 0.0 : 0.45), a < 0.52 ? 1.0 : (a < 0.68 ? 0.0 : 0.55),
			mix(0.42, 0.80, azar(tono, 5.0)), floor(azar(tono, 6.0) * 3.0) * 0.5);
}

vec3 su_pelo(float tono) {
	float p = azar(tono, 7.0);
	return p < 0.28 ? vec3(0.055, 0.024, 0.010) : p < 0.50 ? vec3(0.180, 0.085, 0.030) : p < 0.68 ? vec3(0.190, 0.048, 0.014)
			: p < 0.86 ? vec3(0.330, 0.200, 0.080) : vec3(0.200, 0.190, 0.175);
}

vec3 su_piel(float tono) {
	float a = azar(tono, 8.0);
	return mix(vec3(1.10, 1.02, 0.98), vec3(0.62, 0.52, 0.44), a * a);
}

vec3 su_lana(float tono) {
	float k = azar(tono, 9.0) * 4.0;
	return k < 1.0 ? vec3(1.0) : k < 2.0 ? vec3(0.62, 0.80, 0.58) : k < 3.0 ? vec3(1.30, 0.78, 0.55) : vec3(0.66, 0.76, 1.06);
}

vec2 su_metal(float tono) { return vec2(mix(0.66, 1.10, azar(tono, 10.0)), mix(0.82, 1.08, azar(tono, 11.0))); }

// Va en vertex(): deja listo todo lo que no cambia dentro de un soldado (Godot no deja asignar varyings en una función).
#define PREPARAR(clase, tono, reino) parte = floor(clase * 8.0 + 0.5); tela = su_tela(tono, reino); rasgo = su_rasgo(tono); pelo = su_pelo(tono); piel_ = su_piel(tono); lana = su_lana(tono); metal_ = su_metal(tono);

// Color final. m = máscara, o = oclusión, rugosidad y metal (se corrige), cuanto = fuerza del relieve (se corrige).
vec3 vestir(vec3 c, vec3 m, inout vec3 o, inout float cuanto, vec3 reino) {
	if (parte == CARA) {
		float barba = m.b * rasgo.x, bigote = m.r * rasgo.y;
		float hay = smoothstep(0.08, 0.30, max(barba, bigote));
		float mechon = max(m.b, m.r);
		c = mix(c * mix(piel_, vec3(metal_.x), m.g), pelo * (0.35 + 1.25 * mechon), hay * 0.94);
		cuanto *= mix(1.0, 0.25, smoothstep(0.1, 0.5, mechon) * (1.0 - hay));     // al afeitado no le quedan mechones en relieve
		o.g = mix(o.g, 0.85, hay);
		return c;
	}
	if (parte == ESCUDO) {
		float dibujo = (1.0 - m.r) * (1.0 - o.b);
		// sobre un reino claro (amarillo, naranja, gris) el león crema no se vería: va oscuro
		float claro = smoothstep(0.24, 0.31, dot(reino, vec3(0.2126, 0.7152, 0.0722)));
		vec3 pintado = mix(c * mix(vec3(1.0), vec3(0.050, 0.022, 0.018), dibujo * claro), c * reino * mix(0.86, 1.10, metal_.y), m.r);
		float falta = smoothstep(rasgo.z - 0.03, rasgo.z + 0.05, mix(m.g, m.b, rasgo.w));
		o.g = mix(o.g, 0.88, falta);
		return mix(pintado, vec3(0.215, 0.098, 0.036) * (0.35 + 0.95 * c.r), falta * 0.92);
	}
	vec3 propio = c * mix(vec3(1.0), lana, m.b) * mix(1.0, metal_.x, m.g) * mix(1.0, metal_.y, o.b * (1.0 - m.g));
	return mix(propio, c * tela, m.r);
}
