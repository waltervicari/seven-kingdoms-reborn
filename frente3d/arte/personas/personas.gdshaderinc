// Lo común de las personas realistas (arte/personas): el esqueleto leído de una textura y lo que cambia de un individuo a otro según su "tono".
// La segunda UV trae la clase (por 8) y cuánto tapan a ese punto la ropa y el pelo. 7k-moderno. GPL-3.0-or-later.
#include "../normandos/huesos.gdshaderinc"

#ifndef FILTRO
#define FILTRO filter_linear_mipmap_anisotropic
#endif

// Cuántas personas hay en cada malla, y de cuál es el cuerpo. Las tres comparten triángulos: la cabeza de las otras dos va en CUSTOM2 y CUSTOM3 (cuánto se corre el punto y,
// en un número, su normal y su oclusión), y sus texturas, una debajo de la otra. Así las tres salen en la misma orden de dibujo
uniform int caras = 1;
uniform int cuerpo = 0;

const float OJO = 6.0;
const float DE_OTRO = 9.0;           // 9, 10 y 11: el pelo y los adornos de cada una

varying flat vec3 reino;
varying flat float parte;
varying flat float quien;            // el tono del individuo
varying float tapado;

// INSTANCE_CUSTOM.w lleva tres cosas (Tropa.poner), de 0 a 1: cuánta vida le falta, qué tan nueva es la última herida y cuánto lo sacude un golpe
float herida_de(float w) { return floor(fract(w) * 64.0) / 63.0; }
float fresca_de(float w) { return fract(fract(w) * 64.0) / 0.98; }
float sacude_de(float w) { return floor(w) / 63.0; }

float azar(float tono, float k) { return fract(fract(tono * (7.31 + k * 3.977) + k * 0.377) * (31.7 + k * 5.13)); }

// Cuál de las tres es: el joven y el adulto, el 38 % cada uno; el mayor, el 24. Al sumar uno al número de la unidad cambia casi un tercio, así que los que nacen seguidos no se
// repiten. La misma cuenta está en Tropa.cara_de
int cara_de(float tono) {
	float x = fract(tono * 7.0);
	return min(x < 0.38 ? 0 : x < 0.76 ? 1 : 2, caras - 1);
}

// Dónde está el punto en la cabeza que le toca: 0, en la del modelo; 1 y 2, en CUSTOM2 y CUSTOM3
int cual_otra(float tono) { return (cara_de(tono) - cuerpo + caras) % caras; }

vec3 otra_normal(float w) {
	vec2 e = vec2(mod(floor(w / 256.0), 256.0), floor(w / 65536.0)) / 255.0 * 2.0 - 1.0;
	vec3 n = vec3(e, 1.0 - abs(e.x) - abs(e.y));
	if (n.z < 0.0) { n.xy = (1.0 - abs(n.yx)) * vec2(n.x < 0.0 ? -1.0 : 1.0, n.y < 0.0 ? -1.0 : 1.0); }
	return normalize(n);
}

// Clases 1, 2 y 3: lo que lleva uno de cada tres (casi la mitad, un tercio y un cuarto): un gorro u otro, un remiendo acá o allá
bool sobra(float clase, float tono) {
	if (clase > 8.5) { return int(clase - DE_OTRO + 0.5) != cara_de(tono); }
	if (clase < 0.5 || clase > 3.5) { return false; }
	float a = azar(tono, 1.0);
	return clase != (a < 0.45 ? 1.0 : (a < 0.75 ? 2.0 : 3.0));
}

vec3 su_tela(float tono, vec3 color) {
	return mix(color, vec3(dot(color, vec3(0.2126, 0.7152, 0.0722)) * 1.2), azar(tono, 2.0) * 0.05) * mix(0.80, 1.06, azar(tono, 3.0));
}
