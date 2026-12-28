// Mueve entera cada pieza de un edificio: la obra, el daño, el desarme y el derrumbe. Lo incluye el sombreador del edificio y
// llama a piezas_mover() en vertex(). Los números los pone arte/armado/ y las perillas, guiones/piezas3d.gd.
// Cada vértice trae en CUSTOM0 su fila en la tabla (x; con 0,25 de más, es la oscuridad de adentro; -1, se cortó y va en la malla «partidas») y su cuerpo
// en el derrumbe (y; -1, ninguno).
//
// Una pieza no depende sólo del avance: si dependiera, al frenarse la obra quedaría en el aire lo que estaba llegando. pz_h0 a pz_h3 son
// la historia del avance, en nudos: por dónde iba, y hace cuánto. Entre dos nudos fue derecho. Un nudo no se corre nunca, así que el momento en que
// le tocó a una pieza tampoco, y termina de asentarse aunque el avance ya no se mueva.
// Al empezar a caer o a desarmarse la historia sigue envejeciendo, y lo que pasa después se suma encima: lo que estaba en el aire termina su
// camino, el andamio que se estaba yendo se sigue yendo, y ningún cuadro da un salto.
// GPL-3.0-or-later. Parte de 7k-moderno.

#include "mundo.gdshaderinc"

uniform sampler2D pz_tabla : filter_nearest, repeat_disable;      // una columna por pieza, 10 renglones (arte/armado/piezas.py, tabla())
uniform usampler2D pz_derrumbe : filter_nearest, repeat_disable;  // de cada cuerpo, los cuadros que hacen falta: arte/armado/derrumbe.py, textura()
uniform int pz_variantes = 1;
uniform float pz_cps = 24.0;
uniform bool pz_esperan = false;                                  // hay piezas a la vista antes de que les toque: en su pila, o en el piso
uniform vec2 pz_eje = vec2(0.0);                                  // dónde está parada la grúa
uniform bool pz_en_terreno = false;                               // que los escombros sigan el relieve fuera de la huella

instance uniform vec4 pz_ahora = vec4(0.0, 0.0, 1.0, 0.0);        // qué pasa (PZ_*), segundos desde que empezó a caer o a desarmarse, vida, variante
instance uniform ivec4 pz_h0 = ivec4(0);                          // el avance (o la vida), de ahora para atrás: ver pz_nudo()
instance uniform ivec4 pz_h1 = ivec4(0);
instance uniform ivec4 pz_h2 = ivec4(0);
instance uniform ivec4 pz_h3 = ivec4(0);
instance uniform vec4 pz_mas = vec4(0.0);                         // avance al empezar a desarmarse, cuánto lleva hundiéndose, avance al empezar a caer, y el temblor (derrumbe) o segundos por cada entero de avance (desarme)
instance uniform vec4 pz_era = vec4(0.0, 0.0, 1.0, 1.0);          // el reloj, qué pasaba antes de empezar a caer (PZ_*), lo mínimo y lo máximo de la historia

instance uniform vec2 pz_huella = vec2(3.0);                      // en casilleros, de su lado: ahí el suelo es llano
instance uniform int pz_malla = 0;                                // cuál es: PZ_EDIFICIO, PZ_ADENTRO (los lados escondidos) o PZ_UTILERIA

const int PZ_EDIFICIO = 0;
const int PZ_ADENTRO = 1;
const int PZ_UTILERIA = 2;

const int PZ_OBRA = 1;
const int PZ_DANO = 2;
const int PZ_DERRUMBE = 3;
const int PZ_DESARME = 4;
const int PZ_NUDOS = 16;
const float PZ_NUNCA = 99.0;
const float PZ_G = 3.9;
const int PZ_IZA = 6;                                             // las que no crecen al llegar: de acá en más. Ver pz_viene()
const int PZ_TRAE = 7;
const int PZ_ALZA = 8;
const float PZ_VUELVE = 2.6;                                      // segundos después de caerse, porque atacaron la obra, en que hay otra en su pila
const float PZ_YACE = 0.4;                                        // segundos que queda en el piso una teja que se cayó por el daño
const float PZ_FORRO = 0.15;                                      // el forro de un techo se pone después de todo el techo, y se va con sus tablas: tanto avance antes

vec3 pz_rotar(vec4 q, vec3 v) { return v + 2.0 * cross(q.xyz, cross(q.xyz, v) + q.w * v); }

vec4 pz_giro(vec3 g) {                                            // vector de giro (eje por ángulo) a cuaternión
	float a = length(g);
	return a < 1e-5 ? vec4(0.0, 0.0, 0.0, 1.0) : vec4(g / a * sin(a * 0.5), cos(a * 0.5));
}

// Cuánto se bajó el poste de la grúa, de 0 a 1, t segundos después de terminar su trabajo: por tramos, y el último cuando el brazo ya está en el
// suelo. La misma cuenta que _tramos(), en piezas3d.gd
float pz_tramos(float t) { return (smoothstep(0.6, 1.0, t) + smoothstep(1.2, 1.6, t) + smoothstep(2.4, 2.8, t)) / 3.0; }

vec4 pz_por(vec4 a, vec4 b) { return vec4(a.w * b.xyz + b.w * a.xyz + cross(a.xyz, b.xyz), a.w * b.w - dot(a.xyz, b.xyz)); }

// Por dónde iba y hace cuántos segundos: 19 bits para el valor y 12 para el tiempo, en milésimas. Los empaqueta _subir(), en piezas3d.gd
vec2 pz_nudo(int i) {
	ivec4 q = i < 4 ? pz_h0 : i < 8 ? pz_h1 : i < 12 ? pz_h2 : pz_h3;
	int k = i & 3;
	int n = k == 0 ? q.x : k == 1 ? q.y : k == 2 ? q.z : q.w;      // q[k] deja a Godot sin poder ajustar el sombreador, y avisa
	return vec2(float(n >> 12) / 524287.0, float(n & 4095) * 0.001);
}

// Hace cuántos segundos pasó por ese valor, y hace cuántos la vez anterior. PZ_NUNCA: hace mucho.
vec2 pz_hace(float x) {
	vec2 r = vec2(PZ_NUNCA);
	if (x <= pz_era.z || x > pz_era.w) {                          // casi todas: ni pasó por ahí
		return r;
	}
	vec2 a = pz_nudo(0);
	bool pasado = a.x >= x;
	for (int i = 1; i < PZ_NUDOS; i++) {
		vec2 b = pz_nudo(i);
		if ((b.x >= x) != pasado) {
			float t = mix(a.y, b.y, (a.x - x) / (a.x - b.x));
			if (r.x < 98.0) {
				r.y = t;
				break;
			}
			r.x = t;
			pasado = !pasado;
		}
		a = b;
	}
	return r;
}

// Hace cuánto le tocó irse al desarmarlo: de lo último que se puso a lo primero, a paso parejo. Negativo, todavía no.
float pz_desarme(float turno) { return pz_ahora.y - (pz_mas.x - turno) * pz_mas.w; }

// Desde qué avance está a la vista, en su pila, antes de que le toque
float pz_espera(int k) { return texelFetch(pz_tabla, ivec2(k, 8), 0).x; }

// Lleva el vértice de una pieza a donde está. Se puede llamar dos veces: lo que cae mientras termina de llegar hace las dos cosas.
void pz_llevar(inout vec3 v, inout vec3 n, inout vec3 tg, vec3 centro, vec3 corre, vec4 q, float tam) {
	v = pz_rotar(q, (v - centro) * tam) + centro + corre;
	n = pz_rotar(q, n);
	tg = pz_rotar(q, tg);
}

// Cómo llega: x = cuánto le falta del corrimiento, y = cuánto del giro, z = tamaño
vec3 pz_llegar(int modo, float p, float azar) {
	float s = smoothstep(0.0, 0.28, p);
	float e;
	if (modo == 0) {                                              // cae con su peso, pega y se acomoda
		e = min(p / 0.60, 1.0);
		float q = clamp((p - 0.60) / 0.40, 0.0, 1.0);
		return vec3(1.0 - e * e + 0.07 * sin(q * PI) * (1.0 - q), (1.0 - smoothstep(0.0, 1.0, e)) + 0.10 * sin(q * 9.0) * (1.0 - q) * (1.0 - q), s);
	} else if (modo == 1) {                                       // se para, y dos golpes la clavan
		e = smoothstep(0.0, 0.70, p);
		float g = 0.22 * step(p, 0.80) + 0.10 * step(0.80, p) * step(p, 0.92);
		g = mix(g, 0.0, smoothstep(0.92, 0.95, p));
		return vec3(mix(1.0, g, smoothstep(0.0, 0.55, p)), 1.0 - e + 0.05 * sin(clamp((p - 0.70) / 0.30, 0.0, 1.0) * TAU) * (1.0 - p), s);
	} else if (modo == 2) {                                       // se arrima y golpea contra su lugar
		e = min(p / 0.66, 1.0);
		float q = clamp((p - 0.66) / 0.34, 0.0, 1.0);
		float k = 1.0 - e * e + 0.09 * sin(q * PI) * (1.0 - q);
		return vec3(k, k, s);
	} else if (modo == 3) {                                       // se desliza sobre el faldón
		e = 1.0 - pow(1.0 - min(p / 0.85, 1.0), 2.6);
		return vec3(1.0 - e, 1.0 - e, s);
	} else if (modo == 4) {                                       // colgado: baja y se hamaca
		e = 1.0 - pow(1.0 - min(p / 0.55, 1.0), 3.0);
		return vec3(1.0 - e, cos(p * 13.0) * exp(-p * 4.2) * (1.0 - p), s);
	}
	e = 1.0 - pow(1.0 - p, 3.0);                                  // brota
	return vec3(0.0, 0.0, e);
}

// Dónde está el gancho, con p de 0 a 1: levanta la carga, gira y la baja. La misma cuenta que _por_la_grua(), en piezas3d.gd: el brazo va con ella
vec3 pz_por_la_grua(vec3 de, vec3 hasta, float viaje, float p) {
	float va = smoothstep(0.36, 0.80, p);
	vec2 a = de.xz - pz_eje;
	vec2 b = hasta.xz - pz_eje;
	float ang = atan(a.y, a.x);
	float gira = atan(b.y, b.x) - ang;
	ang += (gira - TAU * round(gira / TAU)) * va;
	return vec3(pz_eje.x + cos(ang) * mix(length(a), length(b), va), mix(mix(de.y, viaje, sin(smoothstep(0.05, 0.42, p) * PI * 0.5)), hasta.y, smoothstep(0.78, 0.94, p)),
			pz_eje.y + sin(ang) * mix(length(a), length(b), va));
}

// Dónde está la que empezó a llegar hace t segundos: de dónde viene, cómo viene girada y de qué manera llega, en la tabla. de_obra: lo mueve el avance, y no
// la vida. Las que vienen enteras no crecen: están ahí desde que las dejaron, o aparecen atrás de algo y en el piso
void pz_viene(int k, float t, vec4 a, bool de_obra, float azar, inout vec3 v, out vec3 corre, out vec4 q, out float tam) {
	vec4 b = texelFetch(pz_tabla, ivec2(k, 1), 0);
	vec4 c = texelFetch(pz_tabla, ivec2(k, 2), 0);
	int modo = int(c.w + 0.5);
	float p = clamp(t / b.w, 0.0, 1.0);
	if (modo < PZ_IZA) {
		vec3 r = pz_llegar(modo, p, azar);
		corre = b.xyz * r.x;
		q = pz_giro(c.xyz * r.y);
		tam = r.z;
		return;
	}
	vec4 e = pz_esperan ? texelFetch(pz_tabla, ivec2(k, 8), 0) : vec4(9.0);
	if (modo == PZ_IZA) {
		if (de_obra) {                                            // si la obra va más rápido que la grúa, se apura con ella
			p = max(p, clamp((pz_nudo(0).x - a.w) / e.y, 0.0, 1.0));
		}
		vec3 de = a.xyz + b.xyz;
		vec3 g = pz_por_la_grua(de, a.xyz, e.z, p);
		corre = g - a.xyz;
		// lo largo estaba acostado: se para al mismo paso que sube el gancho, y el otro extremo casi no se levanta del piso
		float parada = smoothstep(0.05, 0.42, p);
		vec2 r = normalize(g.xz - pz_eje);
		float hamaca = 0.055 * sin((p - 0.36) * 24.0) * smoothstep(0.36, 0.48, p) * (1.0 - smoothstep(0.76, 0.94, p));
		q = pz_por(pz_giro(vec3(r.x, 0.0, r.y) * hamaca), pz_giro(c.xyz * (1.0 - parada)));
	} else if (modo == PZ_TRAE) {                                 // sube por atrás, pasa por arriba y se apoya
		float baja = clamp((p - 0.80) / 0.17, 0.0, 1.0);
		corre = vec3(b.x, 0.0, b.z) * (1.0 - smoothstep(0.34, 0.80, p));
		corre.y = mix(b.y, 0.07, smoothstep(0.0, 0.52, p)) * (1.0 - baja * baja);
		q = pz_giro(c.xyz * (1.0 - smoothstep(0.30, 0.94, p)));
	} else if (modo == PZ_ALZA) {                                 // la paran sobre su pie, y se acomoda
		float s = smoothstep(0.08, 0.76, p);
		float w = clamp((p - 0.76) / 0.24, 0.0, 1.0);
		corre = b.xyz * (1.0 - s);
		q = pz_giro(c.xyz * (1.0 - s * s * (1.6 - 0.6 * s) - 0.035 * sin(w * PI) * (1.0 - w)));
	} else {                                                      // una tela que se suelta
		v.y = mix(a.y, v.y, max(1.0 - pow(1.0 - p, 2.2), 0.02));
		corre = vec3(0.0);
		q = vec4(0.0, 0.0, 0.0, 1.0);
	}
	tam = e.x < a.w ? 1.0 : smoothstep(0.0, 0.07, p);
}

// Cae sola desde donde está, hace t segundos, y queda tirada en el piso: lo que no pasó por la simulación. Cómo queda lo calcula
// arte/armado/piezas.py, caida(): acostada sobre su cara más grande. Devuelve alrededor de qué gira.
vec3 pz_caer(int k, float t, out vec3 corre, out vec4 q) {
	vec4 c = texelFetch(pz_tabla, ivec2(k, 4), 0);                // corrimiento final, segundos hasta el piso
	vec4 g = texelFetch(pz_tabla, ivec2(k, 5), 0);                // giro final, cuánto espera
	vec4 o = texelFetch(pz_tabla, ivec2(k, 6), 0);                // alrededor de qué gira, con cuánto impulso sale
	float p = clamp(t / c.w, 0.0, 1.0);
	float r = clamp((t - c.w) / 0.28, 0.0, 1.0);
	float bote = sin(r * PI) * (1.0 - r);
	if (o.w < 0.0) {                                              // se vuelca sobre su pie: despacio al principio
		float a = pow(p, 2.6);
		corre = vec3(c.x * p, c.y * p * p, c.z * p);
		q = pz_giro(g.xyz * (a - 0.06 * bote));
	} else {
		float patina = 0.86 * p + 0.14 * (1.0 - exp(-max(t - c.w, 0.0) * 7.0));
		corre = vec3(c.x * patina, c.y * p * p + o.w * c.w * p * (1.0 - p) + 0.035 * bote, c.z * patina);
		q = pz_giro(g.xyz * p);
	}
	return o.xyz;
}

// Se lo traga la tierra, h de 0 a 1: primero un borde y después el otro. Si bajara parejo, la cara de arriba de lo que quedó acostado desaparecería
// toda en un cuadro. medio: en el piso; grueso: lo que mide acostado
void pz_hundir(inout vec3 v, vec3 medio, float grueso, float azar, float h) {
	float lado = azar * 39.0;
	float x = dot(v.xz - medio.xz, vec2(cos(lado), sin(lado)));
	v.y -= h * h * (grueso + 0.03) + 0.05 * h * (1.0 + x / (abs(x) + 0.08));
}

// Lo que se suelta por el daño, al desarmar o al sacar el andamio: cae, queda un momento en el piso y se hunde. Nunca se achica en el aire. "aca": cae
// al pie de donde estaba y cruzado de cualquier manera; si no, sale para afuera del edificio, y muchas juntas harían una corona. Lleva el vértice y
// devuelve cuánto se corrió. Lo repite _suelta(), en piezas3d.gd, para lo que va agarrado.
float pz_soltar(inout vec3 v, inout vec3 n, inout vec3 tg, int k, float t, bool aca, float azar, float yace, float hunde, out float tam) {
	vec3 corre;
	vec4 q;
	vec3 o = pz_caer(k, t, corre, q);
	float seg = texelFetch(pz_tabla, ivec2(k, 4), 0).w;
	if (aca) {
		corre.xz *= mix(-0.45, 0.85, fract(azar * 17.0));          // algunas, para adentro: llenan el medio
		// torcida w al llegar; y mientras cae ya va derecho para ese lado: un poste no barre el aire como una aguja de reloj
		float sale = texelFetch(pz_tabla, ivec2(k, 6), 0).w;
		float w = (fract(azar * 41.0) - 0.5) * (sale < -1.5 ? 0.0 : sale < 0.0 ? 5.6 : 2.8) * 0.5;      // -2: justo para donde dijo arte/armado/
		float falta = w * (1.0 - clamp(t / seg, 0.0, 1.0));
		q = pz_por(pz_por(vec4(0.0, sin(w), 0.0, cos(w)), q), vec4(0.0, -sin(falta), 0.0, cos(falta)));
	}
	pz_llevar(v, n, tg, o, corre, q, 1.0);
	float h = clamp((t - seg - yace) / hunde, 0.0, 1.0);
	if (h > 0.0) {
		pz_hundir(v, o + corre, texelFetch(pz_tabla, ivec2(k, 7), 0).w, azar, h);
	}
	tam = 1.0 - step(1.0, h);
	return length(corre);
}

// Cuánto queda en el piso cada cosa que se saca, y cuánto tarda en hundirse: cada una lo suyo, para que no se vayan todas juntas
vec2 pz_queda(float azar) { return vec2(0.25 + 1.0 * fract(azar * 29.0), 0.45 + 0.35 * fract(azar * 13.0)); }

const int PZ_ANCHO = 1024;                                        // puntos por renglón: ANCHO, en derrumbe.py
uvec4 pz_dato(int i) { return texelFetch(pz_derrumbe, ivec2(i & (PZ_ANCHO - 1), i / PZ_ANCHO), 0); }

// Una clave: dónde estaba el cuerpo en un cuadro. El giro, sus tres números más chicos en 10 bits y cuál falta; el corrimiento, en 11, 11 y 10
void pz_clave(int i, float paso, out vec3 corre, out vec4 q) {
	uvec4 d = pz_dato(i);
	uint g = d.x | d.y << 16u;
	uint c = d.z | d.w << 16u;
	corre = (vec3(float(c & 2047u), float(c >> 11u & 2047u), float(c >> 22u)) - vec3(1024.0, 1024.0, 512.0)) * vec3(1.0, 1.0, 2.0) * paso;
	vec3 t = (vec3(float(g & 1023u), float(g >> 10u & 1023u), float(g >> 20u & 1023u)) - 512.0) * (0.70710678 / 511.0);
	float w = sqrt(max(1.0 - dot(t, t), 0.0));
	uint cual = g >> 30u;
	q = cual == 0u ? vec4(w, t) : cual == 1u ? vec4(t.x, w, t.yz) : cual == 2u ? vec4(t.xy, w, t.z) : vec4(t, w);
}

// Los n bits de abajo
uint pz_bits(int n) { return n >= 32 ? 4294967295u : n <= 0 ? 0u : (1u << uint(n)) - 1u; }

// Dónde está un cuerpo del derrumbe. Entre dos claves va derecho; antes de la primera está en su lugar, y después de la última, quieto. Qué cuadros tienen
// clave lo dice un bit por cuadro, del 1 al 96: contando los de antes sale cuál es, sin buscarla.
void pz_cuerpo(int cuerpo, float t, out vec3 centro, out vec3 corre, out vec4 q) {
	int variante = int(pz_ahora.w + 0.5);
	int suyo = cuerpo * (1 + 3 * pz_variantes);
	centro = vec3(pz_dato(suyo).xyz) / 4096.0 - 8.0;
	corre = vec3(0.0);
	q = vec4(0.0, 0.0, 0.0, 1.0);
	suyo += 1 + 3 * variante;
	uvec4 a = pz_dato(suyo);
	uvec4 b = pz_dato(suyo + 1);
	uvec3 hay = uvec3(a.x | a.y << 16u, a.z | a.w << 16u, b.x | b.y << 16u);
	uint donde = b.z | b.w << 16u;                                // en 20 bits, la primera; en 12, hasta dónde llega este cuerpo
	int primera = int(donde & 1048575u);
	float paso = float(donde >> 20u) / (512.0 * 1023.0);
	float f = clamp(t * pz_cps, 0.0, 96.0);
	int n = int(f);
	uvec3 pasados = hay & uvec3(pz_bits(n), pz_bits(n - 32), pz_bits(n - 64));
	uvec3 siguen = hay & ~pasados;
	int van = int(bitCount(pasados.x)) + int(bitCount(pasados.y)) + int(bitCount(pasados.z));
	if (van > 0) {
		pz_clave(primera + van - 1, paso, corre, q);
	}
	if ((siguen.x | siguen.y | siguen.z) != 0u) {
		int de = pasados.z != 0u ? 65 + int(findMSB(pasados.z)) : pasados.y != 0u ? 33 + int(findMSB(pasados.y)) : pasados.x != 0u ? 1 + int(findMSB(pasados.x)) : 0;
		int hasta = siguen.x != 0u ? 1 + int(findLSB(siguen.x)) : siguen.y != 0u ? 33 + int(findLSB(siguen.y)) : 65 + int(findLSB(siguen.z));
		vec3 corre2;
		vec4 q2;
		pz_clave(primera + van, paso, corre2, q2);
		float e = (f - float(de)) / float(hasta - de);
		corre = mix(corre, corre2, e);
		q = normalize(mix(q, dot(q, q2) < 0.0 ? -q2 : q2, e));
	}
	if (pz_mas.z < 1.0) {                                         // si lo que lo sostenía todavía no estaba construido, sigue hasta el piso
		vec3 s = vec3(pz_dato(suyo + 2).xyz) / 8192.0;
		if (pz_mas.z < s.x) {
			corre.y -= s.y * smoothstep(s.z - 0.45, s.z + 0.05, t);
		}
	}
}

// Afuera de la huella el suelo puede subir o bajar; y al final la tierra se lo traga: primero lo chico y lo de los bordes, y cada uno a su paso
float pz_piso(vec3 lugar, float paso, mat4 modelo) {
	float y = 0.0;
	if (pz_en_terreno) {
		vec2 sale = abs(lugar.xz) - pz_huella * 0.5;
		float lejos = smoothstep(-0.15, 0.25, max(sale.x, sale.y));
		vec3 w = (modelo * vec4(lugar.x, 0.0, lugar.z, 1.0)).xyz;
		y = lejos * (textureLod(mapa_alturas, uv_mundo(adentro(w.xz)), 0.0).x - w.y);
	}
	float h = max(pz_mas.y - fract(paso * 0.61803), 0.0);
	return y - (0.06 * h + 0.16 * h * h) * (0.6 + max(lugar.y, 0.0));
}

// Un trapo del edificio que se cae flamea; su pivote es de donde cuelga
vec3 pz_trapo(int k, float cuelga, float azar, float cuanto) {
	vec3 fuera = texelFetch(pz_tabla, ivec2(k, 7), 0).xyz;
	float w = max(cuelga, 0.0);
	return fuera * (sin(w * 17.0 - pz_era.x * 11.0 + azar * 9.0) * w * 0.22 * cuanto);
}

// Lo que no tiene al lado, por encima, la hilada que le va a hacer sombra: se le ven los lados de adentro
float pz_descubierta(float hasta, float turno) { return 1.0 - smoothstep(0.02, 0.22, hasta - turno); }

// suelta: cuánto se apartó de su lugar. Ahí pierde la sombra de sus vecinas y junta polvo
void piezas_mover(inout vec3 v, inout vec3 n, inout vec3 tg, vec2 quien, mat4 modelo, out float suelta) {
	suelta = 0.0;
	int que = int(pz_ahora.x + 0.5);
	if (que == 0) {
		return;
	}
	if (quien.x < -0.5) {                                         // un piso entero: mientras algo se mueve van sus tablones, que son otra malla
		v = vec3(0.0);
		return;
	}
	int k = int(quien.x + 0.5);
	int cuerpo = int(floor(quien.y + 0.5));
	vec3 centro, corre;
	vec4 q;
	float tam = 1.0;
	bool utileria = pz_malla == PZ_UTILERIA;
	if (que == PZ_DERRUMBE && pz_era.y < 0.5 && cuerpo >= 0 && !utileria && pz_mas.w <= 0.0 && fract(quien.x) < 0.1
			&& abs(texelFetch(pz_tabla, ivec2(k, 3), 0).z - 4.0) > 0.5) {
		pz_cuerpo(cuerpo, pz_ahora.y, centro, corre, q);          // un edificio entero que se cae: alcanza con el camino de su cuerpo
		corre.y += pz_piso(centro + corre, float(cuerpo), modelo);
		suelta = clamp(length(corre) * 5.0, 0.0, 1.0);
		if (pz_malla == PZ_ADENTRO && suelta < 0.02) {
			v = centro;
			return;
		}
		pz_llevar(v, n, tg, centro, corre, q, 1.0);
		return;
	}
	vec4 a = texelFetch(pz_tabla, ivec2(k, 0), 0);                // pivote, turno
	float ahora = pz_nudo(0).x;
	float resta = pz_mas.x - pz_ahora.y / max(pz_mas.w, 1e-3);    // al desarmar, por dónde va
	// casi todos los vértices terminan acá: lo que ya está en su lugar, lo que todavía no llegó, y los lados de adentro que no se ven
	bool pronto = !utileria && que == PZ_OBRA;
	if (pronto && a.w > pz_era.w && (!pz_esperan || pz_espera(k) > pz_era.w) || pz_malla == PZ_ADENTRO && que == PZ_OBRA && a.w + 0.22 <= pz_era.z) {
		v = a.xyz;
		return;
	}
	if (pronto && a.w <= pz_era.z) {
		suelta = pz_descubierta(ahora, a.w) * (1.0 - smoothstep(0.90, 1.0, ahora));
		if (pz_malla == PZ_ADENTRO && suelta < 0.02) {
			v = a.xyz;
		}
		return;
	}
	vec4 d = texelFetch(pz_tabla, ivec2(k, 3), 0);                // con cuánta vida se cae (utilería: -1, material; 5, poste), cuándo se retira, material, azar
	int mat = int(d.z + 0.5);
	int antes = que >= PZ_DERRUMBE ? int(pz_era.y + 0.5) : que;   // qué le pasaba cuando se empezó a caer
	bool cayo = false;                                            // ya se había soltado: no va con las demás
	bool cae_ahora = que == PZ_DERRUMBE && cuerpo < 0;
	float cae_hace = max(pz_ahora.y - texelFetch(pz_tabla, ivec2(k, 5), 0).w, 0.0);
	centro = a.xyz;

	if (utileria && mat == 4) {                                   // la tela de una bandera: flamea hasta que cae
		float ondea = 1.0 - (cae_ahora ? smoothstep(0.55, 1.0, cae_hace / texelFetch(pz_tabla, ivec2(k, 4), 0).w) : smoothstep(0.0, 0.4, pz_mas.y));
		vec3 fuera = texelFetch(pz_tabla, ivec2(k, 7), 0).xyz;
		float w = length(v.xz - a.xz);
		v += (fuera * sin(w * 19.0 - pz_era.x * 7.0 + d.w * 9.0) * w * 0.13 + vec3(0.0, -0.10 * w + 0.05 * w * sin(pz_era.x * 3.1 + d.w * 5.0), 0.0)) * ondea;
	}

	// ---------- primero, lo que hace la obra o el daño. Cuando ya se cae o se desarma, lo que quedó a medias
	bool poste = utileria && d.x > 4.5 && d.x < 5.5;
	if (antes == PZ_OBRA) {
		vec2 hace = pz_hace(a.w);
		vec2 sale = utileria ? pz_hace(d.y) : vec2(PZ_NUNCA);
		vec2 queda = pz_queda(d.w);
		if (poste && ahora >= d.y) {                              // al terminar se baja por tramos: volcado, atravesaría el edificio nuevo
			tam = 1.0 - pz_tramos(sale.x);
			v.y *= tam;
			cayo = true;
		} else if (utileria && ahora >= d.y) {                    // el andamio se retira
			pz_soltar(v, n, tg, k, sale.x, true, d.w, d.x < -0.5 ? 0.05 : queda.x, queda.y, tam);
			cayo = true;
		} else if (ahora >= a.w) {
			float t = min(hace.x, sale.x);                        // sale: atacaron la obra, y lo que ya se había ido vuelve
			if (t < 98.0) {
				pz_viene(k, t, a, true, d.w, v, corre, q, tam);
				suelta = clamp(length(corre) * 9.0, 0.0, 1.0);
				pz_llevar(v, n, tg, centro, corre, q, tam);
			}
		} else if (pz_esperan && !utileria && hace.x > PZ_VUELVE && (pz_espera(k) <= ahora || pz_hace(pz_espera(k)).x < 98.0)) {      // espera donde la dejaron
			pz_viene(k, 0.0, a, false, d.w, v, corre, q, tam);
			bool se_va = pz_espera(k) > ahora;                    // atacaron tanto la obra que ya no tendría que estar
			float hay = min(pz_hace(pz_espera(k)).x, hace.x > 98.0 ? PZ_NUNCA : hace.x - PZ_VUELVE);
			float h = se_va ? clamp(hay / 1.4, 0.0, 1.0) : 0.0;
			tam = se_va ? 1.0 : smoothstep(0.0, 0.22, hay);
			corre.y += se_va ? 0.0 : 0.20 * (1.0 - min(hay * hay * 9.0, 1.0));
			if (que >= PZ_DERRUMBE) {                             // nadie la viene a buscar: al piso, y se la traga la tierra con lo demás
				corre.y -= min(pz_ahora.y * pz_ahora.y * PZ_G * 0.5, max(a.y + corre.y - 0.07, 0.0));
				h = max(h, clamp((que == PZ_DERRUMBE ? pz_mas.y * 0.6 : pz_mas.y * 1.8) - 0.8 * fract(d.w * 7.0), 0.0, 1.0));
			}
			pz_llevar(v, n, tg, centro, corre, q, tam);
			if (h > 0.0) {
				pz_hundir(v, centro + corre, max(centro.y + corre.y, 0.0) + 0.30, d.w, h);
				tam *= 1.0 - step(1.0, h);
			}
			suelta = 1.0;
			cayo = true;
		} else if (hace.x > 98.0) {
			tam = 0.0;
			cayo = true;
		} else {                                                  // atacaron la obra: lo último que se puso se cae
			if (mat == 7) {
				tam = 1.0 - smoothstep(0.0, 0.35, hace.x);
				pz_llevar(v, n, tg, centro, vec3(0.0), vec4(0.0, 0.0, 0.0, 1.0), tam);
			} else {
				if (hace.y < 98.0) {                              // todavía estaba llegando
					pz_viene(k, hace.y, a, false, d.w, v, corre, q, tam);
					pz_llevar(v, n, tg, centro, corre, q, tam);
				}
				pz_soltar(v, n, tg, k, hace.x, false, d.w, 0.06, 0.5, tam);
			}
			suelta = 1.0;
			cayo = true;
		}
		if (!utileria) {                                          // todavía no tiene al lado lo que le va a hacer sombra
			suelta = max(suelta, pz_descubierta(ahora, a.w) * (1.0 - smoothstep(0.90, 1.0, ahora)));
		}
	} else if (utileria) {
		tam = 0.0;
	} else if (antes == PZ_DANO && d.x < 1.5) {
		vec2 hace = pz_hace(d.x);
		if (ahora < d.x && hace.y < 98.0 || ahora >= d.x && hace.x < 98.0) {      // la están reparando, o la estaban
			pz_viene(k, ahora < d.x ? hace.y : hace.x, a, false, d.w, v, corre, q, tam);
			suelta = clamp(length(corre) * 9.0, 0.0, 1.0);
			pz_llevar(v, n, tg, centro, corre, q, tam);
		}
		if (ahora < d.x) {
			pz_soltar(v, n, tg, k, hace.x, false, d.w, PZ_YACE, 0.5, tam);
			suelta = 1.0;
			cayo = true;
		}
	} else if (antes == PZ_DANO && d.x >= 2.0 && d.x < 3.0) {     // no se cae: se inclina sobre su pie. Si la reparan, se endereza
		float t = min(pz_hace(d.x - 2.0).x, 98.0);
		float ladeada = ahora < d.x - 2.0 ? 1.0 - exp(-t * 2.4) * cos(t * 6.0) : 1.0 - smoothstep(0.0, 1.5, t);
		if (que == PZ_DERRUMBE) {
			ladeada *= 1.0 - smoothstep(0.0, 0.9, pz_ahora.y);
		}
		pz_llevar(v, n, tg, vec3(a.x, 0.0, a.z), vec3(0.0), pz_giro(texelFetch(pz_tabla, ivec2(k, 9), 0).xyz * ladeada), 1.0);
	}

	// ---------- y encima, lo de ahora
	if (que == PZ_DESARME) {
		if (utileria && d.x < -0.5) {                             // los materiales que se habían gastado vuelven a su pila
			float t = pz_desarme(d.y);
			if (tam <= 0.0 && d.y <= pz_mas.x && t > 0.0) {
				float p = min(t / 0.5, 1.0);
				centro = a.xyz;
				cayo = false;
				tam = smoothstep(0.0, 0.3, p);
				pz_llevar(v, n, tg, centro, vec3(0.0, 0.22 * (1.0 - p * p), 0.0), vec4(0.0, 0.0, 0.0, 1.0), tam);
			}
			if (!cayo && tam > 0.0 && pz_mas.y > 0.0) {           // y al final se los llevan: se hunden de a uno
				float h = clamp(pz_mas.y * 1.8 - 0.8 * fract(d.w * 7.0), 0.0, 1.0);
				pz_hundir(v, centro, 0.30, d.w, h);
			}
		} else if (!cayo && tam > 0.0) {
			float t = pz_desarme(mat == 7 ? a.w - PZ_FORRO : a.w);
			if (t > 0.0 && mat == 7) {                            // la oscuridad de adentro no se cae
				tam = 1.0 - smoothstep(0.0, 0.5, t);
				pz_llevar(v, n, tg, centro, vec3(0.0), vec4(0.0, 0.0, 0.0, 1.0), tam);
			} else if (t > 0.0) {
				vec2 queda = poste ? vec2(0.06, 0.35) : pz_queda(d.w);      // el poste, como _volcar_grua() en piezas3d.gd
				suelta = max(suelta, clamp(pz_soltar(v, n, tg, k, t, !poste, d.w, queda.x, queda.y, tam) * 9.0, 0.0, 1.0));
			}
			if (!utileria) {
				suelta = max(suelta, pz_descubierta(resta, a.w) * (1.0 - smoothstep(pz_mas.x - 0.10, pz_mas.x, resta)));
			}
		}
	} else if (que == PZ_DERRUMBE && !cayo && tam > 0.0) {
		float t = pz_ahora.y;
		q = vec4(0.0, 0.0, 0.0, 1.0);
		corre = vec3(0.0);
		centro = a.xyz;
		float chico = 1.0;
		if (cuerpo >= 0) {
			pz_cuerpo(cuerpo, t, centro, corre, q);
			corre.y += pz_piso(centro + corre, float(cuerpo), modelo);
			if (mat == 7) {                                       // la oscuridad de adentro y el forro de un techo van con él, se meten y se encogen enseguida: si no, asoman entre las tejas
				float va = length(corre);
				float cuanto = min(1.0 - smoothstep(0.03, 0.16, va), 1.0 - smoothstep(1.5, 2.2, t));
				// el forro mira para abajo y se va para abajo. Lo oscuro de una pared o de una tapa, para atrás: para adelante taparía sus tablas
				v = a.xyz + (v - a.xyz) * cuanto + n * (n.y < -0.3 ? 1.0 : -1.0) * min(va * 1.2, 0.12);
				tam *= cuanto;
			} else if (mat == 4) {
				v += pz_trapo(k, a.y - v.y, d.w, smoothstep(0.02, 0.35, length(corre)) * (1.0 - smoothstep(2.0, 3.0, t)));
			}
		} else if (mat == 5) {                                    // las matas, aplastadas
			chico = (1.0 - 0.8 * smoothstep(0.5, 1.4, t)) * (1.0 - smoothstep(0.0, 1.5, pz_mas.y));
		} else if (mat == 7) {
			chico = 1.0 - smoothstep(0.1, 0.6, t);
		} else if (mat == 6) {                                    // la tierra que se pisó y los montones no se caen: se hunden con lo demás
			corre.y += pz_piso(centro, float(k), modelo);
		} else {
			centro = pz_caer(k, cae_hace, corre, q);
			vec3 cg = texelFetch(pz_tabla, ivec2(k, 7), 0).www * 0.5;
			corre.y += pz_piso(vec3(centro.x + corre.x, cg.y, centro.z + corre.z), float(k), modelo);
		}
		suelta = max(suelta, clamp(length(corre) * 5.0, 0.0, 1.0));
		if (pz_mas.w > 0.0) {                                     // el temblor de antes de ceder
			float w = pz_mas.w * (0.2 + a.y);
			corre += vec3(sin(t * 71.0 + d.w * 9.0), 0.4 * sin(t * 93.0 + d.w * 20.0), cos(t * 63.0 + d.w * 14.0)) * w * 0.004;
		}
		pz_llevar(v, n, tg, centro, corre, q, chico);
		tam *= chico;
	}
	// los lados de adentro, sólo mientras se pueden ver: con la pieza en el aire, o si todavía no tiene vecinas. Quieta, asomarían por
	// las juntas, y al volver al modelo de siempre se notaría
	if (tam <= 0.0 || pz_malla == PZ_ADENTRO && suelta < 0.02) {
		v = centro;                                               // todos en un punto: no se dibuja
	}
}
