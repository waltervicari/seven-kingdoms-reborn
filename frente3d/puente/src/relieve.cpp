// GPL-3.0-or-later
#include "relieve.h"
#include "acantilado.h"
#include "ruido.h"

#include <godot_cpp/classes/mesh.hpp>
#include <godot_cpp/core/class_db.hpp>
#include <godot_cpp/variant/packed_color_array.hpp>
#include <godot_cpp/variant/packed_vector3_array.hpp>

#include <string.h>

#include <algorithm>
#include <atomic>
#include <chrono>
#include <map>
#include <queue>
#include <string>
#include <thread>

using namespace godot;

static const float NIVEL_AGUA = -0.35f, ESCALON = 1.2f;		// las medidas de la propuesta
static const float SURCOS = 0.50f;							// de lomo a lomo en un campo arado
static const float SIN_AGUA = 0.08f;							// canal "mojado" de la tierra común; ver terreno.gdshader
static const float SECO_ANDADO = 0.95f;						// por donde más se anda en una ciudad, cuánto de eso se seca: menos que el paso de una rampa
static const float LOMA = 0.95f;							// lo que sube el llano entre la costa y el pie de una meseta

typedef std::chrono::steady_clock Reloj;
static double ms_desde(Reloj::time_point t) {
	return std::chrono::duration<double, std::milli>(Reloj::now() - t).count();
}

// Reparte trabajos entre cuatro hilos como mucho: es una PC compartida y son unos milisegundos. Con más de MUCHOS, entre ocho: son
// décimas de segundo. Es el mapa entero al empezar, y también jugando, si de una vez cambian tantos. por_hilo: desde cuántos vale la pena abrir otro; un sector de mapas ya son 1 o 2 ms
static const int MUCHOS = 400;		// el mapa son 625 sectores
template <class F>
static void repartir(int cuantos, F tarea, int por_hilo = 4) {
	int hilos = std::min({ cuantos > MUCHOS ? 8 : 4, (int)std::thread::hardware_concurrency(), cuantos / por_hilo });
	if (hilos < 2) {
		for (int i = 0; i < cuantos; i++) {
			tarea(i);
		}
		return;
	}
	std::atomic<int> proximo(0);
	auto correr = [&]() {
		for (int i; (i = proximo++) < cuantos;) {
			tarea(i);
		}
	};
	std::vector<std::thread> v;
	for (int i = 1; i < hilos; i++) {
		v.emplace_back(correr);
	}
	correr();
	for (std::thread &h : v) {
		h.join();
	}
}

static inline float de_media(uint16_t m) {
	const int e = m >> 10 & 31;
	const float f = e ? ldexpf(float(1024 + (m & 1023)), e - 25) : ldexpf(float(m & 1023), -24);
	return m & 0x8000 ? -f : f;
}

static inline uint16_t a_media(float f) {		// punto flotante de 16 bits
	uint32_t x;
	memcpy(&x, &f, 4);
	uint32_t signo = x >> 16 & 0x8000, m = x & 0x7fffff;
	int e = int(x >> 23 & 255) - 112;
	if (e <= 0) {
		return signo;		// menos de 0,00006: para una altura es cero
	}
	return e > 30 ? signo | 0x7bff : signo | e << 10 | m >> 13;
}

static inline uint8_t a_byte(float v) {
	return uint8_t(tope(v, 0.f, 1.f) * 255.f + 0.5f);
}

static inline bool adentro(int x, int z) {
	return x >= 0 && z >= 0 && x < Relieve::LADO && z < Relieve::LADO;
}

static const int VECINOS[8][2] = { { 0, -1 }, { 1, 0 }, { 0, 1 }, { -1, 0 }, { 1, -1 }, { 1, 1 }, { -1, 1 }, { -1, -1 } };

Relieve::Relieve() :
		clase(LADO * LADO), sucia(LADO * LADO), a_mano(LADO * LADO), porque(LADO * LADO), falta(SECTORES * SECTORES), porque_falta(SECTORES * SECTORES), arbol_antes(LADO * LADO, -1), loma(LADO * LADO), mar(LADO * LADO), escalon(LADO * LADO), claro(LADO * LADO), abierto(LADO * LADO),
		arboles(LADO * LADO), alto(N * N), linde(N * N, 9.f), costa(N * N), rampa(N * N), labio(N * N), macizo(N * N), tex_alturas(N * N * 4),
		tex_mascaras(N * N * 4), tex_zonas(N * N * 4), roca_sucia(SECTORES_ROCA * SECTORES_ROCA) {
	// Los campos por casillero se leen con una curva de segundo grado (B-spline): es suave, y en el centro del
	// casillero siempre manda el valor propio. Por eso el agua del juego es agua acá, y el llano, llano
	for (int i = 0; i < POR_CELDA; i++) {
		float f = (i + 0.5f) / POR_CELDA - 0.5f;
		peso[i][0] = 0.5f * (0.5f - f) * (0.5f - f);
		peso[i][1] = 0.75f - f * f;
		peso[i][2] = 0.5f * (0.5f + f) * (0.5f + f);
	}
}

// ------------------------------------------------------------------ casilleros

void Relieve::marcar(int x1, int z1, int x2, int z2, int que) {
	for (int z = std::max(z1, 0); z <= std::min(z2, LADO - 1); z++) {
		for (int x = std::max(x1, 0); x <= std::min(x2, LADO - 1); x++) {
			sucia[z * LADO + x] = std::max(sucia[z * LADO + x], (uint8_t)que);
			porque[z * LADO + x] |= causa;
		}
	}
}

void Relieve::clasificar(const uint8_t *suelo, const uint8_t *cosas) {
	std::vector<int> cola;
	cola.reserve(LADO * LADO);
	for (int i = 0; i < LADO * LADO; i++) {
		int manda = suelo[i] & 7, otro = suelo[i] >> 3 & 7;
		if (!manda) {
			clase[i] = DESCONOCIDA;
			continue;
		}
		if ((cosas[i] & 15) == 1) {
			clase[i] = COLINA;
		} else if (std::max(manda, otro) == 4) {
			clase[i] = std::min(manda, otro) == 4 ? MESETA : RAMPA;		// gen_hills deja una baldosa mixta en cada paso
		} else {
			clase[i] = manda == 1 ? AGUA : LLANO;
		}
		claro[i] = manda == 2 ? 0.30f : manda == 1 ? 0.45f : 0.68f;
		cola.push_back(i);
	}

	lista_rampas.clear();
	for (int i = 0; i < LADO * LADO; i++) {
		if (clase[i] != RAMPA) {
			continue;
		}
		int x = i % LADO, z = i / LADO, baja = -1, sube = -1;
		for (int v = 0; v < 4; v++) {
			int a = x + VECINOS[v][0], b = z + VECINOS[v][1];
			if (adentro(a, b)) {
				int c = clase[b * LADO + a];
				if (c == LLANO) {
					baja = v;
				} else if (c == MESETA) {
					sube = v;
				}
			}
		}
		if (baja < 0 && sube >= 0) {
			const int v = (sube + 2) % 4, a = x + VECINOS[v][0], b = z + VECINOS[v][1];
			if (adentro(a, b) && clase[b * LADO + a] == DESCONOCIDA) {
				baja = v;		// todavía no se exploró abajo
			}
		}
		if (baja < 0) {
			clase[i] = MESETA;		// da contra otra colina: el generador también deja de esos
			continue;
		}
		lista_rampas.push_back({ x + 0.5f, z + 0.5f, VECINOS[baja][0], VECINOS[baja][1] });
	}

	// lo que todavía no se exploró sigue como lo más cercano que se conoce: abajo de la niebla no hay un barranco
	for (size_t p = 0; p < cola.size(); p++) {
		int x = cola[p] % LADO, z = cola[p] / LADO;
		for (int v = 0; v < 4; v++) {
			int a = x + VECINOS[v][0], b = z + VECINOS[v][1];
			if (adentro(a, b) && clase[b * LADO + a] == DESCONOCIDA) {
				int c = clase[cola[p]];
				clase[b * LADO + a] = c == RAMPA ? MESETA : c;
				claro[b * LADO + a] = claro[cola[p]];
				cola.push_back(b * LADO + a);
			}
		}
	}
}

// Distancia al cuadrado de cada casillero al más cercano que cumple, de a filas y después de a columnas
static std::vector<float> distancia2(const std::vector<uint8_t> &cumple, int lado, float tope2) {
	std::vector<float> filas(lado * lado), d(lado * lado);
	const int R = (int)sqrtf(tope2);
	for (int z = 0; z < lado; z++) {
		int ultimo = -1000;
		for (int x = 0; x < lado; x++) {
			ultimo = cumple[z * lado + x] ? x : ultimo;
			filas[z * lado + x] = x - ultimo;
		}
		ultimo = 1000 + lado;
		for (int x = lado - 1; x >= 0; x--) {
			ultimo = cumple[z * lado + x] ? x : ultimo;
			float &f = filas[z * lado + x];
			f = std::min(f, float(ultimo - x));
			f *= f;
		}
	}
	for (int z = 0; z < lado; z++) {
		for (int x = 0; x < lado; x++) {
			float mejor = tope2;
			for (int b = std::max(z - R, 0); b <= std::min(z + R, lado - 1); b++) {
				mejor = std::min(mejor, filas[b * lado + x] + (b - z) * (b - z));
			}
			d[z * lado + x] = mejor;
		}
	}
	return d;
}

// El tipo de pasto de la simulación cambia de a rectángulos. Se lo borronea: si no, de lejos se veían los lados derechos
void Relieve::ablandar_claro() {
	std::vector<float> antes;
	for (int vuelta = 0; vuelta < 7; vuelta++) {
		antes = claro;
		for (int z = 1; z < LADO - 1; z++) {
			const float *f = &antes[z * LADO];
			for (int x = 1; x < LADO - 1; x++) {
				claro[z * LADO + x] = 0.25f * f[x] + 0.125f * (f[x - 1] + f[x + 1] + f[x - LADO] + f[x + LADO]) + 0.0625f * (f[x - LADO - 1] + f[x - LADO + 1] + f[x + LADO - 1] + f[x + LADO + 1]);
			}
		}
	}
}

// Distancia con signo a la costa, en casilleros: positiva mar adentro
void Relieve::medir_distancias() {
	std::vector<uint8_t> agua(LADO * LADO), tierra(LADO * LADO);
	for (int i = 0; i < LADO * LADO; i++) {
		agua[i] = clase[i] == AGUA;
		tierra[i] = !agua[i];
	}
	if (agua == agua_antes) {
		return;
	}
	agua_antes = agua;
	const std::vector<float> a = distancia2(agua, LADO, 81), t = distancia2(tierra, LADO, 81);
	for (int i = 0; i < LADO * LADO; i++) {
		mar[i] = agua[i] ? sqrtf(t[i]) - 0.5f : 0.5f - sqrtf(a[i]);
	}
	// cuánta agua hay en un cuadrado de 11 x 11: en una charca no hay olas, ni espuma, ni arena
	const int R = 5;
	std::vector<float> filas(LADO * LADO);
	for (int vuelta = 0; vuelta < 2; vuelta++) {
		for (int j = 0; j < LADO; j++) {
			float suma = 0;
			auto lee = [&](int k) { k = std::clamp(k, 0, LADO - 1); return vuelta ? filas[k * LADO + j] : float(agua[j * LADO + k]); };
			for (int k = -R; k <= R; k++) {
				suma += lee(k);
			}
			for (int k = 0; k < LADO; k++) {
				(vuelta ? abierto[k * LADO + j] : filas[j * LADO + k]) = suma / (2 * R + 1);
				suma += lee(k + R + 1) - lee(k - R);
			}
		}
	}
	for (float &v : abierto) {
		v = suave(0.27f, 0.45f, v);
	}
	suavizar_costa();
}

// La costa sigue la línea más suave que deja cada casillero de su lado, y no los escalones de los casilleros. Primero se le suma
// una deriva grande, así no queda derecha; después se alisa, y cada vez se empuja lo que quedó del lado equivocado. Lo que se
// mide es el valor que lee hacer_alturas() en el centro del casillero: con la curva de segundo grado, 0,5625 es propio.
void Relieve::suavizar_costa() {
	const Ruido &ruido = Ruido::tabla();
	std::vector<int> cerca;
	for (int z = 1; z < LADO - 1; z++) {
		for (int x = 1; x < LADO - 1; x++) {
			if (fabsf(mar[z * LADO + x]) < 3.f) {
				cerca.push_back(z * LADO + x);
			}
		}
	}
	for (int i : cerca) {
		mar[i] += 0.75f * ruido(i % LADO + 0.5f, i / LADO + 0.5f, 14, 25) * suave(3.f, 1.5f, fabsf(mar[i]));
	}
	auto empujar = [&](int i) {
		const float v = 0.5625f * mar[i] + 0.09375f * (mar[i - 1] + mar[i + 1] + mar[i - LADO] + mar[i + LADO])
				+ 0.015625f * (mar[i - LADO - 1] + mar[i - LADO + 1] + mar[i + LADO - 1] + mar[i + LADO + 1]);
		const float deja = mezclar(0.20f, 0.32f, abierto[i]);		// en el mar, más lejos del centro: ver hacer_alturas()
		if (clase[i] == AGUA && v < deja) {
			mar[i] += (deja - v) / 0.5625f;
		} else if (clase[i] != AGUA && v > -deja) {
			mar[i] -= (v + deja) / 0.5625f;
		}
	};
	const std::vector<float> lejos = mar;		// adentro manda la distancia: si no, una charca angosta se queda sin fondo
	std::vector<float> antes;
	for (int vuelta = 0; vuelta < 8; vuelta++) {
		antes = mar;
		for (int i : cerca) {
			mar[i] = 0.25f * antes[i] + 0.125f * (antes[i - 1] + antes[i + 1] + antes[i - LADO] + antes[i + LADO])
					+ 0.0625f * (antes[i - LADO - 1] + antes[i - LADO + 1] + antes[i + LADO - 1] + antes[i + LADO + 1]);
		}
		for (int i : cerca) {
			mar[i] += 0.22f * suave(0.6f, 1.6f, fabsf(lejos[i])) * (lejos[i] * 1.15f - mar[i]);
			empujar(i);
		}
	}
	for (int vuelta = 0; vuelta < 4; vuelta++) {
		for (int i : cerca) {
			empujar(i);
		}
	}
}

// Un campo que vale 1, 2, 3... hacia adentro de la meseta, -1, -2, -3... hacia afuera, y pasa por 0 en el medio de la
// franja de colina: ahí va el acantilado
void Relieve::subir_mesetas() {
	const float LEJOS = 3.5f;
	std::vector<float> v(LADO * LADO);
	std::vector<int> colinas;
	for (int i = 0; i < LADO * LADO; i++) {
		int c = clase[i];
		v[i] = c == MESETA ? 1.f : c == COLINA || c == RAMPA ? 0.f : -1.f;
		if (c == COLINA) {
			colinas.push_back(i);
		}
	}
	// una rampa sola, sin meseta detrás, es toda la meseta
	for (const Rampa &r : lista_rampas) {
		int x = (int)r.x - r.dx, z = (int)r.z - r.dz;
		if (!adentro(x, z) || clase[z * LADO + x] != MESETA) {
			v[(int)r.z * LADO + (int)r.x] = 0.6f;
		}
	}
	// colinas que no rodean nada: un cerro
	std::vector<uint8_t> visto(LADO * LADO);
	for (int semilla : colinas) {
		if (visto[semilla]) {
			continue;
		}
		std::vector<int> grupo(1, semilla);
		visto[semilla] = 1;
		bool arriba = false;
		for (size_t p = 0; p < grupo.size(); p++) {
			for (const auto &d : VECINOS) {
				int x = grupo[p] % LADO + d[0], z = grupo[p] / LADO + d[1];
				if (!adentro(x, z)) {
					continue;
				}
				int i = z * LADO + x;
				arriba |= v[i] > 0.5f;
				if (clase[i] == COLINA && !visto[i]) {
					visto[i] = 1;
					grupo.push_back(i);
				}
			}
		}
		if (!arriba) {
			for (int i : grupo) {
				v[i] = 0.6f;
			}
		}
	}
	for (int vuelta = 0; vuelta < 60; vuelta++) {
		for (int i : colinas) {
			if (v[i] == 0.6f) {
				continue;
			}
			float suma = 0, n = 0;
			for (int d = 0; d < 8; d++) {
				int x = i % LADO + VECINOS[d][0], z = i / LADO + VECINOS[d][1];
				if (adentro(x, z)) {
					float w = d < 4 ? 1.f : 0.5f;
					suma += v[z * LADO + x] * w;
					n += w;
				}
			}
			v[i] = suma / n;
		}
	}
	// más allá de la franja, la distancia
	std::vector<uint8_t> no_alta(LADO * LADO), franja(LADO * LADO);
	for (int i = 0; i < LADO * LADO; i++) {
		no_alta[i] = clase[i] != MESETA;
		franja[i] = clase[i] == COLINA || clase[i] == RAMPA;
	}
	const std::vector<float> d_alta = distancia2(no_alta, LADO, LEJOS * LEJOS), d_baja = distancia2(franja, LADO, LEJOS * LEJOS);
	for (int i = 0; i < LADO * LADO; i++) {
		escalon[i] = franja[i] ? v[i] : clase[i] == MESETA ? sqrtf(d_alta[i]) : -sqrtf(d_baja[i]);
	}
}

// Las lomas del llano: la altura original, sin el sorteo de shuffle_level, que la vuelve ruido casillero por casillero
void Relieve::suavizar_llano(const uint8_t *alturas, const uint8_t *suelo) {
	const int V = LADO + 1, R = 4;
	std::vector<float> h(V * V), b(V * V), peso_v(V * V);
	std::vector<uint8_t> hay(V * V);
	for (int z = 0; z < LADO; z++) {
		for (int x = 0; x < LADO; x++) {
			if (suelo[z * LADO + x] & 7) {
				hay[z * V + x] = hay[z * V + x + 1] = hay[(z + 1) * V + x] = hay[(z + 1) * V + x + 1] = 1;
			}
		}
	}
	float k[R + 1];
	for (int i = 0; i <= R; i++) {
		k[i] = expf(-0.5f * i * i / (1.7f * 1.7f));
	}
	for (int i = 0; i < V * V; i++) {
		h[i] = hay[i] ? tope(alturas[i], 60, 200) - 60 : 0;
		peso_v[i] = hay[i];
	}
	auto pasada = [&](std::vector<float> &m, int dx, int dz) {
		repartir(V, [&](int z) {
			for (int x = 0; x < V; x++) {
				float s = 0;
				for (int i = -R; i <= R; i++) {
					int a = x + i * dx, c = z + i * dz;
					if (a >= 0 && c >= 0 && a < V && c < V) {
						s += m[c * V + a] * k[abs(i)];
					}
				}
				b[z * V + x] = s;
			}
		});
		m.swap(b);
	};
	for (int vuelta = 0; vuelta < 2; vuelta++) {
		pasada(h, 1, 0);
		pasada(h, 0, 1);
		pasada(peso_v, 1, 0);
		pasada(peso_v, 0, 1);
	}
	for (int z = 0; z < LADO; z++) {
		for (int x = 0; x < LADO; x++) {
			int i = z * V + x;
			float s = h[i] + h[i + 1] + h[i + V] + h[i + V + 1], p = peso_v[i] + peso_v[i + 1] + peso_v[i + V] + peso_v[i + V + 1];
			loma[z * LADO + x] = p > 1e-4f ? s / p / 140.f * LOMA : 0.f;
		}
	}
}

void Relieve::poner_huellas(const PackedInt32Array &lista) {
	causa = LO_CONSTRUIDO;
	std::vector<Huella> nuevas, otros_sitios;
	for (int i = 0; i + 4 < lista.size(); i += 5) {
		Huella h = { lista[i], lista[i + 1], lista[i + 2], lista[i + 3], lista[i + 4], 0 };
		if (h.clase == PUERTO) {
			continue;		// un puerto está mitad en el agua
		}
		if (h.clase == TIRADO || h.clase == YACIMIENTO) {
			otros_sitios.push_back(h);
			continue;
		}
		float suma = 0;
		int n = 0;
		for (int z = h.z1; z <= h.z2; z++) {
			for (int x = h.x1; x <= h.x2; x++) {
				if (adentro(x, z)) {
					suma += loma[z * LADO + x];
					n++;
				}
			}
		}
		h.nivel = std::max(n ? suma / n : 0.f, 0.06f);
		nuevas.push_back(h);
	}
	for (const Huella &h : huellas) {
		if (std::find(nuevas.begin(), nuevas.end(), h) == nuevas.end()) {
			marcar(h.x1 - 3, h.z1 - 3, h.x2 + 3, h.z2 + 3);
		}
	}
	for (const Huella &h : nuevas) {
		if (std::find(huellas.begin(), huellas.end(), h) == huellas.end()) {
			marcar(h.x1 - 3, h.z1 - 3, h.x2 + 3, h.z2 + 3);
		}
	}
	const bool otras = huellas != nuevas || sitios != otros_sitios;
	if (recordado) {
		otro_terreno = recordado = false;		// ya se buscaron en este terreno, y lo que no se encontró, tampoco está
	}
	marcar_yacimientos(sitios, otros_sitios);
	marcar_yacimientos(otros_sitios, sitios);
	sitios.swap(otros_sitios);
	huellas.swap(nuevas);
	if (otras || otro_terreno) {
		if (con_caminos) {
			trazar_sendas(nuevas);
		}
		if (con_tiras) {
			arar();
		}
		if (con_caminos) {
			trazar_senderos();
		}
		otro_terreno = false;
	}
}

void Relieve::marcar_yacimientos(const std::vector<Huella> &unos, const std::vector<Huella> &otros) {
	for (const Huella &h : unos) {
		if (h.clase == YACIMIENTO && std::find(otros.begin(), otros.end(), h) == otros.end()) {
			marcar(h.x1 - 2, h.z1 - 2, h.x2 + 2, h.z2 + 2, 1);
		}
	}
}

// Distancia con signo a un rectángulo de esquinas redondeadas (negativa adentro)
static inline float caja(float x, float z, float x1, float x2, float z1, float z2) {
	const float r = 0.4f;
	float a = fabsf(x - (x1 + x2) / 2) - (x2 - x1) / 2 + r, b = fabsf(z - (z1 + z2) / 2) - (z2 - z1) / 2 + r;
	return hypotf(std::max(a, 0.f), std::max(b, 0.f)) + std::min(std::max(a, b), 0.f) - r;
}

// ------------------------------------------------------------------ caminos
//
// Adorno: la gente va y viene entre lo que está construido, y el pasto se gasta. No es una regla del juego ni se camina más
// rápido por ahí. Sólo se unen vecinos, y sólo lo que ya se ve: la lista de huellas trae lo explorado.

static const float PORTON_X = 0.62f, PORTON_Z = 1.36f;		// el portón del fuerte, desde el medio de su huella; mira al sudeste, como en el dibujo del mapa
static const float AFUERA_X = 0.98f, AFUERA_Z = 2.02f;		// y un paso más allá, ya fuera de la huella

// A qué distancia está el tronco más cercano, y dónde
float Relieve::al_arbol(float x, float z, float &ax, float &az) const {
	float d = 9;
	for (int j = std::max((int)z - 1, 0); j <= std::min((int)z + 1, LADO - 1); j++) {
		for (int i = std::max((int)x - 1, 0); i <= std::min((int)x + 1, LADO - 1); i++) {
			for (const Arbol &a : arboles[j * LADO + i]) {
				const float e = hypotf(a.x - x, a.z - z);
				if (e < d) {
					d = e;
					ax = a.x;
					az = a.z;
				}
			}
		}
	}
	return d;
}

// Los puntos de un camino van de a 1/256 de casillero desde que se hacen: así ocupan poco al guardar, y vuelven a ser exactamente los mismos
static const float REJA = 256.f;
static void a_la_reja(std::vector<float> &v) {
	for (float &f : v) {
		f = tope(roundf(f * REJA), 0.f, 65535.f) / REJA;
	}
}

static const int ALREDEDOR = 5;		// hasta cuántos casilleros afuera de los dos lugares se busca por dónde ir

bool Relieve::buscar_camino(const Huella &de, const Huella &a, Senda &s) const {
	const int M = ALREDEDOR, x1 = std::max(std::min(de.x1, a.x1) - M, 0), z1 = std::max(std::min(de.z1, a.z1) - M, 0);
	const int x2 = std::min(std::max(de.x2, a.x2) + M, LADO - 1), z2 = std::min(std::max(de.z2, a.z2) + M, LADO - 1);
	const int W = x2 - x1 + 1, H = z2 - z1 + 1;
	const Ruido &ruido = Ruido::tabla();
	std::vector<float> cuesta(W * H), va(W * H, 1e9f);
	std::vector<int> vino(W * H, -1);
	for (int z = z1; z <= z2; z++) {
		for (int x = x1; x <= x2; x++) {
			const int i = z * LADO + x, c = clase[i];
			float k = c == COLINA || c == AGUA || !arboles[i].empty() ? 0 : 1.f + 0.9f * ruido.parejo(x, z, 26, 91);		// un bosque se rodea
			if (k > 0) {
				k += mar[i] > -1.2f ? 1.5f : 0.f;
				for (int v = 0; v < 8; v++) {
					const int p = x + VECINOS[v][0], q = z + VECINOS[v][1];
					if (adentro(p, q) && !arboles[q * LADO + p].empty()) {
						k += v < 4 ? 1.6f : 0.8f;		// debajo de las copas, si no hay más remedio
					}
				}
			}
			cuesta[(z - z1) * W + x - x1] = k;
		}
	}
	for (const Huella &h : huellas) {
		const bool punta = &h == &de || &h == &a;
		for (int z = std::max(h.z1, z1); z <= std::min(h.z2, z2); z++) {
			for (int x = std::max(h.x1, x1); x <= std::min(h.x2, x2); x++) {
				cuesta[(z - z1) * W + x - x1] = punta && h.clase != FUERTE ? 0.4f : 0.f;		// a un fuerte se entra por el portón
			}
		}
	}
	auto punta_en = [&](const Huella &h) {
		int x = (h.x1 + h.x2 + 1) / 2, z = (h.z1 + h.z2 + 1) / 2;
		if (h.clase == FUERTE) {
			x = std::clamp(int((h.x1 + h.x2 + 1) * 0.5f + AFUERA_X), x1, x2);
			z = std::clamp(int((h.z1 + h.z2 + 1) * 0.5f + AFUERA_Z), z1, z2);
		}
		return (z - z1) * W + x - x1;
	};
	const int sale = punta_en(de), llega = punta_en(a);
	if (cuesta[sale] <= 0 || cuesta[llega] <= 0) {
		return false;		// el portón da contra una roca, el agua, un árbol u otro edificio
	}
	std::priority_queue<std::pair<float, int>> cola;
	va[sale] = 0;
	cola.push({ 0.f, sale });
	while (!cola.empty()) {
		const auto [d, i] = cola.top();
		cola.pop();
		if (i == llega) {
			break;
		}
		if (-d > va[i]) {
			continue;
		}
		for (int v = 0; v < 8; v++) {
			const int x = i % W + VECINOS[v][0], z = i / W + VECINOS[v][1];
			if (x < 0 || z < 0 || x >= W || z >= H || cuesta[z * W + x] <= 0) {
				continue;
			}
			if (v > 3 && (cuesta[i / W * W + x] <= 0 || cuesta[z * W + i % W] <= 0)) {
				continue;		// no corta una punta de agua o de roca
			}
			const float n = va[i] + (cuesta[i] + cuesta[z * W + x]) * (v > 3 ? 0.7071f : 0.5f);
			if (n < va[z * W + x] - 1e-5f) {
				va[z * W + x] = n;
				vino[z * W + x] = i;
				cola.push({ -n, z * W + x });
			}
		}
	}
	if (vino[llega] < 0) {
		return false;
	}
	std::vector<float> px, pz;
	for (int i = llega; i >= 0; i = vino[i]) {
		px.push_back(i % W + x1 + 0.5f);
		pz.push_back(i / W + z1 + 0.5f);
	}
	if (px.size() > 34) {
		return false;		// da demasiada vuelta: nadie va por ahí
	}
	auto porton = [&](const Huella &h, bool al_final) {		// el último paso, derecho a la puerta
		if (h.clase == FUERTE) {
			const float x = (h.x1 + h.x2 + 1) * 0.5f, z = (h.z1 + h.z2 + 1) * 0.5f;
			const size_t p = al_final ? px.size() - 1 : 0;
			px[p] = x + AFUERA_X;
			pz[p] = z + AFUERA_Z;
			px.insert(al_final ? px.end() : px.begin(), x + PORTON_X);
			pz.insert(al_final ? pz.end() : pz.begin(), z + PORTON_Z);
		}
	};
	porton(a, false);		// va de la llegada a la salida
	porton(de, true);
	// alisado: las puntas quedan fijas
	for (int vuelta = 0; vuelta < 3; vuelta++) {
		const std::vector<float> qx = px, qz = pz;
		for (size_t i = 1; i + 1 < px.size(); i++) {
			px[i] = 0.25f * qx[i - 1] + 0.5f * qx[i] + 0.25f * qx[i + 1];
			pz[i] = 0.25f * qz[i - 1] + 0.5f * qz[i] + 0.25f * qz[i + 1];
		}
	}
	for (size_t i = 0; i + 1 < px.size(); i++) {
		for (int k = 0; k < 2; k++) {
			const float f = k * 0.5f, x = mezclar(px[i], px[i + 1], f), z = mezclar(pz[i], pz[i + 1], f);
			const float hasta = std::min(i + f, px.size() - 1 - i - f), libre = 0.35f * suave(0, 2, hasta);		// en la puerta, sin correrse
			s.x.push_back(x + libre * ruido(x, z, 20, 92));
			s.z.push_back(z + libre * ruido(x, z, 20, 93));
		}
	}
	// lo que al alisar se arrimó a un tronco, se aparta
	const float APARTE = 0.95f;
	for (int vuelta = 0; vuelta < 3; vuelta++) {
		for (size_t i = 1; i + 1 < s.x.size(); i++) {
			float ax = 0, az = 0;
			const float d = al_arbol(s.x[i], s.z[i], ax, az);
			if (d < APARTE && d > 0.01f) {
				const float corre = (APARTE - d) * 0.7f / d;
				s.x[i] = tope(s.x[i] + (s.x[i] - ax) * corre, 0.1f, LADO - 0.1f);
				s.z[i] = tope(s.z[i] + (s.z[i] - az) * corre, 0.1f, LADO - 0.1f);
			}
		}
		for (size_t i = 1; i + 1 < s.x.size(); i++) {
			s.x[i] = 0.2f * s.x[i - 1] + 0.6f * s.x[i] + 0.2f * s.x[i + 1];
			s.z[i] = 0.2f * s.z[i - 1] + 0.6f * s.z[i] + 0.2f * s.z[i + 1];
		}
	}
	a_la_reja(s.x);
	a_la_reja(s.z);
	for (size_t i = 0; i < s.x.size(); i++) {
		const int c = clase[(int)s.z[i] * LADO + (int)s.x[i]];
		if (c == AGUA || c == COLINA) {
			s = Senda();
			return false;
		}
	}
	s.caja();
	return true;
}

// habia: las huellas de la vez anterior
void Relieve::trazar_sendas(const std::vector<Huella> &habia) {
	const float LEJOS = 17.f;
	auto separa = [](const Huella &a, const Huella &b) {
		const float x = std::max(std::max(a.x1 - b.x2, b.x1 - a.x2), 0), z = std::max(std::max(a.z1 - b.z2, b.z1 - a.z2), 0);
		return sqrtf(x * x + z * z);
	};
	// las cuentas de siempre, sin repetirlas: cuánto separa a cada dos, y en qué casilleros hay algo
	const size_t son = huellas.size();
	std::vector<float> separan(son * son);
	for (size_t i = 0; i < son; i++) {
		for (size_t j = i + 1; j < son; j++) {
			separan[i * son + j] = separan[j * son + i] = separa(huellas[i], huellas[j]);
		}
	}
	std::vector<uint8_t> ocupado(LADO * LADO);
	for (const Huella &h : huellas) {
		for (int z = std::max(h.z1, 0); z <= std::min(h.z2, LADO - 1); z++) {
			for (int x = std::max(h.x1, 0); x <= std::min(h.x2, LADO - 1); x++) {
				ocupado[z * LADO + x] = 1;
			}
		}
	}
	// uno que ya estaba sigue igual mientras se pueda pasar: descubrir un pedazo de mapa no corre los caminos de lugar
	auto sigue = [&](const Senda &s, const Huella &a, const Huella &b) {
		for (size_t p = 0; p < s.x.size(); p++) {
			const int x = std::clamp((int)s.x[p], 0, LADO - 1), z = std::clamp((int)s.z[p], 0, LADO - 1), c = clase[z * LADO + x];
			float ax, az;
			if (c == AGUA || c == COLINA || al_arbol(s.x[p], s.z[p], ax, az) < 0.35f) {
				return false;		// también si ahí creció un árbol
			}
			if (!ocupado[z * LADO + x]) {
				continue;
			}
			for (const Huella &h : huellas) {
				if (&h != &a && &h != &b && x >= h.x1 && x <= h.x2 && z >= h.z1 && z <= h.z2) {
					return false;
				}
			}
		}
		return s.uso > 0 || !otro_terreno;
	};
	// Donde no había por dónde pasar se vuelve a buscar cuando ahí cerca se fue algo: una obra que empieza encima de una ruina no tiene salida hasta que la ruina
	// se termina de ir, y se quedaba sin camino para siempre
	std::vector<Huella> se_fueron;
	for (const Huella &h : habia) {
		if (std::find(huellas.begin(), huellas.end(), h) == huellas.end()) {
			se_fueron.push_back(h);
		}
	}
	auto se_abrio = [&](const Huella &a, const Huella &b) {
		return std::any_of(se_fueron.begin(), se_fueron.end(), [&](const Huella &h) {
			return h.x2 >= std::min(a.x1, b.x1) - ALREDEDOR && h.x1 <= std::max(a.x2, b.x2) + ALREDEDOR && h.z2 >= std::min(a.z1, b.z1) - ALREDEDOR
					&& h.z1 <= std::max(a.z2, b.z2) + ALREDEDOR;
		});
	};
	std::vector<Senda> nuevas;
	std::map<std::array<int, 8>, Senda> quedan;
	for (size_t i = 0; i < huellas.size(); i++) {
		for (size_t j = i + 1; j < huellas.size(); j++) {
			const Huella &a = huellas[i], &b = huellas[j];
			const float d = separan[i * son + j];
			if (d > LEJOS || a.clase == GUARIDA || b.clase == GUARIDA) {
				continue;
			}
			bool al_medio = false;		// si hay otra más cerca de las dos, se pasa por ahí
			for (size_t k = 0; k < huellas.size() && !al_medio; k++) {
				al_medio = k != i && k != j && huellas[k].clase != GUARIDA && std::max(separan[i * son + k], separan[k * son + j]) < d;
			}
			if (al_medio) {
				continue;
			}
			const std::array<int, 8> cual = { a.x1, a.z1, a.x2, a.z2, b.x1, b.z1, b.x2, b.z2 };
			auto ya = caminos.find(cual);
			Senda s;
			if (ya != caminos.end() && sigue(ya->second, a, b) && (ya->second.uso > 0 || !se_abrio(a, b))) {
				s = ya->second;
			} else if (buscar_camino(a, b, s)) {
				s.uso = mezclar(1.f, 0.72f, tope(d / LEJOS, 0, 1));
			}
			quedan[cual] = s;
			if (s.uso > 0) {
				nuevas.push_back(s);
			}
		}
	}
	caminos.swap(quedan);
	marcar_sendas(sendas, nuevas);
	marcar_sendas(nuevas, sendas);
	sendas.swap(nuevas);
}

void Relieve::marcar_sendas(const std::vector<Senda> &unas, const std::vector<Senda> &otras) {
	for (const Senda &s : unas) {
		if (std::find(otras.begin(), otras.end(), s) == otras.end()) {
			for (size_t i = 0; i < s.x.size(); i++) {
				marcar((int)s.x[i] - 1, (int)s.z[i] - 1, (int)s.x[i] + 1, (int)s.z[i] + 1, 1);
			}
		}
	}
}

// ------------------------------------------------------------------ campos
//
// Adorno, como los caminos: al lado de cada pueblo, dos o tres tiras aradas con lomo y surco, cada una con lo suyo. Van en llano
// libre y ya explorado, y nunca donde hay algo. Si después se construye encima, esa tira se va; las demás no se mueven.

// estorban: lo construido y lo tirado que hay alrededor de ese pueblo
bool Relieve::se_puede_arar(const Besana &b, const std::vector<Huella> &todo) const {
	// lo que está más lejos que la punta de la tira no la puede tocar
	const float alcanza = hypotf(b.largo + 0.41f, b.ancho + 0.36f + fabsf(b.comba)) + 0.75f;
	std::vector<Huella> estorban;
	for (const Huella &h : todo) {
		if (hypotf(std::max(std::max(h.x1 - b.x, b.x - h.x2 - 1), 0.f), std::max(std::max(h.z1 - b.z, b.z - h.z2 - 1), 0.f)) < alcanza) {
			estorban.push_back(h);
		}
	}
	for (float u = -b.largo - 0.4f; u <= b.largo + 0.41f; u += 0.4f) {
		for (float v = -b.ancho - 0.35f; v <= b.ancho + 0.36f; v += 0.35f) {
			const float w = v + b.comba * sinf(u * b.onda), x = b.x + u * b.dx - w * b.dz, z = b.z + u * b.dz + w * b.dx;
			if (x < 1 || z < 1 || x >= LADO - 1 || z >= LADO - 1) {
				return false;
			}
			const int i = (int)z * LADO + (int)x;
			if (clase[i] != LLANO || mar[i] > -1.3f || escalon[i] > -1.6f || !arboles[i].empty()) {
				return false;
			}
			for (const Huella &h : estorban) {
				if (caja(x, z, h.x1, h.x2 + 1, h.z1, h.z2 + 1) < (h.clase == TIRADO || h.clase == YACIMIENTO ? 0.4f : 0.7f)) {
					return false;
				}
			}
		}
	}
	return true;
}

void Relieve::marcar_besana(const Besana &b) {
	for (float u = -b.largo - 0.5f; u <= b.largo + 0.51f; u += 0.5f) {
		for (float v = -b.ancho - 0.5f; v <= b.ancho + 0.51f; v += 0.5f) {
			const float w = v + b.comba * sinf(u * b.onda), x = b.x + u * b.dx - w * b.dz, z = b.z + u * b.dz + w * b.dx;
			marcar((int)x, (int)z, (int)x, (int)z, 1);
		}
	}
}

void Relieve::arar() {
	std::map<std::array<int, 4>, std::vector<Besana>> quedan;
	for (const Huella &h : huellas) {
		if (h.clase != PUEBLO && h.clase != DE_YESO) {
			continue;
		}
		const std::array<int, 4> cual = { h.x1, h.z1, h.x2, h.z2 };
		std::vector<Besana> &tiras = quedan[cual];
		std::vector<Huella> estorban;
		for (const std::vector<Huella> *lista : { &huellas, &sitios }) {
			for (const Huella &o : *lista) {
				if (std::max(o.x1 - h.x2, h.x1 - o.x2) < 14 && std::max(o.z1 - h.z2, h.z1 - o.z2) < 14) {
					estorban.push_back(o);
				}
			}
		}
		auto ya = campos.find(cual);
		if (ya != campos.end()) {
			for (const Besana &b : ya->second) {
				if (se_puede_arar(b, estorban)) {
					tiras.push_back(b);
				} else {
					marcar_besana(b);
				}
			}
			if (!ya->second.empty() || !otro_terreno) {
				continue;
			}
		}
		Azar azar(h.x1, h.z1, 77);
		const float cx = (h.x1 + h.x2 + 1) * 0.5f, cz = (h.z1 + h.z2 + 1) * 0.5f, medio = (h.x2 - h.x1 + 1) * 0.5f;
		for (int intento = 0; intento < 40; intento++) {
			const int lado = azar.entero() % 4, cuantas = 2 + azar.entero() % 2, primero = azar.entero() % 3;
			const bool de_punta = azar.uno() < 0.45f;
			const float ancho = azar.entre(0.80f, 1.02f), largo = azar.entre(2.4f, 3.6f), corre = azar.entre(-2.6f, 2.6f), tuerce = azar.entre(-0.22f, 0.22f), comba = azar.entre(0.10f, 0.24f);
			const float ox = VECINOS[lado][0], oz = VECINOS[lado][1], hondo = de_punta ? largo : ancho * cuantas;
			const float mx = cx + ox * (medio + azar.entre(1.3f, 2.4f) + hondo) - oz * corre, mz = cz + oz * (medio + 1.6f + hondo) + ox * corre;
			const float ex = de_punta ? ox : -oz, ez = de_punta ? oz : ox, co = cosf(tuerce), se = sinf(tuerce);
			std::vector<Besana> nuevas;
			bool entran = true;
			for (int i = 0; i < cuantas && entran; i++) {
				Besana b;
				b.dx = ex * co - ez * se;
				b.dz = ex * se + ez * co;
				const float v = (i * 2 - cuantas + 1) * (ancho + 0.06f);
				b.x = mx - v * b.dz;
				b.z = mz + v * b.dx;
				b.largo = largo * azar.entre(0.82f, 1.f);
				b.ancho = ancho - 0.05f;
				b.comba = comba;
				b.onda = 2.6f / largo;
				b.cultivo = (primero + i) % 3;
				entran = se_puede_arar(b, estorban);
				for (float u = -largo; u <= largo && entran; u += 0.5f) {
					const int x = int(b.x + u * b.dx), z = int(b.z + u * b.dz);
					entran = adentro(x, z) && (forma_antes[z * LADO + x] & 7);
				}
				for (const Senda &s : sendas) {
					for (size_t k = 0; k < s.x.size() && entran; k++) {
						float a, c;
						b.lugar(s.x[k], s.z[k], a, c);
						entran = fabsf(a) > b.largo + 0.5f || fabsf(c) > b.ancho + 0.5f;
					}
				}
				for (const auto &otro : quedan) {
					for (const Besana &o : otro.second) {
						entran = entran && hypotf(o.x - b.x, o.z - b.z) > 4.5f;
					}
				}
				nuevas.push_back(b);
			}
			if (entran) {
				for (const Besana &b : nuevas) {
					tiras.push_back(b);
					marcar_besana(b);
				}
				break;
			}
		}
	}
	for (const auto &antes : campos) {
		if (!quedan.count(antes.first)) {
			for (const Besana &b : antes.second) {
				marcar_besana(b);
			}
		}
	}
	campos.swap(quedan);
}

// De cada pueblo salen además senderos de a pie: uno a su campo y otro al agua más cercana, que es adonde se va todos los días
bool Relieve::sendero(float x, float z, float hasta_x, float hasta_z, const Huella &de, Senda &s) const {
	const Ruido &ruido = Ruido::tabla();
	const float largo = hypotf(hasta_x - x, hasta_z - z);
	const int pasos = std::max(int(largo / 0.4f), 2);
	for (int i = 0; i <= pasos; i++) {
		const float f = float(i) / pasos, a = mezclar(x, hasta_x, f), b = mezclar(z, hasta_z, f), libre = 0.9f * sinf(f * 3.1416f);
		const float px = a + libre * ruido(a, b, 13, 104), pz = b + libre * ruido(a, b, 13, 105);
		if (!adentro((int)px, (int)pz)) {
			return false;
		}
		const int c = (int)pz * LADO + (int)px;
		s.x.push_back(px);
		s.z.push_back(pz);
		if (clase[c] == AGUA && i > pasos / 2) {
			break;
		}
		float ax, az;
		if (clase[c] != LLANO || !arboles[c].empty() || al_arbol(px, pz, ax, az) < 0.7f) {
			return false;
		}
		for (const Huella &h : huellas) {
			if (!(h == de) && caja(px, pz, h.x1, h.x2 + 1, h.z1, h.z2 + 1) < 0.2f) {
				return false;
			}
		}
		for (const Huella &h : sitios) {
			if (caja(px, pz, h.x1, h.x2 + 1, h.z1, h.z2 + 1) < 0.2f) {
				return false;
			}
		}
	}
	s.uso = 0.85f;
	s.a_pie = true;
	a_la_reja(s.x);
	a_la_reja(s.z);
	s.caja();
	return true;
}

void Relieve::trazar_senderos() {
	std::vector<Senda> nuevos;
	for (const Huella &h : huellas) {
		if (h.clase != PUEBLO && h.clase != DE_YESO) {
			continue;
		}
		const float cx = (h.x1 + h.x2 + 1) * 0.5f, cz = (h.z1 + h.z2 + 1) * 0.5f;
		const auto tiras = campos.find({ h.x1, h.z1, h.x2, h.z2 });
		if (tiras != campos.end() && !tiras->second.empty()) {
			float x = 0, z = 0, cerca = 1e9f;
			for (const Besana &b : tiras->second) {		// a la punta o al costado que quede más a mano
				for (const auto &p : { std::array<float, 2>{ b.x + b.dx * b.largo, b.z + b.dz * b.largo }, { b.x - b.dx * b.largo, b.z - b.dz * b.largo }, { b.x - b.dz * b.ancho, b.z + b.dx * b.ancho }, { b.x + b.dz * b.ancho, b.z - b.dx * b.ancho } }) {
					const float d = hypotf(p[0] - cx, p[1] - cz);
					if (d < cerca) {
						cerca = d;
						x = p[0];
						z = p[1];
					}
				}
			}
			Senda s;
			if (sendero(cx, cz, x, z, h, s)) {
				nuevos.push_back(s);
			}
		}
		const int R = 11;
		std::vector<std::array<int, 3>> agua;
		for (int z = std::max(h.z1 - R, 0); z <= std::min(h.z2 + R, LADO - 1); z++) {
			for (int x = std::max(h.x1 - R, 0); x <= std::min(h.x2 + R, LADO - 1); x++) {
				if (clase[z * LADO + x] == AGUA && (forma_antes[z * LADO + x] & 7)) {
					agua.push_back({ int(4 * ((x + 0.5f - cx) * (x + 0.5f - cx) + (z + 0.5f - cz) * (z + 0.5f - cz))), x, z });
				}
			}
		}
		std::sort(agua.begin(), agua.end());
		for (size_t i = 0; i < agua.size() && i < 24; i += 3) {
			Senda s;
			if (agua[i][0] > 4 * 7 && sendero(cx, cz, agua[i][1] + 0.5f, agua[i][2] + 0.5f, h, s)) {
				nuevos.push_back(s);
				break;
			}
		}
	}
	marcar_sendas(senderos, nuevos);
	marcar_sendas(nuevos, senderos);
	senderos.swap(nuevos);
}

// ------------------------------------------------------------------ lo que va con la partida guardada

PackedByteArray Relieve::memoria() const {
	std::vector<uint8_t> b;
	auto poner = [&](auto v) {
		const uint8_t *p = (const uint8_t *)&v;
		b.insert(b.end(), p, p + sizeof(v));
	};
	auto poner_senda = [&](const Senda &s) {
		poner(s.uso);
		poner((uint8_t)s.a_pie);
		poner((uint16_t)s.x.size());
		for (const std::vector<float> *v : { &s.x, &s.z }) {
			uint16_t antes = 0;
			for (float f : *v) {
				const uint16_t n = (uint16_t)(f * REJA);
				poner((uint16_t)(n - antes));		// de a diferencias: se comprimen mejor
				antes = n;
			}
		}
	};
	for (const std::vector<Huella> *lista : { &huellas, &sitios }) {
		poner((uint16_t)lista->size());
		for (const Huella &h : *lista) {
			for (int v : { h.x1, h.z1, h.x2, h.z2, h.clase }) {
				poner((int16_t)v);
			}
			poner(h.nivel);
		}
	}
	poner((uint16_t)caminos.size());
	for (const auto &c : caminos) {
		for (int v : c.first) {
			poner((int16_t)v);
		}
		poner_senda(c.second);
	}
	poner((uint16_t)senderos.size());
	for (const Senda &s : senderos) {
		poner_senda(s);
	}
	poner((uint16_t)campos.size());
	for (const auto &c : campos) {
		for (int v : c.first) {
			poner((int16_t)v);
		}
		poner((uint16_t)c.second.size());
		for (const Besana &t : c.second) {
			for (float v : { t.x, t.z, t.dx, t.dz, t.largo, t.ancho, t.comba, t.onda }) {
				poner(v);
			}
			poner((uint8_t)t.cultivo);
		}
	}
	PackedByteArray r;
	r.resize(b.size());
	memcpy(r.ptrw(), b.data(), b.size());
	return r;
}

bool Relieve::recordar(const PackedByteArray &memoria) {
	ERR_FAIL_COND_V(!vacio, false);
	const uint8_t *p = memoria.ptr(), *fin = p + memoria.size();
	bool bien = true;
	auto leer = [&](auto &v) {
		bien = bien && size_t(fin - p) >= sizeof(v);
		if (bien) {
			memcpy(&v, p, sizeof(v));
			p += sizeof(v);
		}
	};
	auto entero = [&]() { int16_t v = 0; leer(v); return (int)v; };
	auto cuantos = [&]() { uint16_t v = 0; leer(v); return (int)v; };
	auto sin_dudas = [&](float v) { bien = bien && std::isfinite(v); };
	auto leer_senda = [&]() {
		Senda s;
		uint8_t a_pie = 0;
		leer(s.uso);
		leer(a_pie);
		sin_dudas(s.uso);
		s.a_pie = a_pie;
		const int n = cuantos();
		for (std::vector<float> *v : { &s.x, &s.z }) {
			uint16_t va = 0;
			for (int i = 0; i < n && bien; i++) {
				va += (uint16_t)cuantos();
				v->push_back(va / REJA);
				bien = bien && v->back() <= LADO;
			}
		}
		bien = bien && (s.uso <= 0 || n > 1);
		s.caja();
		return s;
	};
	std::vector<Huella> listas[2];
	std::map<std::array<int, 8>, Senda> otros_caminos;
	std::vector<Senda> otros_senderos;
	std::map<std::array<int, 4>, std::vector<Besana>> otros_campos;
	for (std::vector<Huella> &lista : listas) {
		for (int n = cuantos(); n > 0 && bien; n--) {
			Huella h;
			for (int *v : { &h.x1, &h.z1, &h.x2, &h.z2, &h.clase }) {
				*v = entero();
			}
			leer(h.nivel);
			sin_dudas(h.nivel);
			lista.push_back(h);
		}
	}
	for (int n = cuantos(); n > 0 && bien; n--) {
		std::array<int, 8> cual;
		for (int &v : cual) {
			v = entero();
		}
		otros_caminos[cual] = leer_senda();
	}
	for (int n = cuantos(); n > 0 && bien; n--) {
		otros_senderos.push_back(leer_senda());
	}
	for (int n = cuantos(); n > 0 && bien; n--) {
		std::array<int, 4> cual;
		for (int &v : cual) {
			v = entero();
		}
		std::vector<Besana> &tiras = otros_campos[cual];
		for (int k = cuantos(); k > 0 && bien; k--) {
			Besana t;
			for (float *v : { &t.x, &t.z, &t.dx, &t.dz, &t.largo, &t.ancho, &t.comba, &t.onda }) {
				leer(*v);
				sin_dudas(*v);
			}
			uint8_t cultivo = 0;
			leer(cultivo);
			t.cultivo = cultivo % 3;
			tiras.push_back(t);
		}
	}
	if (!bien || p != fin) {
		return false;
	}
	huellas.swap(listas[0]);
	sitios.swap(listas[1]);
	if (con_caminos) {
		caminos.swap(otros_caminos);
		senderos.swap(otros_senderos);
	}
	if (con_tiras) {
		campos.swap(otros_campos);
	}
	sendas = caminos_en_orden();
	recordado = true;
	return true;
}

// Los que se ven, como los deja trazar_sendas(): por orden de lo que unen
std::vector<Relieve::Senda> Relieve::caminos_en_orden() const {
	std::vector<Senda> r;
	for (size_t i = 0; i < huellas.size(); i++) {
		for (size_t j = i + 1; j < huellas.size(); j++) {
			const Huella &a = huellas[i], &b = huellas[j];
			const auto it = caminos.find({ a.x1, a.z1, a.x2, a.z2, b.x1, b.z1, b.x2, b.z2 });
			if (it != caminos.end() && it->second.uso > 0) {
				r.push_back(it->second);
			}
		}
	}
	return r;
}

std::vector<const Relieve::Besana *> Relieve::besanas_cerca(float x1, float z1, float x2, float z2) const {
	std::vector<const Besana *> r;
	for (const auto &c : campos) {
		for (const Besana &b : c.second) {
			const float m = b.largo + b.ancho + 0.6f;
			if (b.x - m < x2 && b.x + m > x1 && b.z - m < z2 && b.z + m > z1) {
				r.push_back(&b);
			}
		}
	}
	return r;
}

void Relieve::poner_arboles(const PackedFloat32Array &lista) {
	causa = UN_ARBOL;
	// cada árbol tiene siempre el mismo renglón: se rehacen sólo los casilleros de los que cambiaron, y no los 40.000
	std::vector<uint8_t> toca(LADO * LADO);
	std::vector<int> cuales;
	auto tocar = [&](const float *a) {
		if (a[2] > 0 && adentro((int)a[0], (int)a[1]) && !toca[(int)a[1] * LADO + (int)a[0]]) {
			toca[(int)a[1] * LADO + (int)a[0]] = 1;
			cuales.push_back((int)a[1] * LADO + (int)a[0]);
		}
	};
	const float *es = lista.ptr(), *era = lista_antes.data();
	const int son = lista.size() / 3, eran_ = lista_antes.size() / 3;
	for (int i = 0; i < std::max(son, eran_); i++) {
		if (i >= son || i >= eran_ || memcmp(es + i * 3, era + i * 3, 3 * sizeof(float))) {
			if (i < son) {
				tocar(es + i * 3);
			}
			if (i < eran_) {
				tocar(era + i * 3);
			}
		}
	}
	if (cuales.empty()) {
		return;
	}
	std::map<int, std::vector<Arbol>> nuevos;
	for (int i = 0; i < son; i++) {
		const Arbol a = { es[i * 3], es[i * 3 + 1], es[i * 3 + 2] };
		if (a.radio > 0 && adentro((int)a.x, (int)a.z) && toca[(int)a.z * LADO + (int)a.x]) {
			nuevos[(int)a.z * LADO + (int)a.x].push_back(a);
		}
	}
	std::sort(cuales.begin(), cuales.end());
	for (int i : cuales) {
		std::vector<Arbol> &a = arboles[i], &b = nuevos[i];
		if (a.size() != b.size() || (!a.empty() && memcmp(a.data(), b.data(), a.size() * sizeof(Arbol)))) {
			marcar(i % LADO - 2, i / LADO - 2, i % LADO + 2, i / LADO + 2, 1);
			a.swap(b);
		}
	}
	lista_antes.assign(es, es + son * 3);
}

// ------------------------------------------------------------------ leer

float Relieve::campo(const std::vector<float> &v, float x, float z) const {
	float cx = floorf(x), cz = floorf(z), fx = x - cx - 0.5f, fz = z - cz - 0.5f;
	const float wx[3] = { 0.5f * (0.5f - fx) * (0.5f - fx), 0.75f - fx * fx, 0.5f * (0.5f + fx) * (0.5f + fx) };
	const float wz[3] = { 0.5f * (0.5f - fz) * (0.5f - fz), 0.75f - fz * fz, 0.5f * (0.5f + fz) * (0.5f + fz) };
	float s = 0;
	for (int b = 0; b < 3; b++) {
		for (int a = 0; a < 3; a++) {
			int i = std::clamp((int)cx + a - 1, 0, LADO - 1), j = std::clamp((int)cz + b - 1, 0, LADO - 1);
			s += v[j * LADO + i] * wx[a] * wz[b];
		}
	}
	return s;
}

float Relieve::muestra(const std::vector<float> &v, float x, float z) const {
	float u = tope(x * POR_CELDA - 0.5f, 0.f, N - 1.001f), w = tope(z * POR_CELDA - 0.5f, 0.f, N - 1.001f);
	int i = (int)u, j = (int)w;
	const float *p = &v[j * N + i];
	return mezclar(mezclar(p[0], p[1], u - i), mezclar(p[N], p[N + 1], u - i), w - j);
}

float Relieve::altura(float x, float z) const {
	return muestra(alto, x + LADO / 2, z + LADO / 2);
}

Vector3 Relieve::normal(float x, float z) const {
	const float d = 0.2f;
	return Vector3(altura(x - d, z) - altura(x + d, z), 2 * d, altura(x, z - d) - altura(x, z + d)).normalized();
}

float Relieve::dato(int cual, float x, float z) const {
	return muestra(cual == LINDE ? linde : cual == MAR ? costa : rampa, x + LADO / 2, z + LADO / 2);
}

PackedByteArray Relieve::textura(int cual, int x, int z, int ancho, int filas) const {
	PackedByteArray r;
	ERR_FAIL_COND_V(x < 0 || z < 0 || ancho < 1 || filas < 1 || x + ancho > N || z + filas > N, r);
	int bytes = cual == ALTURAS ? 8 : 4;
	const uint8_t *de = cual == ALTURAS ? (const uint8_t *)tex_alturas.data() : cual == MASCARAS ? tex_mascaras.data() : tex_zonas.data();
	r.resize(int64_t(ancho) * filas * bytes);
	for (int f = 0; f < filas; f++) {
		memcpy(r.ptrw() + int64_t(f) * ancho * bytes, de + (int64_t(z + f) * N + x) * bytes, ancho * bytes);
	}
	return r;
}

bool Relieve::conocido(const Rect2i &h) const {
	const Rect2i q = h.intersection(Rect2i(0, 0, LADO, LADO));
	for (int i = 0; i < q.size.x * q.size.y && !vacio; i++) {
		if (forma_antes[(q.position.y + i / q.size.x) * LADO + q.position.x + i % q.size.x] & 7) {
			return true;
		}
	}
	return false;
}

PackedByteArray Relieve::entre_dos(int cual, const PackedByteArray &a, const PackedByteArray &b, float cuanto) {
	ERR_FAIL_COND_V(a.size() != b.size(), b);
	const float t = tope(cuanto, 0, 1);
	if (t == 0 || t == 1) {
		return t == 0 ? a : b;
	}
	PackedByteArray r;
	r.resize(b.size());
	if (cual == ALTURAS) {
		const uint16_t *pa = (const uint16_t *)a.ptr(), *pb = (const uint16_t *)b.ptr();
		uint16_t *pr = (uint16_t *)r.ptrw();
		for (int64_t i = 0; i < r.size() / 2; i++) {
			pr[i] = pa[i] == pb[i] ? pb[i] : a_media(de_media(pa[i]) * (1 - t) + de_media(pb[i]) * t);		// casi todo el sector queda igual
		}
	} else {
		const uint8_t *pa = a.ptr(), *pb = b.ptr();
		uint8_t *pr = r.ptrw();
		const int k = int(t * 256 + 0.5f);
		for (int64_t i = 0; i < r.size(); i++) {
			pr[i] = uint8_t((pa[i] * (256 - k) + pb[i] * k + 128) >> 8);
		}
	}
	return r;
}

static const int FILA = 16;			// los números de una planta o de una piedra: 12 de la transformación, por renglones, y 4 suyos

Array Relieve::emparejar(const PackedFloat32Array &de, const PackedFloat32Array &a) {
	const int nd = de.size() / FILA, na = a.size() / FILA;
	const float *pd = de.ptr(), *pa = a.ptr();
	// la misma es la que está en el mismo lugar: la altura puede haber cambiado, y el tamaño
	std::map<std::pair<float, float>, int> donde;
	for (int i = 0; i < nd; i++) {
		donde[{ pd[i * FILA + 3], pd[i * FILA + 11] }] = i;
	}
	std::vector<float> x, y;
	auto sumar = [](std::vector<float> &v, const float *fila, bool entera) {
		const size_t k = v.size();
		v.insert(v.end(), fila, fila + FILA);
		for (int i = 0; i < 12 && !entera; i++) {
			if (i % 4 != 3) {
				v[k + i] *= 0.001f;		// y no 0: hojas.gdshader divide por el tamaño
			}
		}
	};
	std::vector<uint8_t> sigue(nd);
	for (int i = 0; i < na; i++) {		// primero las que quedan, en su orden: al terminar alcanza con mostrar esas
		const float *fila = pa + i * FILA;
		const auto it = donde.find({ fila[3], fila[11] });
		const bool estaba = it != donde.end() && !sigue[it->second];
		if (estaba) {
			sigue[it->second] = 1;
		}
		sumar(x, estaba ? pd + it->second * FILA : fila, estaba);
		sumar(y, fila, true);
	}
	for (int i = 0; i < nd; i++) {
		if (!sigue[i]) {
			sumar(x, pd + i * FILA, true);
			sumar(y, pd + i * FILA, false);
		}
	}
	Array r;
	for (const std::vector<float> *v : { &x, &y }) {
		PackedFloat32Array p;
		p.resize(v->size());
		memcpy(p.ptrw(), v->data(), v->size() * 4);
		r.push_back(p);
	}
	return r;
}

PackedFloat32Array Relieve::mezclar_filas(const PackedFloat32Array &de, const PackedFloat32Array &a, float cuanto) {
	ERR_FAIL_COND_V(de.size() != a.size(), a);
	PackedFloat32Array r;
	r.resize(a.size());
	const float *pd = de.ptr(), *pa = a.ptr(), t = tope(cuanto, 0, 1);
	float *pr = r.ptrw();
	for (int64_t i = 0; i < r.size(); i++) {
		pr[i] = pd[i] + (pa[i] - pd[i]) * t;
	}
	return r;
}

PackedByteArray Relieve::celdas() const {
	PackedByteArray r;
	r.resize(clase.size());
	memcpy(r.ptrw(), clase.data(), clase.size());
	return r;
}

PackedInt32Array Relieve::rampas() const {
	PackedInt32Array r;
	for (const Rampa &p : lista_rampas) {
		r.push_back((int)p.x);
		r.push_back((int)p.z);
		r.push_back(p.dx);
		r.push_back(p.dz);
	}
	return r;
}

float Relieve::a_huella(float x, float z, const std::vector<const Huella *> &cuales) const {
	float d = 9;
	for (const Huella *h : cuales) {
		d = std::min(d, caja(x, z, h->x1, h->x2 + 1, h->z1, h->z2 + 1));
	}
	return d;
}

// El suelo de una ciudad en un punto. pisado: cuánta tierra hay a la vista. Contra las paredes, toda; en los huecos, a manchones, con pasto ralo; y para
// afuera se pierde en dos casilleros largos. andado: por dónde se pasa siempre, que es más claro y más seco: la calle que queda a mitad de camino entre dos
// construcciones, las veredas entre las casas de un pueblo, y los caminos que ya había de puerta a puerta ("senda", de 0 a 1), que acá se perdían en el barro.
// Todo sale de lo que hay a menos de 3 casilleros: es lo que marcar() manda a rehacer alrededor de algo nuevo
void Relieve::pisar(float x, float z, const std::vector<const Huella *> &cerca, float senda, float &pisado, float &andado) const {
	const Ruido &ruido = Ruido::tabla();
	const float ancho = ruido(x, z, 15, 153), medio = ruido(x, z, 40, 155), fino = ruido(x, z, 58, 154);
	const float a = x + 0.55f * ruido(x, z, 22, 151), b = z + 0.55f * ruido(x, z, 22, 152);
	float d1 = 9, d2 = 9;		// a la más cercana, y a la que le sigue
	bool pueblo = false;
	for (const Huella *h : cerca) {
		const float d = caja(a, b, h->x1, h->x2 + 1, h->z1, h->z2 + 1);
		if (d < d1) {
			d2 = d1;
			d1 = d;
			pueblo = h->clase == PUEBLO;
		} else if (d < d2) {
			d2 = d;
		}
	}
	const float hasta = suave(2.9f, 2.2f, d1);
	const float calle = suave(0.40f, 0.10f, (d2 - d1) * 0.5f + 0.34f * medio) * suave(1.6f, 0.9f, d1);
	const float vereda = pueblo ? suave(0.20f, 0.05f, fabsf(ruido(x, z, 24, 156))) * suave(0.5f, -0.2f, d1) : 0;
	andado = std::max(std::max(calle, vereda), senda * suave(2.6f, 1.2f, d1)) * hasta;
	const float pared = suave(0.46f, -0.10f, d1 + 0.40f * ancho + 0.45f * medio + 0.25f * fino) * tope(0.46f + 1.25f * medio + 0.5f * fino, 0.10f, 0.92f);
	const float ralo = suave(2.5f, 0.1f, d1 + 0.9f * ancho + 0.5f * medio) * tope(0.27f + 1.05f * medio + 0.45f * fino, 0.f, 0.75f);
	const float adentro_ = pueblo ? tope(0.85f + 0.6f * medio, 0.45f, 1) : 1;		// entre las casas también hay verde
	pisado = std::max(std::max(pared * adentro_, ralo), 0.94f * andado) * hasta;
}

// En el nevado, la nieve que el viento arrima al pie de un edificio, de 0 a 1: tapa la tierra pisada y hace un lomo. De a tramos, y nunca por donde se pasa.
// En un pueblo no: sus casas no llenan la huella, y la de ellas la pone nevar(), en edificio.gdshaderinc
float Relieve::arrimada(float x, float z, const std::vector<const Huella *> &cerca, float andado) const {
	float d = 9;
	bool pueblo = false;
	for (const Huella *h : cerca) {
		const float e = caja(x, z, h->x1, h->x2 + 1, h->z1, h->z2 + 1);
		if (e < d) {
			d = e;
			pueblo = h->clase == PUEBLO || h->clase == DE_YESO;
		}
	}
	if (pueblo || d > 1.2f) {
		return 0;
	}
	const Ruido &ruido = Ruido::tabla();
	const float tramo = ruido(x, z, 26, 157), medio = ruido(x, z, 40, 155), fino = ruido(x, z, 58, 154);
	return suave(0.62f, 0.20f, d - 0.36f * tramo - 0.12f * medio + 0.10f * fino) * suave(-0.60f, -0.15f, tramo + 0.4f * medio) * (1 - suave(0.15f, 0.55f, andado));
}

std::vector<const Relieve::Huella *> Relieve::huellas_cerca(float x1, float z1, float x2, float z2, float m) const {
	std::vector<const Huella *> r;
	for (const Huella &h : huellas) {
		if (h.x1 - m < x2 && h.x2 + 1 + m > x1 && h.z1 - m < z2 && h.z2 + 1 + m > z1) {
			r.push_back(&h);
		}
	}
	return r;
}

std::vector<const Relieve::Rampa *> Relieve::rampas_cerca(float x1, float z1, float x2, float z2, float m) const {
	std::vector<const Rampa *> r;
	for (const Rampa &p : lista_rampas) {
		if (p.x - m < x2 && p.x + m > x1 && p.z - m < z2 && p.z + m > z1) {
			r.push_back(&p);
		}
	}
	return r;
}

// ------------------------------------------------------------------ alturas
//
// Las cuentas son las de arte/terreno/mundo.py, con sus mismos números. Cambia de dónde salen "mar", "linde" y las
// huellas, y que ningún adorno puede cambiar lo que pasa en el centro de un casillero.

void Relieve::hacer_alturas(int cx, int cz) {
	const Ruido &ruido = Ruido::tabla();
	float c_loma[3][3], c_mar[3][3], c_escalon[3][3];
	for (int b = 0; b < 3; b++) {
		for (int a = 0; a < 3; a++) {
			int i = std::clamp(cz + b - 1, 0, LADO - 1) * LADO + std::clamp(cx + a - 1, 0, LADO - 1);
			c_loma[b][a] = loma[i];
			c_mar[b][a] = mar[i];
			c_escalon[b][a] = escalon[i];
		}
	}
	const auto cerca = huellas_cerca(cx, cz, cx + 1, cz + 1, 2.4f);
	const auto pasos = rampas_cerca(cx, cz, cx + 1, cz + 1, 3.5f);
	const bool hay_meseta = c_escalon[1][1] > -2.9f || !pasos.empty();
	const bool hay_mar = c_mar[1][1] > -4.f;

	for (int j = 0; j < POR_CELDA; j++) {
		for (int i = 0; i < POR_CELDA; i++) {
			const float x = cx + (i + 0.5f) / POR_CELDA, z = cz + (j + 0.5f) / POR_CELDA;
			float l = 0, m = 0, e = 0;
			for (int b = 0; b < 3; b++) {
				for (int a = 0; a < 3; a++) {
					float w = peso[i][a] * peso[j][b];
					l += c_loma[b][a] * w;
					m += c_mar[b][a] * w;
					e += c_escalon[b][a] * w;
				}
			}
			const float centro = suave(0.46f, 0.20f, hypotf(x - cx - 0.5f, z - cz - 0.5f));

			// el llano, aplanado donde hay algo construido
			float plano = 0, nivel = 0, pesos = 0, dh = 9;
			for (const Huella *h : cerca) {
				float d = caja(x, z, h->x1, h->x2 + 1, h->z1, h->z2 + 1), p = suave(2.3f, 0.85f, d);
				if (p > 0) {
					float w = std::max(d, 0.f) + 0.03f;
					w = p / (w * w * w);
					nivel += w * h->nivel;
					pesos += w;
					plano = std::max(plano, p);
				}
				dh = std::min(dh, d);
			}
			nivel = pesos > 0 ? nivel / pesos : 0;
			float base = std::max(l + 0.10f * ruido(x, z, 6, 11) + 0.05f * ruido(x, z, 24, 12), 0.04f);
			base = mezclar(base, nivel, plano);

			// la costa serpentea, pero sin pasar por el centro de ningún casillero
			float h = base;
			if (hay_mar) {
				const float de_mar = campo(abierto, x, z), libre = (1 - plano * 0.7f) * suave(3.f, 0.5f, fabsf(m));
				// las curvas grandes ya vienen de suavizar_costa(). En el mar la ondulación es chica y no llega a ningún centro: donde llegaba, el centro la
				// frenaba, y quedaba un arco igual por cada casillero
				m += libre * mezclar((1 - centro) * (0.62f * ruido(x, z, 21, 21) + 0.27f * ruido(x, z, 62, 24)),
						0.17f * ruido(x, z, 19, 21) + 0.08f * ruido(x, z, 52, 25) + 0.03f * ruido(x, z, 130, 24), de_mar);
				// un casillero suelto, rodeado de lo otro, también se tiene que ver. Sólo manda en su medio: si mandara hasta el borde, la
				// costa seguiría los costados de los casilleros, en escalones
				m = mezclar(m, clase[cz * LADO + cx] != AGUA ? std::min(m, -0.20f) : std::max(m, 0.20f), centro);
				const float playa = 1.15f + 0.45f * ruido(x, z, 10, 22) + 0.60f * de_mar;
				if (m < 0) {
					h = mezclar(NIVEL_AGUA, base, suave(0, 1.25f, -m / playa));
					h = mezclar(h, nivel, std::max(suave(0.30f, 0, dh), suave(0.8f, 0, dh) * suave(0, -0.4f, m)));
				} else {
					h = NIVEL_AGUA - 0.26f * m - mezclar(0.44f, 0.12f, de_mar) * suave(0, 0.70f, m) - 0.9f * suave(0.8f, 7, m) + 0.10f * ruido(x, z, 20, 23) * suave(0.3f, 2, m);
				}
			}

			float borde = 0.17f - e, en_rampa = 0, labios = 0, sin_muesca = 9;
			if (hay_meseta) {
				// la línea del borde va entre 0,05 y 0,65 casilleros afuera de la meseta y muerde una muesca en cada rampa
				const float recto = 0.5f - e;
				const bool pisable = clase[cz * LADO + cx] != COLINA;
				borde += tope(0.62f * ruido(x, z, 24, 31) + 0.16f * ruido(x, z, 70, 32), -0.26f, 0.30f) * (pisable ? 1 - centro : 1);
				if (clase[cz * LADO + cx] == MESETA) {
					borde = mezclar(borde, std::min(borde, -0.15f), centro);		// también si mide un solo casillero de ancho
				}
				sin_muesca = borde;
				float cedido = 1 - plano;
				for (const Rampa *r : pasos) {
					float s, t;
					r->lugar(x, z, s, t);
					float lado = suave(2.6f, 1.2f, t) * suave(2.4f, 1.4f, fabsf(s));
					borde = mezclar(borde, recto - 0.30f, lado * 0.6f);
					borde = std::max(borde, std::min(0.72f - t + 0.05f * ruido(x, z, 60, 36), (s + 0.12f) * 0.9f));		// la muesca, sólo en el casillero de la rampa
					cedido *= suave(1.3f, 2.6f, hypotf(x - r->x, z - r->z));
				}
				// junto al mar el llano es bajo: la meseta igual tiene que quedar más alta que cualquier loma
				const float arriba = std::max(base, 0.35f) + ESCALON + (1 - plano) * 0.05f * ruido(x, z, 16, 33);
				cedido *= 0.50f * suave(-0.05f, 0.50f, ruido(x, z, 26, 37)) * suave(-0.45f, -0.05f, borde) * suave(0.5f, 0.25f, e);		// sólo en la franja: por arriba se camina
				const float llano = h;
				h = mezclar(llano, std::max(arriba - cedido, llano), 1 - suave(-0.01f, 0.13f, borde));
				h += 0.15f * suave(1.35f, 0.55f, borde) * suave(0.18f, 0.40f, borde) * (0.55f + 0.75f * ruido(x, z, 26, 34)) * (1 - plano) * suave(0.2f, -0.6f, m);
				for (const Rampa *r : pasos) {
					float s, t;
					r->lugar(x, z, s, t);
					if (s < -1.6f || s > 2.6f || t > 1.5f) {
						continue;
					}
					float perfil = suave(2.15f, -0.75f, s) * 0.75f + 0.25f * tope((2.15f - s) / 2.9f, 0, 1);
					float afuera = suave(0.45f, 0.95f, s);		// pasado el borde, la tierra se derrama contra la roca
					// si el costado de la rampa es también el borde de la meseta, no hay contra qué subir: ahí es un terraplén que baja
					const float adentro = 1 - suave(-0.15f, 0.02f, sin_muesca);
					float hasta = mezclar(mezclar(1.30f, 0.74f, suave(-0.35f, 0.12f, s)), 1.50f, afuera);
					hasta = mezclar(hasta, 1.45f, (1 - adentro) * suave(-0.05f, 0.30f, s));
					float w = (1 - suave(mezclar(0.60f, 0.50f, afuera), hasta, t)) * suave(-1.5f, -0.85f, s) * suave(2.6f, 2.0f, s);		// entera antes de que empiece la muesca
					const float paso = mezclar(llano, arriba, perfil);
					h = mezclar(h, paso, w);
					// los labios: la muesca de la roca es más ancha que el paso, y entre las dos quedaba una zanja. Ahí el suelo sale
					// del plano de la rampa y sube hasta la meseta, detrás de la roca. Arriba, donde el desnivel es chico, es un
					// talud tendido de tierra; recién en la boca es una pared con roca
					const float cima = mezclar(paso, std::max(arriba, llano), 1 - suave(-0.01f, 0.13f, sin_muesca));
					const float tendido = suave(0.40f, 0.10f, s), empieza = suave(-1.6f, -1.2f, s);
					const float costado = mezclar(paso, cima, suave(mezclar(0.59f, 0.46f, tendido), mezclar(0.72f, 0.92f, tendido), t));
					h = mezclar(h, std::max(h, costado), suave(0.82f, 0.74f, t) * suave(0.80f, 0.45f, s) * empieza * adentro);
					h = mezclar(h, costado, tendido * suave(1.10f, 0.95f, t) * empieza * adentro);
					labios = std::max(labios, suave(0.40f, 0.55f, t) * suave(1.05f, 0.85f, t) * suave(-1.5f, -1.0f, s) * suave(1.2f, 0.7f, s) * suave(0.4f, 0, sin_muesca));
					en_rampa = std::max(en_rampa, w);
				}
			}

			const int64_t k = int64_t(cz * POR_CELDA + j) * N + cx * POR_CELDA + i;
			alto[k] = h;
			linde[k] = borde;
			costa[k] = m;
			rampa[k] = en_rampa;
			labio[k] = a_byte(labios);
			macizo[k] = a_byte(1 - suave(-0.22f, -0.06f, sin_muesca));
		}
	}
}

// ------------------------------------------------------------------ lo que leen los sombreadores

void Relieve::hacer_mapas(int sector) {
	const Ruido &ruido = Ruido::tabla();
	const int M = SECTOR * POR_CELDA, x0 = sector % SECTORES * M, z0 = sector / SECTORES * M;
	// la altura media de alrededor: de ahí sale cuánta luz llega a una hondonada
	const int R = 10;
	float k[R + 1], suma = 0;
	for (int i = 0; i <= R; i++) {
		k[i] = expf(-0.5f * i * i / 25.f);
		suma += i ? 2 * k[i] : k[i];
	}
	std::vector<float> filas((M + 2 * R) * M), media(M * M);
	for (int j = -R; j < M + R; j++) {
		const float *p = &alto[int64_t(std::clamp(z0 + j, 0, N - 1)) * N];
		for (int i = 0; i < M; i++) {
			float s = 0;
			for (int d = -R; d <= R; d++) {
				s += p[std::clamp(x0 + i + d, 0, N - 1)] * k[abs(d)];
			}
			filas[(j + R) * M + i] = s / suma;
		}
	}
	for (int j = 0; j < M; j++) {
		for (int i = 0; i < M; i++) {
			float s = 0;
			for (int d = -R; d <= R; d++) {
				s += filas[(j + R + d) * M + i] * k[abs(d)];
			}
			media[j * M + i] = s / suma;
		}
	}

	const float cx1 = float(x0) / POR_CELDA, cz1 = float(z0) / POR_CELDA;
	const auto cerca = huellas_cerca(cx1, cz1, cx1 + SECTOR, cz1 + SECTOR, 6);
	std::vector<const Huella *> con_arena;
	for (const Huella *h : cerca) {
		if (h->clase == CON_ARENA) {
			con_arena.push_back(h);
		}
	}
	struct Tramo {
		float x, z, dx, dz, largo2, uso;
		bool a_pie;
	};
	std::vector<Tramo> tramos;		// los pedazos de camino que pueden tocar este sector
	for (size_t k = 0; k < sendas.size() + senderos.size(); k++) {
		const Senda &s = k < sendas.size() ? sendas[k] : senderos[k - sendas.size()];
		if (s.x1 - 2 > cx1 + SECTOR || s.x2 + 2 < cx1 || s.z1 - 2 > cz1 + SECTOR || s.z2 + 2 < cz1) {
			continue;
		}
		for (size_t i = 0; i + 1 < s.x.size(); i++) {
			if (std::max(s.x[i], s.x[i + 1]) > cx1 - 2 && std::min(s.x[i], s.x[i + 1]) < cx1 + SECTOR + 2 && std::max(s.z[i], s.z[i + 1]) > cz1 - 2
					&& std::min(s.z[i], s.z[i + 1]) < cz1 + SECTOR + 2) {
				const float dx = s.x[i + 1] - s.x[i], dz = s.z[i + 1] - s.z[i];
				tramos.push_back({ s.x[i], s.z[i], dx, dz, std::max(dx * dx + dz * dz, 1e-4f), s.uso, s.a_pie });
			}
		}
	}
	const auto pasos = rampas_cerca(cx1, cz1, cx1 + SECTOR, cz1 + SECTOR, 5);
	std::vector<Arbol> copas;
	for (int z = (int)cz1 - 2; z < (int)cz1 + SECTOR + 2; z++) {
		for (int x = (int)cx1 - 2; x < (int)cx1 + SECTOR + 2; x++) {
			if (adentro(x, z)) {
				copas.insert(copas.end(), arboles[z * LADO + x].begin(), arboles[z * LADO + x].end());
			}
		}
	}

	// Primero, con un margen: lo pisado, los caminos, los campos y cuánto creció el pasto. De ahí sale el "manto": el bulto que hacen el
	// pasto alto, las matas, los lomos arados y las huellas de carro. No mueve la malla, que es la que pisan las unidades: sólo se nota en la luz
	const int A = 3, L = M + 2 * A;
	struct Previo {
		float dh, pisado, andado, arrimo, ds, uso, surco, gastado, crecido, manto, campo, lomo;
		int cultivo;
	};
	std::vector<Previo> previo(L * L);
	// qué tramos de camino pasan cerca de cada casillero: mirarlos todos en cada muestra era lo más caro
	const int C = SECTOR + 2;
	std::vector<std::vector<const Tramo *>> por_celda(C * C);
	for (const Tramo &s : tramos) {
		const float CERCA = 1.4f;
		const int a1 = std::max(int(floorf(std::min(s.x, s.x + s.dx) - CERCA - cx1)) + 1, 0), a2 = std::min(int(floorf(std::max(s.x, s.x + s.dx) + CERCA - cx1)) + 1, C - 1);
		const int b1 = std::max(int(floorf(std::min(s.z, s.z + s.dz) - CERCA - cz1)) + 1, 0), b2 = std::min(int(floorf(std::max(s.z, s.z + s.dz) + CERCA - cz1)) + 1, C - 1);
		for (int b = b1; b <= b2; b++) {
			for (int a = a1; a <= a2; a++) {
				por_celda[b * C + a].push_back(&s);
			}
		}
	}
	const auto tiras = besanas_cerca(cx1 - 1, cz1 - 1, cx1 + SECTOR + 1, cz1 + SECTOR + 1);
	std::vector<std::array<float, 2>> vetas;
	for (const Huella &h : sitios) {
		if (h.clase == YACIMIENTO && h.x1 > cx1 - 4 && h.x1 < cx1 + SECTOR + 3 && h.z1 > cz1 - 4 && h.z1 < cz1 + SECTOR + 3) {
			vetas.push_back({ h.x1 + 0.5f, h.z1 + 0.5f });
		}
	}
	// entre edificios apretados casi no quedan charcos: ahí se anda por todos lados, y muchos juntos parecían manchas
	const float apretado = suave(2.f, 5.f, huellas_cerca(cx1, cz1, cx1 + SECTOR, cz1 + SECTOR, 3).size());
	for (int j = 0; j < L; j++) {
		for (int i = 0; i < L; i++) {
			const int px = std::clamp(x0 + i - A, 0, N - 1), pz = std::clamp(z0 + j - A, 0, N - 1);
			const int64_t c = int64_t(pz) * N + px;
			const float x = (px + 0.5f) / POR_CELDA, z = (pz + 0.5f) / POR_CELDA, b = linde[c], m = costa[c];
			Previo &v = previo[j * L + i];
			// alrededor de lo construido la tierra está pisada, y se pierde en el pasto de a poco, sin dibujar un cuadrado
			v.dh = 9;
			v.pisado = v.andado = v.arrimo = 0;
			if (!cerca.empty()) {
				v.dh = a_huella(x, z, cerca);
			}
			// donde asoma un mineral, la tierra está a la vista y no lo tapa el pasto alto
			float despejado = 1;
			for (const auto &a : vetas) {
				const float d = hypotf(a[0] - x, a[1] - z);
				if (d < 3) {
					v.pisado = std::max(v.pisado, suave(1.02f, 0.52f, d + 0.55f * ruido(x, z, 40, 153) + 0.30f * ruido(x, z, 96, 154)));
					despejado = std::min(despejado, suave(1.0f, 2.2f, d));
				}
			}
			// los caminos: dos surcos de carro con pasto ralo en el medio
			v.ds = 9;
			v.uso = 0;
			bool a_pie = false;
			const auto &aca = por_celda[std::clamp(int(floorf(z - cz1)) + 1, 0, C - 1) * C + std::clamp(int(floorf(x - cx1)) + 1, 0, C - 1)];
			if (!aca.empty()) {
				const float a = x + 0.16f * ruido(x, z, 34, 94), b = z + 0.16f * ruido(x, z, 34, 95);
				for (const Tramo *cual : aca) {
					const Tramo &s = *cual;
					const float k = tope(((a - s.x) * s.dx + (b - s.z) * s.dz) / s.largo2, 0, 1);
					const float d = hypotf(a - s.x - k * s.dx, b - s.z - k * s.dz);
					if (d < v.ds) {
						v.ds = d;
						v.uso = s.uso;
						a_pie = s.a_pie;
					}
				}
			}
			v.surco = v.uso * suave(0.17f, 0.04f, a_pie ? 0.8f * v.ds : fabsf(v.ds - 0.21f));
			v.gastado = v.ds < 1.4f ? v.uso * suave(a_pie ? 0.45f : 0.75f, 0.10f, v.ds + 0.18f * ruido(x, z, 70, 98)) : 0;

			if (v.dh < 3) {
				float pisado;
				pisar(x, z, cerca, v.uso * suave(0.55f, 0.12f, v.ds + 0.20f * ruido(x, z, 70, 98)), pisado, v.andado);
				if (con_nieve) {
					v.arrimo = arrimada(x, z, cerca, v.andado);
					pisado *= 1 - v.arrimo;
				}
				v.pisado = std::max(v.pisado, pisado);
			}

			v.campo = v.lomo = 0;
			v.cultivo = 0;
			for (const Besana *t : tiras) {
				float u, w;
				t->lugar(x, z, u, w);
				const float borde = 0.12f * ruido(x, z, 80, 101), e = suave(0.f, 0.16f, t->ancho - fabsf(w) + borde * 0.5f) * suave(0.f, 0.40f, t->largo - fabsf(u) + 2 * borde);
				if (e > v.campo) {
					v.campo = e;
					v.cultivo = t->cultivo;
					v.lomo = 0.5f + 0.5f * cosf(w * (6.2831853f / SURCOS));
				}
			}
			v.campo *= suave(0.35f, 0.8f, v.ds);

			const float meseta = suave(0.10f, -0.15f, b);
			// el prado: manchones grandes que nadie cortó, más dorados, y entre medio el pasto corto y verde donde comen los animales
			const float baldio = ruido.parejo(x, z, 9, 81) * 0.78f + ruido.parejo(x, z, 34, 82) * 0.22f;
			v.crecido = suave(0.42f, 0.86f, baldio) * suave(1.1f, 3.2f, v.dh) * suave(0.35f, 1.0f, v.ds) * (1 - 0.35f * meseta);
			if (m > -1.9f && m < -0.1f) {
				const float ribera = suave(1.9f, 0.8f, -m) * suave(0.10f, 0.45f, -m) * suave(0.35f, 0.60f, ruido.parejo(x, z, 18, 83));
				v.crecido = std::max(v.crecido, ribera * suave(0.4f, 1.6f, v.dh));
			}
			v.crecido *= despejado;
			for (const Rampa *p : pasos) {		// el pasto alto no tapa la boca de un paso
				float s, t;
				p->lugar(x, z, s, t);
				if (s > -1.6f && s < 5.2f && t < 1.3f) {
					v.crecido *= std::max(suave(0.6f, 1.2f, t), suave(4.f, 5.f, s));
				}
			}
			v.crecido = mezclar(v.crecido, v.cultivo == 1 ? 0.50f : 0.f, v.campo);
			const float libre = (1 - v.pisado) * suave(0.2f, 0.6f, v.ds) * suave(-0.25f, -0.9f, m) * (1 - v.campo);
			v.manto = 0.30f * v.crecido + (libre > 0 ? (0.055f + 0.05f * v.crecido) * ruido(x, z, 88, 84) * libre : 0) - 0.055f * v.surco
					+ v.campo * (v.cultivo == 1 ? 0.016f : v.cultivo == 0 ? 0.050f : 0.036f) * v.lomo + 0.16f * v.arrimo;
		}
	}

	for (int j = 0; j < M; j++) {
		for (int i = 0; i < M; i++) {
			const int px = x0 + i, pz = z0 + j;
			const int64_t c = int64_t(pz) * N + px;
			const float x = (px + 0.5f) / POR_CELDA, z = (pz + 0.5f) / POR_CELDA;
			const float h = alto[c], b = linde[c], m = costa[c], r = rampa[c];
			const Previo &v = previo[(j + A) * L + i + A];
			const float dh = v.dh, pisado = v.pisado, ds = v.ds, uso = v.uso, surco = v.surco, gastado = v.gastado, crecido = v.crecido;
			float gx = (alto[px < N - 1 ? c + 1 : c] - alto[px ? c - 1 : c]) * (POR_CELDA / 2.f);
			float gz = (alto[pz < N - 1 ? c + N : c] - alto[pz ? c - N : c]) * (POR_CELDA / 2.f);

			float playa = 0;
			const float mar_abierto = m > -4 ? campo(abierto, x, z) : 0;
			if (m > -4) {
				// en el mar, una franja que se ensancha y se angosta pero nunca falta: el pasto no llega al agua
				const float ancho = std::max(mezclar(0.36f, 1.55f, mar_abierto) + mezclar(0.40f, 1.30f, mar_abierto) * ruido(x, z, 12, 22), mezclar(0.16f, 0.92f, mar_abierto));
				playa = suave(-ancho * 1.10f, -ancho * 0.45f, m + (0.20f * ruido(x, z, 40, 58) + mezclar(0.10f, 0.16f, mar_abierto) * ruido(x, z, 120, 59)) * suave(1.f, -0.3f, m));
			}
			float arena = 0;
			if (!con_arena.empty()) {		// la misma arena que en la costa; lejos del agua, el sombreador no la moja
				arena = suave(0.40f, -0.15f, a_huella(x, z, con_arena) + 0.45f * ruido(x, z, 40, 153));
				playa = std::max(playa, arena);
			}
			const float senda = surco + gastado > 0 ? std::max(surco * (0.95f + 0.30f * ruido(x, z, 30, 96)), gastado * tope(0.34f + 0.75f * ruido(x, z, 44, 97), 0, 0.85f)) : 0;
			float tierra = std::max(pisado, senda);
			// la rampa es un paso gastado y no una alfombra: ancho entre las rocas, y abajo sigue de camino por el llano. Es de tierra seca,
			// más clara que la de arriba: la que baja para el otro lado se conoce por el camino que sale de ella
			float seca = 0;
			for (const Rampa *p : pasos) {
				float s, t;
				p->lugar(x, z, s, t);
				if (t < 1.4f && s > -1.6f && s < 5.f) {
					const float n = 0.26f * ruido(x, z, 62, 99) + 0.16f * ruido(x, z, 17, 100), lejos = suave(1.1f, 3.4f, s), ancho = mezclar(0.66f, 0.42f, lejos);
					const float eje = t + 0.7f * n + 0.35f * lejos * ruido(x, z, 15, 103);
					const float andado = suave(ancho + 0.17f, ancho - 0.17f, eje) * suave(4.7f, 3.0f, s + 1.6f * n) * suave(-1.6f, -0.9f, s + n);
					const float libre = std::max(suave(0.02f, 0.3f, r), suave(0.9f, 1.5f, s)) * suave(-0.2f, -0.6f, m);
					seca = std::max(seca, andado * libre);
				}
			}
			tierra = std::max(tierra, seca * tope(0.97f + 0.25f * ruido(x, z, 44, 97), 0, 1));
			if (v.campo > 0) {
				const float arada = v.cultivo == 0 ? 1.f : v.cultivo == 1 ? 0.45f * (1 - v.lomo) : 1.f - 0.62f * suave(0.55f, 0.95f, v.lomo + 0.22f * ruido(x, z, 130, 102));
				tierra = std::max(tierra, v.campo * arada);
			}
			const float l = labio[c] / 255.f;
			for (const Rampa *p : pasos) {		// el talud de los costados, de la misma tierra que el paso
				float s, t;
				p->lugar(x, z, s, t);
				if (t < 1.3f && s > -1.5f && s < 0.62f) {
					t += 0.10f * ruido(x, z, 44, 79);
					tierra = std::max(tierra, suave(1.02f, 0.78f, t) * suave(0.62f, 0.40f, s) * suave(-1.5f, -0.8f, s) * std::max(macizo[c] / 255.f, suave(0.62f, 0.52f, t)));
				}
			}
			tierra *= 1 - playa;

			const float meseta = suave(0.10f, -0.15f, b);
			const float ax = x + 2.0f * ruido(x, z, 9, 106) + 0.6f * ruido(x, z, 27, 107), az = z + 2.0f * ruido(x, z, 9, 108) + 0.6f * ruido(x, z, 27, 109);		// corrido: que el pasaje no siga ninguna recta
			float seco = 0.36f + (0.62f * ruido(x, z, 7, 55) + 0.16f * ruido(x, z, 24, 56)) * 0.55f + (campo(claro, ax, az) - 0.45f) * 0.60f;
			seco += 0.34f * (crecido - 0.35f) - 0.30f * suave(2.6f, 0.3f, -m) * (1 - 0.6f * mar_abierto);		// cerca del agua, más verde
			seco = tope(seco + 0.20f * meseta, 0, 1);
			seco = tope(seco + 0.34f * suave(2.7f, 0.5f, dh) + 0.25f * suave(0.75f, 0.3f, ds) * uso, 0, 1);		// lo pisoteado amarillea
			seco = mezclar(seco, v.cultivo == 1 ? 1.f : 0.f, v.campo);

			float roca = 0, al_pie = 0, meseta_pelada = 0;
			const float no_rampa = 1 - suave(0.05f, 0.4f, r);
			if (b < 1.9f) {
				float manchas = ruido.parejo(x, z, 40, 57);
				roca = suave(0.75f, 1.5f, hypotf(gx, gz)) * (1 - r) * suave(0, 0.10f, b)
						+ no_rampa * suave(0.42f, 0.78f, manchas) * suave(1.05f, 0.40f, b) * suave(0, 0.2f, b) * 0.55f;
				al_pie = suave(0.45f, 0.62f, b) * suave(1.7f, 0.9f, b) * (1 - suave(0, 0.1f, r));
				if (b < 0.12f || l > 0) {
					float ralo = tope(ruido.parejo(x, z, 26, 66) + 0.85f * ruido(x, z, 90, 67), 0, 1), gastada = suave(-0.70f, -0.20f, b + 0.40f * ruido(x, z, 50, 68));
					meseta_pelada = std::max(suave(0.12f, -0.10f, b), 0.9f * l * suave(0.9f, 0.3f, r)) * (0.34f + 0.66f * std::max(suave(0.36f, 0.92f, ralo), 0.85f * gastada)) * (1 - 0.7f * suave(1.2f, 0.f, dh));
				}
			}

			float sombra = 0;
			for (const Arbol &a : copas) {
				float d2 = (a.x - x) * (a.x - x) + (a.z - z) * (a.z - z), s2 = a.radio * a.radio;
				if (d2 < s2 * 7) {
					sombra += expf(-0.5f * d2 / s2);
				}
			}
			sombra = std::min(sombra, 1.4f) / 1.4f;

			float luz = tope(1 - 1.5f * std::max(media[j * M + i] - h, 0.f), 0.35f, 1) * (1 - 0.16f * suave(0, 0.9f, sombra));		// la sombra de las copas ya la da el sol: acá, apenas
			luz *= 1 - 0.55f * suave(2.3f, 0.55f, b) * suave(0.05f, 0.30f, b) * (1 - suave(0.1f, 0.6f, r)) * (1 - l);
			luz *= mezclar(mezclar(0.66f, 0.88f, v.arrimo), 1, suave(-0.15f, 0.55f, dh));
			luz *= 1 - v.campo * (v.cultivo == 1 ? 0.25f : 0.50f) * (1 - v.lomo);
			const Previo *w = &v;		// al pie de lo alto y en el fondo de un surco llega menos cielo
			// el borde del pasto alto es otra cosa: un declive tendido, y no tan hondo como un surco
			const float mata = 0.30f * (0.25f * (w[-3].crecido + w[3].crecido + w[-3 * L].crecido + w[3 * L].crecido) - crecido);
			luz *= 1 - tope(2.6f * (0.25f * (w[-3].manto + w[3].manto + w[-3 * L].manto + w[3 * L].manto) - v.manto - mata), 0, 0.26f) - tope(1.2f * mata, 0, 0.06f);

			float pasto = powf(1 - suave(0.05f, 0.85f, tierra), 1.1f) * (1 - suave(0.25f, 0.6f, roca)) * powf(1 - suave(0.15f, 0.80f, playa), 1.2f) * (1 - 0.55f * sombra);
			if (b < 0.4f) {
				pasto *= (1 - suave(0.45f, 0.85f, meseta_pelada) * 0.86f) * suave(0.14f, 0, b);
			}
			pasto *= 1 - 0.92f * l * suave(0.25f, 0.45f, ruido(x, z, 40, 74) * 0.5f + 0.5f);		// los labios, pisados

			// Qué tan mojada está la tierra (terreno.gdshader): 0,08 la común, hasta 0,35 barro húmedo, y de 0,6 para arriba, agua. El charco se junta en la
			// huella del carro, por tramos, y en algún bajo de lo pisado; nunca debajo de una construcción ni entre las casas de un pueblo. El borde, de
			// barro mojado, sale solo de que el valor sube de a poco. En el mar, este canal dice si es abierto
			float mojado = 0;
			if (pisado + surco + gastado > 0) {
				const float bajo = suave(0.004f, 0.035f, media[j * M + i] - h), afuera = suave(0.34f, 0.60f, dh);		// con lugar para el alero
				mojado = std::max(0.26f * surco, 0.24f * pisado * suave(0.35f, 0.75f, ruido.parejo(x, z, 14, 89))) * (1 - v.andado);
				const float tramo = suave(0.84f, 0.97f, ruido.parejo(x, z, 34, 90) + 0.10f * bajo + 0.10f * ruido(x, z, 120, 116)) * suave(0.10f, 0.80f, uso * suave(0.21f, 0.04f, fabsf(ds - 0.21f)));
				const float pozo = suave(0.92f, 1.00f, ruido.parejo(x, z, 27, 110) + 0.08f * bajo + 0.06f * ruido(x, z, 110, 116)) * suave(0.35f, 0.85f, pisado);
				float charco = afuera * (1 - 0.92f * apretado) * std::max(tramo, 0.95f * pozo) * 0.92f;
				// a la sombra de lo construido (el sol viene siempre del mismo lado, luz3d.gd), barro empapado: el cielo del charco ahí parecía humo
				if (charco > 0.5f && dh < 1.6f) {
					charco = std::min(charco, 0.92f - 0.36f * suave(0.45f, 0.f, std::min(a_huella(x - 0.44f, z + 0.23f, cerca), a_huella(x - 0.80f, z + 0.42f, cerca))));
				}
				mojado = std::max(mojado, charco);
			}
			if (v.campo > 0 && v.cultivo != 1) {		// tierra dada vuelta: húmeda, más en el fondo del surco
				mojado = std::max(mojado, v.campo * (0.14f + 0.20f * (1 - v.lomo)));
			}
			mojado = std::max(mojado, SIN_AGUA * (1 - std::max(seca, SECO_ANDADO * v.andado)));		// por debajo de eso, tierra seca y clara
			// en la orilla del mar, partes de arena y partes de barro
			const float arenosa = mar_abierto * (m > 0 ? 1.f : 0.58f + 0.42f * suave(0.30f, 0.60f, ruido.parejo(x, z, 15, 111)));
			mojado = mezclar(mojado * suave(-0.6f, -1.2f, m), arenosa, suave(-1.0f, -0.4f, m));
			mojado = std::max(mojado, arena);		// arena clara de playa abierta, y no el barro de una charca

			// las lomas del llano son tan tendidas que de lejos no se ven: a la luz se las muestra más hondas de lo que son. Alrededor de lo construido, al revés:
			// ahí el suelo se aplana en casillero y medio, y ese declive era una mancha oscura en el pasto, la sombra de un árbol que no está. Las paredes y las
			// barrancas del agua quedan como son
			const float cuesta = hypotf(gx, gz), aplanado = suave(4.2f, 2.4f, dh) * suave(1.2f, 2.0f, b) * suave(-1.0f, -1.8f, m);
			const float tendida = mezclar(mezclar(2.4f, 1.f, suave(0.18f, 0.45f, cuesta)), std::min(0.65f, 0.18f / std::max(cuesta, 0.01f)), aplanado);
			float mx = (w[1].manto - w[-1].manto) * (POR_CELDA / 2.f), mz = (w[L].manto - w[-L].manto) * (POR_CELDA / 2.f);
			const float borde_x = 0.30f * (w[1].crecido - w[-1].crecido) * (POR_CELDA / 2.f), borde_z = 0.30f * (w[L].crecido - w[-L].crecido) * (POR_CELDA / 2.f);
			mx -= borde_x;
			mz -= borde_z;
			const float freno = 1 / sqrtf(1 + (mx * mx + mz * mz) / (0.42f * 0.42f));
			// el borde del pasto alto no es un barranco: con el sol a 27 grados, un declive de 23 quedaba negro. Cerca de lo construido, donde se corta de golpe, menos
			const float hasta = mezclar(0.06f, 0.20f, suave(1.8f, 4.2f, dh)), freno_mata = 1 / sqrtf(1 + (borde_x * borde_x + borde_z * borde_z) / (hasta * hasta));
			gx = gx * tendida + mx * freno + borde_x * freno_mata;
			gz = gz * tendida + mz * freno + borde_z * freno_mata;
			const float largo = 1 / sqrtf(1 + gx * gx + gz * gz);
			uint16_t *a = &tex_alturas[c * 4];
			a[0] = a_media(h);
			a[1] = a_media(-gx * largo);
			a[2] = a_media(-gz * largo);
			a[3] = a_media(luz);
			uint8_t *q = &tex_mascaras[c * 4];
			q[0] = a_byte(tierra);
			q[1] = a_byte(seco);
			q[2] = a_byte(roca);
			q[3] = a_byte(playa);
			q = &tex_zonas[c * 4];
			q[0] = a_byte(meseta_pelada);
			q[1] = a_byte(pasto * (0.5f + 0.5f * crecido));		// hasta la mitad, cuánto hay; de ahí para arriba, además, cuánto creció
			q[2] = a_byte(std::max(sombra, 0.75f * al_pie * suave(1.5f, 0.7f, b)));
			q[3] = a_byte(mojado);
		}
	}
}

// ------------------------------------------------------------------ actualizar

void Relieve::cambiar_forma(const uint8_t *suelo, const uint8_t *cosas, const uint8_t *alturas) {
	const std::vector<float> antes[4] = { loma, mar, escalon, claro }, abierto_antes = abierto;
	const std::vector<Rampa> rampas_antes = lista_rampas;
	causa = EL_TERRENO;
	if (vacio) {
		std::fill(sucia.begin(), sucia.end(), 2);
		std::fill(porque.begin(), porque.end(), causa);
	}
	clasificar(suelo, cosas);
	ablandar_claro();
	medir_distancias();
	subir_mesetas();
	suavizar_llano(alturas, suelo);
	const std::vector<float> *ahora[4] = { &loma, &mar, &escalon, &claro };
	for (int c = 0; c < 4 && !vacio; c++) {
		for (int i = 0; i < LADO * LADO; i++) {
			if (fabsf(antes[c][i] - (*ahora[c])[i]) > 0.002f) {
				marcar(i % LADO - 1, i / LADO - 1, i % LADO + 1, i / LADO + 1);
			}
		}
	}
	for (int i = 0; i < LADO * LADO && !vacio; i++) {
		if (fabsf(abierto_antes[i] - abierto[i]) > 0.02f) {
			marcar(i % LADO - 1, i / LADO - 1, i % LADO + 1, i / LADO + 1, 1);
		}
	}
	otro_terreno = true;
	auto marcar_nuevas = [&](const std::vector<Rampa> &unas, const std::vector<Rampa> &otras) {
		for (const Rampa &r : unas) {
			if (!std::any_of(otras.begin(), otras.end(), [&](const Rampa &o) { return o.x == r.x && o.z == r.z && o.dx == r.dx && o.dz == r.dz; })) {
				marcar((int)r.x - 3, (int)r.z - 3, (int)r.x + 3, (int)r.z + 3);
			}
		}
	};
	marcar_nuevas(rampas_antes, lista_rampas);
	marcar_nuevas(lista_rampas, rampas_antes);

	// lo inexplorado se inventa a partir de lo que tiene al lado: hacerlo entero sería trabajo tirado, y tapado
	std::vector<uint8_t> visto(LADO * LADO);
	for (int i = 0; i < LADO * LADO; i++) {
		visto[i] = (suelo[i] & 7) != 0;
	}
	const std::vector<float> d = distancia2(visto, LADO, 26);
	for (int i = 0; i < LADO * LADO; i++) {
		a_mano[i] = d[i] < 25;
	}
}

PackedInt32Array Relieve::actualizar(const PackedByteArray &suelo, const PackedByteArray &cosas, const PackedByteArray &alturas,
		const PackedInt32Array &lista_huellas, const PackedFloat32Array &lista_arboles, int ya) {
	PackedInt32Array cambiados;
	ERR_FAIL_COND_V(suelo.size() != LADO * LADO || cosas.size() != LADO * LADO || alturas.size() != (LADO + 1) * (LADO + 1), cambiados);
	auto t = Reloj::now();
	esperar_roca();
	std::vector<uint8_t> forma(LADO * LADO);		// lo que define el terreno: suelo, y si hay colina
	for (int i = 0; i < LADO * LADO; i++) {
		forma[i] = (suelo[i] & 0x7f) | ((cosas[i] & 15) == 1 ? 0x80 : 0);
	}
	const std::vector<uint8_t> vertices(alturas.ptr(), alturas.ptr() + alturas.size());
	if (vacio || forma != forma_antes || vertices != vertices_antes) {
		forma_antes.swap(forma);
		vertices_antes = vertices;
		cambiar_forma(suelo.ptr(), cosas.ptr(), alturas.ptr());
	}
	poner_arboles(lista_arboles);
	poner_huellas(lista_huellas);
	ms_celdas = ms_desde(t);

	t = Reloj::now();
	std::vector<int> cuales;
	for (int i = 0; i < LADO * LADO; i++) {
		if (!sucia[i] || !a_mano[i]) {
			continue;
		}
		// las normales y la luz miran hasta algo más de un casillero alrededor
		const int x = i % LADO, z = i / LADO, r = sucia[i] == 2 ? 2 : 0;
		for (int b : { z - r, z + r }) {
			for (int a : { x - r, x + r }) {
				const int s = std::clamp(b, 0, LADO - 1) / SECTOR * SECTORES + std::clamp(a, 0, LADO - 1) / SECTOR;
				falta[s] = std::max(falta[s], sucia[i]);
				porque_falta[s] |= porque[i];
			}
		}
		if (sucia[i] == 2) {
			cuales.push_back(i);
		}
		sucia[i] = porque[i] = 0;
	}
	repartir(cuales.size(), [&](int i) { hacer_alturas(cuales[i] % LADO, cuales[i] / LADO); });
	std::vector<uint8_t> movido(SECTORES * SECTORES);
	for (int i : cuales) {
		const int x = i % LADO, z = i / LADO;
		movido[z / SECTOR * SECTORES + x / SECTOR] = 1;
		if (escalon[i] < -2.5f || escalon[i] > 2.5f) {
			continue;		// lejos de cualquier borde
		}
		for (int b : { z - 1, z + 1 }) {
			for (int a : { x - 1, x + 1 }) {
				roca_sucia[std::clamp(b, 0, LADO - 1) / SECTOR_ROCA * SECTORES_ROCA + std::clamp(a, 0, LADO - 1) / SECTOR_ROCA] = 1;
			}
		}
	}
	con_altura.clear();
	for (int i = 0; i < SECTORES * SECTORES; i++) {
		if (movido[i]) {
			con_altura.push_back(i);
		}
	}
	ms_alturas = ms_desde(t);
	vacio = false;
	return terminar(ya, 0);
}

PackedInt32Array Relieve::continuar(int cuantos) {
	con_altura.clear();
	return terminar(cuantos, cuantos);
}

// Los mapas: primero los que no pueden esperar, hasta "ya", y después de los que sí, hasta llegar a "cuantos" entre todos
PackedInt32Array Relieve::terminar(int ya, int cuantos) {
	auto t = Reloj::now();
	std::vector<int> sectores;
	PackedInt32Array cambiados;
	for (int apuro = 2; apuro > 0; apuro--) {
		for (int i = 0; i < SECTORES * SECTORES; i++) {
			if (falta[i] == apuro && (int)sectores.size() < (apuro == 2 ? ya : cuantos)) {
				falta[i] = 0;
				sectores.push_back(i);
				cambiados.push_back(i);
			}
		}
	}
	const int M = SECTOR * POR_CELDA;
	auto como_esta = [&](int s) {
		std::array<PackedByteArray, 3> r;
		for (int c = 0; c < 3; c++) {
			r[c] = textura(c, s % SECTORES * M, s / SECTORES * M, M, M);
		}
		return r;
	};
	eran.clear();
	for (int s : sectores) {
		if ((porque_falta[s] & (LO_CONSTRUIDO | EL_TERRENO)) == LO_CONSTRUIDO) {
			eran[s] = como_esta(s);
		}
		porque_falta[s] = 0;
	}
	repartir(sectores.size(), [&](int i) { hacer_mapas(sectores[i]); }, 1);
	for (auto it = eran.begin(); it != eran.end();) {
		it = it->second == como_esta(it->first) ? eran.erase(it) : std::next(it);
	}
	ms_mapas = ms_desde(t);
	return cambiados;
}

Array Relieve::antes(int sector) const {
	Array r;
	const auto it = eran.find(sector);
	if (it != eran.end()) {
		for (const PackedByteArray &p : it->second) {
			r.push_back(p);
		}
	}
	return r;
}

PackedInt32Array Relieve::movidos() const {
	PackedInt32Array r;
	for (int i : con_altura) {
		r.push_back(i);
	}
	return r;
}

PackedInt32Array Relieve::arboles_nuevos(const PackedByteArray &cosas, const PackedByteArray &dato) {
	PackedInt32Array r;
	ERR_FAIL_COND_V(cosas.size() != LADO * LADO || dato.size() != LADO * LADO * 4, r);
	const uint8_t *c = cosas.ptr();
	const int32_t *d = (const int32_t *)dato.ptr();
	for (int i = 0; i < LADO * LADO; i++) {
		const int32_t hay = (c[i] & 15) == 2 ? d[i] & 0xffffff : -1;
		if (hay != arbol_antes[i]) {
			arbol_antes[i] = hay;
			r.push_back(i);
			r.push_back(hay);
		}
	}
	return r;
}

// ------------------------------------------------------------------ la roca

float Relieve::talud(float x, float z) const {
	float v = 0;
	const int i = std::clamp((int)(x * POR_CELDA), 0, N - 1), j = std::clamp((int)(z * POR_CELDA), 0, N - 1);
	for (const Rampa &r : lista_rampas) {
		if (fabsf(x - r.x) < 2.2f && fabsf(z - r.z) < 2.2f) {
			float s, t;
			r.lugar(x, z, s, t);
			v = std::max(v, suave(1.15f, 0.95f, t) * suave(0.36f, 0.16f, s) * suave(-1.6f, -1.2f, s) * macizo[int64_t(j) * N + i] / 255.f);
		}
	}
	return v;
}

const Relieve::Rampa *Relieve::en_labio(float x, float z) const {
	for (const Rampa &r : lista_rampas) {
		if (fabsf(x - r.x) < 2 && fabsf(z - r.z) < 2) {
			float s, t;
			r.lugar(x, z, s, t);
			if (t > 0.30f && t < 0.95f && s > -1.3f && s < 0.85f) {
				return &r;
			}
		}
	}
	return nullptr;
}

std::map<int, MallaRoca> Relieve::armar_roca(const std::vector<uint8_t> &cuales) const {
	auto es_paso = [&](float x, float z) {
		for (const Rampa &r : lista_rampas) {
			float s, t;
			r.lugar(x, z, s, t);
			if (t < 0.5f && s > -1.2f && s < 1.7f) {
				return true;
			}
		}
		return false;
	};
	// el pie de la roca puede asomar un poco en el casillero de al lado, pero no llegar adonde se camina
	auto se_pisa = [&](float x, float z) {
		const int cx = std::clamp((int)x, 0, LADO - 1), cz = std::clamp((int)z, 0, LADO - 1);
		return clase[cz * LADO + cx] != COLINA && std::max(fabsf(x - cx - 0.5f), fabsf(z - cz - 0.5f)) < 0.32f;
	};
	return armar_acantilado(linde.data(), alto.data(), N, POR_CELDA, SECTOR_ROCA, SECTORES_ROCA, cuales, es_paso, se_pisa,
			[&](float x, float z) { return talud(x, z); },
			[](int cuantos, const std::function<void(int)> &tarea) { repartir(cuantos, tarea); });
}

void Relieve::esperar_roca() const {
	if (roca_de_fondo.valid()) {
		roca_de_fondo.wait();
	}
}

Relieve::~Relieve() {
	esperar_roca();
}

Dictionary Relieve::acantilado(int cuantos, bool de_fondo) {
	auto t = Reloj::now();
	Dictionary res;
	if (roca_de_fondo.valid()) {
		if (de_fondo && --faltan_llamadas > 0) {
			return res;
		}
		res = entregar_roca(roca_de_fondo.get(), cuales_de_fondo);
		if (de_fondo) {
			ms_roca = ms_desde(t);
			return res;
		}
	}
	std::vector<uint8_t> ahora(roca_sucia.size());
	int n = 0;
	for (size_t s = 0; s < roca_sucia.size() && n < cuantos; s++) {
		ahora[s] = roca_sucia[s];
		n += roca_sucia[s];
		roca_sucia[s] = roca_sucia[s] && !ahora[s];
	}
	if (!n) {
		return res;
	}
	if (de_fondo) {
		cuales_de_fondo = ahora;
		faltan_llamadas = ESPERA_ROCA;
		roca_de_fondo = std::async(std::launch::async, [this]() { return armar_roca(cuales_de_fondo); });
		return res;
	}
	res.merge(entregar_roca(armar_roca(ahora), ahora), true);
	ms_roca = ms_desde(t);
	return res;
}

Dictionary Relieve::entregar_roca(const std::map<int, MallaRoca> &mallas, const std::vector<uint8_t> &cuales) const {
	Dictionary res;
	for (int s = 0; s < SECTORES_ROCA * SECTORES_ROCA; s++) {
		if (!cuales[s]) {
			continue;
		}
		auto it = mallas.find(s);
		Array malla;
		if (it != mallas.end() && !it->second.puntos.empty()) {
			const MallaRoca &m = it->second;
			const int n = m.puntos.size() / 3;
			PackedVector3Array puntos, normales;
			PackedColorArray colores;
			puntos.resize(n);
			normales.resize(n);
			colores.resize(n);
			for (int i = 0; i < n; i++) {
				puntos.ptrw()[i] = Vector3(m.puntos[i * 3] - LADO / 2, m.puntos[i * 3 + 1], m.puntos[i * 3 + 2] - LADO / 2);
				normales.ptrw()[i] = Vector3(m.normales[i * 3], m.normales[i * 3 + 1], m.normales[i * 3 + 2]);
				colores.ptrw()[i] = Color(m.luz[i], m.filo[i], m.cresta[i], 1);
			}
			malla.resize(Mesh::ARRAY_MAX);
			malla[Mesh::ARRAY_VERTEX] = puntos;
			malla[Mesh::ARRAY_NORMAL] = normales;
			malla[Mesh::ARRAY_COLOR] = colores;
			Array todo;
			todo.push_back(malla);
			for (const std::vector<int32_t> &l : m.caras) {
				PackedInt32Array caras;
				caras.resize(l.size());
				memcpy(caras.ptrw(), l.data(), l.size() * 4);
				todo.push_back(caras);
			}
			PackedVector3Array nucleo;
			nucleo.resize(m.nucleo.size() / 3);
			for (int64_t i = 0; i < nucleo.size(); i++) {
				nucleo.ptrw()[i] = Vector3(m.nucleo[i * 3] - LADO / 2, m.nucleo[i * 3 + 1], m.nucleo[i * 3 + 2] - LADO / 2);
			}
			todo.push_back(nucleo);
			malla = todo;
		}
		res[s] = malla;
	}
	return res;
}

// ------------------------------------------------------------------ adorno chico

// Si la pared del acantilado cruza por adentro del casillero, y no sólo por una punta
bool Relieve::hay_pared(int cx, int cz) const {
	int n = 0;
	for (int j = 1; j < POR_CELDA - 1; j++) {
		const float *p = &linde[int64_t(cz * POR_CELDA + j) * N + cx * POR_CELDA];
		for (int i = 1; i < POR_CELDA - 1; i++) {
			n += p[i] > 0 && p[i] < 0.35f;
		}
	}
	return n >= 16 && muestra(linde, cx + 0.5f, cz + 0.5f) < 0.27f;		// si no, el medio queda despejado y parece un paso
}

Dictionary Relieve::decorado(int sector, const Dictionary &variantes, const PackedFloat32Array &tapado, float cuanto) const {
	const Ruido &ruido = Ruido::tabla();
	Dictionary res;
	ERR_FAIL_INDEX_V(sector, SECTORES_ROCA * SECTORES_ROCA, res);
	const int x0 = sector % SECTORES_ROCA * SECTOR_ROCA, z0 = sector / SECTORES_ROCA * SECTOR_ROCA;
	const int x1 = std::min(x0 + SECTOR_ROCA, (int)LADO), z1 = std::min(z0 + SECTOR_ROCA, (int)LADO);
	const auto cerca = huellas_cerca(x0, z0, x1, z1, 3);
	const auto tiras = besanas_cerca(x0, z0, x1, z1);
	struct Tipo {
		const char *nombre;
		float por_celda, distancia, chica, grande, hundir, chicos, maximo;		// maximo: la probabilidad más alta que puede dar más abajo
		int vuelta;		// para que dos nombres que empiezan igual no salgan en los mismos lugares
	};
	// las cantidades son las de arte/terreno/mundo.py. Lo que estorba el paso (arbustos, piedras grandes) sólo va donde
	// el juego tampoco deja pasar: contra un acantilado o al pie de un árbol
	static const Tipo tipos[] = {
		{ "arbusto", 3.0f, 0.50f, 0.42f, 0.77f, 0.04f, 1.f, 0.65f }, { "piedra", 2.6f, 0.70f, 0.30f, 1.0f, 0.09f, 1.8f, 0.34f },
		{ "canto", 14.8f, 0.13f, 0.30f, 1.25f, 0.025f, 3.f, 0.62f }, { "helecho", 6.f, 0.22f, 0.5f, 0.9f, 0.01f, 1.f, 0.95f },
		{ "flor", 9.f, 0.16f, 0.7f, 1.3f, 0.f, 1.f, 0.24f }, { "junco", 12.f, 0.15f, 0.65f, 1.25f, 0.03f, 1.f, 0.95f },
		{ "mata", 12.f, 0.16f, 0.5f, 1.05f, 0.01f, 1.f, 0.95f }, { "espiga", 11.f, 0.22f, 0.65f, 1.15f, 0.01f, 1.f, 0.60f },
		{ "ortiga", 14.f, 0.11f, 0.65f, 1.10f, 0.01f, 1.f, 0.80f }, { "llanten", 7.f, 0.12f, 0.70f, 1.20f, 0.005f, 1.f, 0.60f },
		{ "cardo", 3.f, 0.30f, 0.75f, 1.10f, 0.01f, 1.f, 0.20f, 1 }, { "mies", 26.f, 0.10f, 0.85f, 1.15f, 0.01f, 1.f, 1.00f },
		{ "nenufar", 7.f, 0.30f, 0.6f, 1.2f, 0.f, 1.f, 0.80f }, { "brote", 11.f, 0.12f, 0.70f, 1.10f, 0.005f, 1.f, 0.95f },
	};
	std::vector<std::array<float, 3>> casas;		// lo de los pueblos que puede tocar este sector
	for (int i = 0; i + 2 < tapado.size(); i += 3) {
		const float r = tapado[i + 2];
		if (tapado[i] + r > x0 && tapado[i] - r < x1 && tapado[i + 1] + r > z0 && tapado[i + 1] - r < z1) {
			casas.push_back({ tapado[i], tapado[i + 1], r });
		}
	}
	bool hay_agua = false, hay_charca = false;
	for (int z = std::max(z0 - 1, 0); z < std::min(z1 + 1, (int)LADO); z++) {
		for (int x = std::max(x0 - 1, 0); x < std::min(x1 + 1, (int)LADO); x++) {
			hay_agua |= clase[z * LADO + x] == AGUA;
			hay_charca |= clase[z * LADO + x] == AGUA && abierto[z * LADO + x] < 0.4f;
		}
	}
	// Cada tipo tiene su azar y no mira a los demás: van todos a la vez, y sale lo mismo que de a uno. En un campo eran 9 ms en un solo cuadro
	struct Siembra {
		const Tipo *tipo;
		std::vector<std::vector<float>> bolsas;		// una por variante
	};
	std::vector<Siembra> siembras;
	for (const Tipo &t : tipos) {
		const std::string tipo = t.nombre;
		if (!variantes.has(t.nombre) || ((tipo == "mies" || tipo == "brote") && tiras.empty()) || (tipo == "nenufar" && !hay_charca) || (tipo == "junco" && !hay_agua)) {
			continue;
		}
		siembras.push_back({ &t, std::vector<std::vector<float>>(std::max((int)variantes[t.nombre], 1)) });
	}
	repartir(siembras.size(), [&](int cual) {
		const Tipo &t = *siembras[cual].tipo;
		const std::string tipo = t.nombre;
		std::vector<std::vector<float>> &bolsas = siembras[cual].bolsas;
		const int cuantas = bolsas.size();
		std::vector<float> puestos;		// x, z, radio
		Azar azar(sector, mezcla32(t.nombre[0] * 256 + t.nombre[1] + 65536 * t.vuelta), 9);
		auto poner = [&](float x, float z, float escala, float hundir, float giro, float tono, float otro) {
			if (const Rampa *r = en_labio(x, z)) {
				// sólo llega acá lo que tapa un casillero que no se pisa: a la otra mitad, que no se coma el paso
				const float eje = (x - r->x) * r->dz - (z - r->z) * r->dx, corre = eje > 0 ? 2 - 2 * eje : -2 - 2 * eje;
				x += corre * r->dz;
				z -= corre * r->dx;
			}
			puestos.push_back(x);
			puestos.push_back(z);
			puestos.push_back(t.distancia * escala);
			const float co = cosf(giro) * escala, se = sinf(giro) * escala;
			float y = muestra(alto, x, z) - hundir * escala;
			if (tipo == "nenufar") {
				y = NIVEL_AGUA + 0.006f + 0.01f * tono;
			} else if (tipo == "junco") {
				y = std::max(y, NIVEL_AGUA - 0.12f);		// en agua honda quedaba tapado, y sólo asomaba la espiga, suelta
			}
			const float fila[16] = { co, 0, se, x - LADO / 2, 0, escala, 0, y, -se, 0, co, z - LADO / 2, tono, otro, 0, 0 };
			std::vector<float> &v = bolsas[std::min(int(otro * 997) % cuantas, cuantas - 1)];
			v.insert(v.end(), fila, fila + 16);
		};
		// en tramos: unos casilleros seguidos de matas y otros de piedra
		auto con_matorral = [&](int cx, int cz) { return ruido.parejo(cx, cz, 20, 71) < 0.20f; };
		if (tipo == "piedra") {
			// la franja de colina tiene a veces dos casilleros, y la pared pasa por uno solo: el otro parece suelo
			// común pero no se puede pisar. Ahí van peñascos o matorral, así se entiende
			for (int cz = z0; cz < z1; cz++) {
				for (int cx = x0; cx < x1; cx++) {
					if (clase[cz * LADO + cx] == COLINA && !hay_pared(cx, cz) && !con_matorral(cx, cz)) {
						Azar r(cx, cz, 31);
						// al lado de una rampa, más chico: que no tape el paso
						const float talla = rampas_cerca(cx + 0.5f, cz + 0.5f, cx + 0.5f, cz + 0.5f, 1.2f).empty() ? r.entre(0.80f, 1.25f) : 0.80f;
						poner(cx + r.entre(0.35f, 0.65f), cz + r.entre(0.35f, 0.65f), talla, r.entre(0.12f, 0.24f), r.entre(0, 6.28f), r.uno(), r.uno());
						for (int k = int(r.entre(1, 3.5f)); k > 0; k--) {
							poner(cx + r.entre(0.08f, 0.92f), cz + r.entre(0.08f, 0.92f), r.entre(0.22f, 0.50f), 0.10f, r.entre(0, 6.28f), r.uno(), r.uno());
						}
					}
				}
			}
		} else if (tipo == "arbusto") {
			for (int cz = z0; cz < z1; cz++) {
				for (int cx = x0; cx < x1; cx++) {
					if (clase[cz * LADO + cx] == COLINA && !hay_pared(cx, cz) && con_matorral(cx, cz)) {
						Azar r(cx, cz, 32);
						for (int k = 0; k < 4; k++) {
							poner(cx + (k & 1) * 0.45f + r.entre(0.12f, 0.42f), cz + (k >> 1) * 0.45f + r.entre(0.12f, 0.42f), k ? r.entre(0.45f, 0.80f) : 0.95f, 0.05f, r.entre(0, 6.28f), r.uno(), r.uno());
						}
					}
				}
			}
		}
		// con menos o más adorno, los primeros son siempre los mismos. Los arbustos y las piedras no cambian: marcan por dónde no se pasa
		const int intentos = t.por_celda * (tipo == "arbusto" || tipo == "piedra" ? 1 : cuanto) * (x1 - x0) * (z1 - z0);
		for (int n = 0; n < intentos; n++) {
			// los números salen siempre todos, así cambiar un casillero no mueve lo demás del sector
			const float x = azar.entre(x0, x1), z = azar.entre(z0, z1), suerte = azar.uno(), talla = powf(azar.uno(), t.chicos);
			const float giro = azar.uno() * 6.2831853f, tono = azar.uno(), otro = azar.uno();
			if (suerte >= t.maximo && tiras.empty()) {
				continue;		// en un campo arado mandan otras cuentas
			}
			const int64_t c = int64_t(std::min(int(z * POR_CELDA), N - 1)) * N + std::min(int(x * POR_CELDA), N - 1);
			const int celda = clase[(int)z * LADO + (int)x];
			const float b = linde[c], m = costa[c], paso = suave(0, 0.1f, rampa[c]);
			const float tierra = tex_mascaras[c * 4] / 255.f, playa = tex_mascaras[c * 4 + 3] / 255.f;
			const float sombra = tex_zonas[c * 4 + 2] / 255.f, crecido = tope(tex_zonas[c * 4 + 1] / 127.5f - 1, 0, 1), hay_pasto = tope(tex_zonas[c * 4 + 1] / 127.5f, 0, 1);
			if (tipo == "nenufar" ? m < 0.1f : (tipo == "mies" || tipo == "brote") && std::none_of(tiras.begin(), tiras.end(), [&](const Besana *b) { return hypotf(b->x - x, b->z - z) < b->largo + b->ancho; })) {
				continue;
			}
			const float dh = cerca.empty() ? 9.f : a_huella(x, z, cerca);
			bool entre_casas = false;		// lo que cae adentro de una casa no se ve
			bool estorba = tex_zonas[c * 4 + 3] > 70 && m < -1.2f;		// en un charco no crece nada, ni delante de un portón
			for (const Huella *h : cerca) {
				if (h->clase == FUERTE) {
					const float a = x - (h->x1 + h->x2 + 1) * 0.5f - PORTON_X, b = z - (h->z1 + h->z2 + 1) * 0.5f - PORTON_Z;
					const float f = tope((a * (AFUERA_X - PORTON_X) + b * (AFUERA_Z - PORTON_Z)) / 0.565f, 0, 1.6f);
					estorba |= hypotf(a - f * (AFUERA_X - PORTON_X), b - f * (AFUERA_Z - PORTON_Z)) < 0.42f;
				}
				entre_casas |= h->clase == PUEBLO && x > h->x1 && z > h->z1 && x < h->x2 + 1 && z < h->z2 + 1;
			}
			int cultivo = -1;
			float lomo = 0;
			for (const Besana *t : tiras) {
				float u, w;
				t->lugar(x, z, u, w);
				if (fabsf(u) < t->largo && fabsf(w) < t->ancho - 0.04f) {
					cultivo = t->cultivo;
					lomo = 0.5f + 0.5f * cosf(w * (6.2831853f / SURCOS));
				}
			}
			float p = 0;
			if (tipo == "nenufar") {		// flotan en lo quieto, en manchones cerca de la orilla
				p = suave(0.18f, 0.30f, m) * suave(1.3f, 0.7f, m) * suave(0.35f, 0.08f, campo(abierto, x, z)) * suave(0.55f, 0.72f, ruido.parejo(x, z, 26, 85)) * 0.8f;
			} else if (tipo == "junco") {
				// en una charca, en la ribera de un lado; en el mar, en matas tupidas y separadas, con los pies en el agua
				const float quieta = suave(0.42f, 0.62f, ruido.parejo(x, z, 18, 83)) * suave(-0.62f, -0.20f, m) * suave(0.62f, 0.25f, m) * suave(0.15f, 0.55f, ruido.parejo(x, z, 60, 64));
				const float brava = suave(0.66f, 0.78f, ruido.parejo(x, z, 26, 112)) * suave(-0.42f, -0.12f, m) * suave(0.50f, 0.20f, m);
				p = 0.95f * mezclar(0.75f * quieta, brava, campo(abierto, x, z));
			} else if (tipo == "canto") {
				const float de_mar = m > -2 && playa > 0 ? campo(abierto, x, z) : 0;		// en la orilla del mar, piedras en montones
				p = 0.55f * suave(1.4f, 0.6f, b) * suave(0.36f, 0.5f, b) + 0.05f * playa * suave(0.9f, -0.4f, m);		// en el prado no: ahí parecían papas
				p += de_mar * playa * 0.55f * suave(0.62f, 0.86f, ruido.parejo(x, z, 22, 113)) * suave(0.45f, 0.10f, m);
				p *= 1 - paso;
			} else if (m > -0.9f) {
				p = 0;
			} else if (tipo == "arbusto") {
				if (celda == COLINA) {
					// al pie, y no en el filo. Donde baja para el norte, casi ninguno: las copas asoman por encima, y desde arriba tapaban el borde
					const float atras = suave(-0.10f, 0.25f, muestra(linde, x, z - 0.3f) - muestra(linde, x, z + 0.3f));
					p = suave(0.45f, 0.62f, b) * suave(1.7f, 0.9f, b) * suave(0.45f, 0.75f, ruido.parejo(x, z, 24, 65)) * mezclar(0.24f, 0.02f, atras);
				} else if (!arboles[(int)z * LADO + (int)x].empty()) {
					// al borde del monte, donde entra la luz; sueltos y nunca en fila, que no parezcan un cerco. Siempre en un casillero que no se pisa
					bool borde = false;
					for (int v = 0; v < 4; v++) {
						const int i = (int)x + VECINOS[v][0], j = (int)z + VECINOS[v][1];
						borde |= adentro(i, j) && arboles[j * LADO + i].empty();
					}
					p = borde ? 0.62f * suave(0.25f, 0.60f, ruido.parejo(x, z, 40, 114)) : 0.05f;
				}
			} else if (tipo == "piedra") {
				p = celda == COLINA ? suave(1.5f, 0.9f, b) * suave(0.42f, 0.60f, b) * 0.34f : 0;
			} else if (tipo == "helecho") {
				p = suave(0.45f, 0.62f, b) * suave(1.7f, 0.9f, b) * 0.30f + (b > 1.2f ? 0.6f : 0.2f) * suave(0.28f, 0.70f, sombra);
				p *= 1 - paso;
			} else if (tipo == "flor") {
				p = suave(0.82f, 0.94f, ruido.parejo(x, z, 18, 63)) * (1 - 0.85f * suave(0.10f, -0.15f, b)) * (1 - sombra) * (1 - suave(0.1f, 0.4f, tierra)) * 0.24f * suave(0.2f, 0.5f, fabsf(b - 0.3f));
			} else if (tipo == "mata") {
				float filo = std::max(suave(0.10f, 0.30f, tierra) * suave(0.80f, 0.45f, tierra), suave(0.05f, 0.25f, playa) * suave(0.95f, 0.55f, playa));
				p = filo * suave(0.35f, 0.75f, ruido.parejo(x, z, 34, 69)) * 0.5f * (1 - paso) + suave(-0.15f, -0.35f, b) * (1 - tierra) * 0.08f;
				p += 0.35f * suave(0.45f, 0.70f, ruido.parejo(x, z, 44, 69)) * suave(0.10f, 0.25f, dh) * suave(1.7f, 0.5f, dh) * (1 - playa);
			} else if (tipo == "espiga") {
				p = suave(0.35f, 0.95f, crecido) * (1 - sombra) * (1 - paso) * suave(0.30f, 0.60f, ruido.parejo(x, z, 50, 70)) * 0.60f;
			} else if (tipo == "ortiga") {		// en manchones, donde la tierra es rica: cerca de las casas y en la orilla del bosque
				p = suave(0.66f, 0.80f, ruido.parejo(x, z, 30, 72)) * suave(0.30f, 0.45f, dh) * suave(1.7f, 0.9f, dh) * suave(0.75f, 0.35f, tierra) * 0.75f;
				p += suave(0.08f, 0.30f, sombra) * suave(0.80f, 0.45f, sombra) * suave(0.55f, 0.72f, ruido.parejo(x, z, 30, 72)) * 0.55f;
				p *= (1 - paso) * (1 - suave(0.2f, 0.5f, playa)) * suave(0.2f, 0.4f, fabsf(b - 0.2f));
			} else if (tipo == "llanten") {		// aguanta que lo pisen: al borde de lo gastado
				p = suave(0.10f, 0.30f, tierra) * suave(0.80f, 0.50f, tierra) * suave(0.40f, 0.65f, ruido.parejo(x, z, 34, 115)) * 0.55f * (1 - sombra) * (1 - suave(0.1f, 0.4f, playa));
			} else if (tipo == "cardo") {		// uno acá y otro allá, en el prado sin segar
				p = suave(0.80f, 0.94f, ruido.parejo(x, z, 21, 73)) * hay_pasto * (0.35f + 0.65f * crecido) * (1 - sombra) * (1 - paso) * suave(0.4f, 0.9f, dh) * 0.20f;
			}
			if (cultivo >= 0) {
				p = cultivo == 1 && tipo == "mies" ? suave(0.15f, 0.55f, lomo) : cultivo == 2 && tipo == "brote" ? 0.95f * suave(0.80f, 0.97f, lomo) : 0;
			}
			// contra lo construido, sólo pasto bajo: una planta alta atravesaba cercos, escalones y tocones
			const bool pasto = tipo == "mata";
			if (entre_casas && pasto) {
				p = 0.46f * suave(0.45f, 0.70f, ruido.parejo(x, z, 70, 75));
			}
			if (suerte >= p || (estorba && cultivo < 0) || en_labio(x, z) || (dh < (pasto ? 0.16f : 0.30f) && !(entre_casas && pasto))) {
				continue;
			}
			const float escala = mezclar(t.chica, t.grande, talla) * (dh < 0.30f ? 0.55f : 1.f), radio = t.distancia * escala;
			bool choca = false;
			for (size_t i = 0; i < casas.size() && !choca; i++) {
				choca = hypotf(casas[i][0] - x, casas[i][1] - z) < casas[i][2] + 0.5f * radio;
			}
			for (size_t i = 0; i < puestos.size() && !choca; i += 3) {
				float dx = puestos[i] - x, dz = puestos[i + 1] - z, d = (puestos[i + 2] + radio) / 2;
				choca = dx * dx + dz * dz < d * d;
			}
			if (choca) {
				continue;
			}
			poner(x, z, escala, t.hundir, giro, tono, otro);
		}
	}, 1);
	for (const Siembra &s : siembras) {
		for (size_t i = 0; i < s.bolsas.size(); i++) {
			if (!s.bolsas[i].empty()) {
				PackedFloat32Array a;
				a.resize(s.bolsas[i].size());
				memcpy(a.ptrw(), s.bolsas[i].data(), s.bolsas[i].size() * 4);
				res[String(s.tipo->nombre) + ":" + String::num_int64(i)] = a;
			}
		}
	}
	return res;
}

PackedByteArray Relieve::niebla(const PackedByteArray &vista) {
	const int RECORDADO = 30, A_LA_VISTA = 87;		// sim.h, capa VISTA
	PackedByteArray r;
	r.resize(vista.size() * 2);
	const uint8_t *de = vista.ptr();
	uint8_t *a = r.ptrw();
	for (int64_t i = 0; i < vista.size(); i++) {
		a[i * 2] = de[i] ? 255 : 0;
		a[i * 2 + 1] = std::clamp((de[i] - RECORDADO) * 255 / (A_LA_VISTA - RECORDADO), 0, 255);
	}
	return r;
}

Dictionary Relieve::tiempos() const {
	Dictionary d;
	d["celdas"] = ms_celdas;
	d["alturas"] = ms_alturas;
	d["mapas"] = ms_mapas;
	d["roca"] = ms_roca;
	return d;
}

void Relieve::_bind_methods() {
	ClassDB::bind_method(D_METHOD("actualizar", "suelo", "cosas", "alturas", "huellas", "arboles", "ya"), &Relieve::actualizar, DEFVAL(SECTORES * SECTORES));
	ClassDB::bind_method(D_METHOD("continuar", "sectores"), &Relieve::continuar);
	ClassDB::bind_method(D_METHOD("movidos"), &Relieve::movidos);
	ClassDB::bind_method(D_METHOD("arboles_nuevos", "cosas", "dato"), &Relieve::arboles_nuevos);
	ClassDB::bind_method(D_METHOD("altura", "x", "z"), &Relieve::altura);
	ClassDB::bind_method(D_METHOD("normal", "x", "z"), &Relieve::normal);
	ClassDB::bind_method(D_METHOD("dato", "cual", "x", "z"), &Relieve::dato);
	ClassDB::bind_method(D_METHOD("textura", "cual", "x", "z", "ancho", "alto"), &Relieve::textura);
	ClassDB::bind_static_method(get_class_static(), D_METHOD("entre_dos", "cual", "a", "b", "cuanto"), &Relieve::entre_dos);
	ClassDB::bind_method(D_METHOD("antes", "sector"), &Relieve::antes);
	ClassDB::bind_method(D_METHOD("conocido", "lugar"), &Relieve::conocido);
	ClassDB::bind_static_method(get_class_static(), D_METHOD("emparejar", "de", "a"), &Relieve::emparejar);
	ClassDB::bind_static_method(get_class_static(), D_METHOD("mezclar_filas", "de", "a", "cuanto"), &Relieve::mezclar_filas);
	ClassDB::bind_method(D_METHOD("memoria"), &Relieve::memoria);
	ClassDB::bind_method(D_METHOD("recordar", "memoria"), &Relieve::recordar);
	ClassDB::bind_method(D_METHOD("celdas"), &Relieve::celdas);
	ClassDB::bind_method(D_METHOD("rampas"), &Relieve::rampas);
	ClassDB::bind_method(D_METHOD("acantilado", "cuantos", "de_fondo"), &Relieve::acantilado, DEFVAL(false));
	ClassDB::bind_method(D_METHOD("decorado", "sector", "variantes", "tapado", "cuanto"), &Relieve::decorado, DEFVAL(PackedFloat32Array()), DEFVAL(1.0f));
	ClassDB::bind_method(D_METHOD("llevar", "caminos", "tiras", "nevado"), &Relieve::llevar, DEFVAL(false));
	ClassDB::bind_static_method(get_class_static(), D_METHOD("niebla", "vista"), &Relieve::niebla);
	ClassDB::bind_method(D_METHOD("tiempos"), &Relieve::tiempos);

	const StringName clase = get_class_static();
	const struct { const char *nombre; int valor; } constantes[] = {
		{ "LADO", LADO }, { "POR_CELDA", POR_CELDA }, { "MUESTRAS", N }, { "SECTOR", SECTOR }, { "SECTORES", SECTORES },
		{ "SECTOR_ROCA", SECTOR_ROCA }, { "SECTORES_ROCA", SECTORES_ROCA }, { "AGUA", AGUA }, { "LLANO", LLANO },
		{ "MESETA", MESETA }, { "COLINA", COLINA }, { "RAMPA", RAMPA }, { "ALTURAS", ALTURAS }, { "MASCARAS", MASCARAS },
		{ "ZONAS", ZONAS }, { "EDIFICIO", EDIFICIO }, { "PUEBLO", PUEBLO }, { "PUERTO", PUERTO }, { "TIRADO", TIRADO }, { "DE_YESO", DE_YESO },
		{ "CON_ARENA", CON_ARENA }, { "FUERTE", FUERTE }, { "GUARIDA", GUARIDA }, { "YACIMIENTO", YACIMIENTO }, { "LINDE", LINDE }, { "MAR", MAR }, { "EN_RAMPA", EN_RAMPA },
	};
	for (const auto &c : constantes) {
		ClassDB::bind_integer_constant(clase, "", c.nombre, c.valor);
	}
}
