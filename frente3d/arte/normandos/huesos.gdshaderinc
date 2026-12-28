// Lee el esqueleto de la tropa desde una textura. Cada fila es un cuadro de animación y cada hueso ocupa tres
// texeles (matriz 3x4). Lo comparten todo lo que se mueve y su mancha de contacto. 7k-moderno. GPL-3.0-or-later.
//
// INSTANCE_CUSTOM (lo arman Tropa.poner y Gestos.poner; Tropa.empacar):
//   x  la fila de la pose que manda, y sumado de a 16384, cuánto se adelantan la cabeza y los hombros al girar (1 a 127; 64 es nada; 0, sin giro)
//   y  una pose que se está yendo: su fila (en octavos) por 128, más cuánto queda de ella (0 a 127). Negativo: está arrancando a caminar, o es un cambio rápido
//   z  otra, si el cambio agarró a la persona en medio de otro cambio. Negativo: el primer pie en acomodarse es el izquierdo; con y también
//      negativo, el cambio rápido: los pies van con el cuerpo
//   w  la herida y la sacudida: personas.gdshaderinc
// Quieta en una sola pose, que es casi siempre, se lee una sola fila.
uniform sampler2D tex_huesos : filter_linear, repeat_disable;
uniform float reposo = -1.0;     // la fila de "reposo", que tienen las personas (arte/personas/movimientos.py): de cada hueso, dónde está su articulación y qué clase es

const float VUELTA = 16384.0;
const float TUERCE = 1.2;        // radianes que se adelanta la cabeza, como mucho: Gestos.TUERCE

// Si las filas no entran en una columna van en dos, una al lado de la otra (Tropa._en_columnas): la parte entera de lo que devuelve dice en cuál. La última
// fila de una textura es siempre de relleno, así que con una sola columna nunca da la segunda
vec3 en_columna(vec3 fila, float alto) {
	vec3 c = step(alto - 1.0, fila);
	return (fila - c * (alto - 1.0) + 0.5) / alto + c;
}
vec4 leer(float x, float fila) { return textureLod(tex_huesos, vec2(x + 0.5 * floor(fila), fract(fila)), 0.0); }

float fila_de(float x) { return mod(x, VUELTA); }
float peso_de(float q) { return mod(abs(q), 128.0) / 127.0; }
float fila_que_se_va(float q) { return floor(abs(q) / 128.0) / 8.0; }

// Cuánto queda de las poses que se van, según qué es: el cuerpo, 1; un arma o un escudo, 2; la capa y el pelo, 3, que llegan tarde y se pasan un poco; la
// pierna derecha, 4, y la izquierda, 5. Los pies se acomodan primero uno y después el otro; al arrancar, los dos enseguida, que el cuerpo ya se va; y en un golpe, con el cuerpo
float resto_de(float s, int clase, vec4 quien) {
	if (clase == 3) { return s + 4.5 * s * (1.0 - s) * (s - 0.5); }
	if (clase > 3) {
		if (quien.y < 0.0) { return quien.z < 0.0 ? s : smoothstep(0.45, 1.0, s); }
		return (quien.z < 0.0) == (clase == 5) ? smoothstep(0.42, 1.0, s) : smoothstep(0.0, 0.58, s);
	}
	return s;
}

// Suma una fila de la matriz de un hueso: la de la pose que manda y las de las que se están yendo, si queda algo. filas: a qué altura de la textura está cada una
void sumar(float x, vec3 filas, vec3 k, inout vec4 m) {
	m += leer(x, filas.x) * k.x;
	if (k.y > 0.0) {
		m += leer(x, filas.y) * k.y;
		if (k.z > 0.0) { m += leer(x, filas.z) * k.z; }
	}
}

// Dónde está en esa pose, visto de arriba, el punto p de un hueso
vec2 de_arriba(float x, float dx, float fila, vec4 p) {
	return vec2(dot(leer(x, fila), p), dot(leer(x + 2.0 * dx, fila), p));
}

// De un hueso, dónde está su articulación
vec4 punto_de(ivec2 aca) {
	return vec4(texelFetch(tex_huesos, aca, 0).a, texelFetch(tex_huesos, aca + ivec2(1, 0), 0).a, texelFetch(tex_huesos, aca + ivec2(2, 0), 0).a, 1.0);
}

// Dónde empieza la fila de "reposo"
ivec2 de_reposo() {
	ivec2 t = textureSize(tex_huesos, 0);
	int f = int(reposo + 0.5);
	return f < t.y - 1 ? ivec2(0, f) : ivec2(t.x / 2, f - t.y + 1);
}

// Cuánto agranda ese hueso en esa pose
float mide(float x, float dx, float fila) {
	return length(vec3(leer(x, fila).x, leer(x + dx, fila).x, leer(x + 2.0 * dx, fila).x));
}

// h = huesos del vértice, w = cuánto pesa cada uno. Corre en cada vértice de la tropa, así que lo que importa es cuántos números tiene a la mano a la vez, también
// por los que no están cambiando de pose: con dos matrices enteras a la vista, la placa atendía a dos tercios de los vértices y costaba 0,8 ms con 300 personas.
// Por eso va en dos vueltas y fila por fila: primero lo que necesita mirar las poses por separado, y después se suman; el giro y lo rígido, una sola vez, al final.
// Se mira con RADV_DEBUG=shaderstats
mat4 piel(vec4 h, vec4 w, vec4 quien) {
#ifdef PUDRE
	quien.yz = vec2(0.0);      // lo caído no cambia de pose, y ahí va otra cosa: arte/restos/pudrir.gdshaderinc
#endif
	vec2 t = 1.0 / vec2(textureSize(tex_huesos, 0));
	vec3 filas = en_columna(vec3(fila_de(quien.x), fila_que_se_va(quien.y), fila_que_se_va(quien.z)), float(textureSize(tex_huesos, 0).y));
	ivec2 clases = de_reposo();
	float queda = peso_de(quien.y) + peso_de(quien.z), giro = floor(quien.x / VUELTA), gira = 0.0, largo = 0.0, alza = 0.0;
	giro = giro > 0.5 ? (giro - 64.0) / 63.0 * TUERCE : 0.0;
	bool cambia = reposo >= 0.0 && (queda > 0.001 || giro != 0.0);
	if (cambia) {
		for (int i = 0; i < 4; i++) {
			if (w[i] <= 0.0) { continue; }
			ivec2 aca = clases + ivec2(int(h[i] + 0.5) * 3, 0);
			float dato = texelFetch(tex_huesos, aca, 0).r;
			int clase = int(dato + 0.01);
			gira += (dato - float(clase)) / 0.9 * giro * w[i];
			if (queda <= 0.001 || clase != 2 && clase < 4) { continue; }
			float x = (h[i] * 3.0 + 0.5) * t.x, g = resto_de(queda, clase, quien), de_c = quien.z == 0.0 ? 0.0 : resto_de(peso_de(quien.z) / queda, clase, quien);
			if (clase == 2) {                    // un arma va en un solo hueso
				largo = mide(x, t.x, filas.x) * (1.0 - g) + mide(x, t.x, filas.y) * g * (1.0 - de_c);
				if (de_c > 0.0) { largo += mide(x, t.x, filas.z) * g * de_c; }
			} else {                             // el pie que cambia de lugar se levanta, no se arrastra: tanto más cuanto más lejos va
				vec4 p = punto_de(aca);
				float cuanto = w[i] * (quien.y < 0.0 && quien.z < 0.0 ? 0.12 : 0.45), tope = w[i] * 0.06;
				vec2 va = de_arriba(x, t.x, filas.y, p);
				alza += min(distance(va, de_arriba(x, t.x, filas.x, p)) * cuanto, tope) * 4.0 * g * (1.0 - g);
				if (de_c > 0.0) { alza += min(distance(va, de_arriba(x, t.x, filas.z, p)) * cuanto, tope) * 4.0 * de_c * (1.0 - de_c) * g; }      // y lo que venía levantado no cae de golpe
			}
		}
	}
	vec4 a = vec4(0.0), b = vec4(0.0), c = vec4(0.0);
	for (int i = 0; i < 4; i++) {
		if (w[i] <= 0.0) { continue; }
		vec3 k = vec3(w[i], 0.0, 0.0);
		if (queda > 0.001) {
			int clase = reposo < 0.0 ? 1 : int(texelFetch(tex_huesos, clases + ivec2(int(h[i] + 0.5) * 3, 0), 0).r + 0.01);
			float g = resto_de(queda, clase, quien), de_c = quien.z == 0.0 ? 0.0 : resto_de(peso_de(quien.z) / queda, clase, quien);      // un cambio adentro del otro, los dos del mismo modo (Gestos lo mantiene hasta el final): así, cuando llega otro, nada pega un salto
			k = vec3(1.0 - g, g * (1.0 - de_c), g * de_c) * w[i];
		}
		float x = (h[i] * 3.0 + 0.5) * t.x;
		sumar(x, filas, k, a);
		sumar(x + t.x, filas, k, b);
		sumar(x + 2.0 * t.x, filas, k, c);
	}
	b.w += alza;
	if (largo > 0.3) {      // lo rígido gira alrededor del puño: mezclado como lo demás, un sable se achicaba a mitad de camino
		vec4 p = punto_de(clases + ivec2(int(h.x + 0.5) * 3, 0));
		vec3 medio = vec3(dot(a, p), dot(b, p), dot(c, p));
		vec3 e0 = normalize(vec3(a.x, b.x, c.x)), e1 = vec3(a.y, b.y, c.y);
		e1 = normalize(e1 - e0 * dot(e0, e1));
		vec3 e2 = cross(e0, e1) * largo;
		e0 *= largo; e1 *= largo;
		medio -= e0 * p.x + e1 * p.y + e2 * p.z;
		a = vec4(e0.x, e1.x, e2.x, medio.x);
		b = vec4(e0.y, e1.y, e2.y, medio.y);
		c = vec4(e0.z, e1.z, e2.z, medio.z);
	}
	if (gira != 0.0) {
		vec4 d = a;
		a = d * cos(gira) + c * sin(gira);
		c = c * cos(gira) - d * sin(gira);
	}
	return transpose(mat4(a, b, c, vec4(0.0, 0.0, 0.0, 1.0)));
}

// Un hueso entero, con todo: lo que se está yendo y el giro
mat4 hueso_mezclado(float columna, vec4 quien) {
	return piel(vec4(columna), vec4(1.0, 0.0, 0.0, 0.0), quien);
}
