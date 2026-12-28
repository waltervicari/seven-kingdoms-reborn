// Ruido suave en mosaico, igual en todas partes para la misma semilla: es sólo aspecto, nunca toca la simulación.
// Es el mismo que usa arte/terreno/comun.py (Perlin de 4 octavas), en una tabla que se arma una vez. GPL-3.0-or-later.
#pragma once

#include <math.h>
#include <stdint.h>

#include <vector>

static inline float tope(float v, float a, float b) { return v < a ? a : (v > b ? b : v); }
static inline float mezclar(float a, float b, float t) { return a + (b - a) * t; }
// Escalón suave de a hacia b; si a es mayor que b, baja en vez de subir
static inline float suave(float a, float b, float x) {
	float t = tope((x - a) / (b - a), 0.f, 1.f);
	return t * t * (3.f - 2.f * t);
}

static inline uint32_t mezcla32(uint32_t h) {
	h ^= h >> 16; h *= 0x7feb352dU;
	h ^= h >> 15; h *= 0x846ca68bU;
	return h ^ h >> 16;
}

// Azar que depende sólo de un lugar y un número de orden
struct Azar {
	uint32_t estado;
	explicit Azar(uint32_t a, uint32_t b = 0, uint32_t c = 0) : estado(mezcla32(a * 0x9e3779b1U ^ mezcla32(b * 0x85ebca77U ^ mezcla32(c + 0x165667b1U)))) {}
	uint32_t entero() { return mezcla32(estado += 0x9e3779b9U); }
	float uno() { return (entero() >> 8) * (1.f / 16777216.f); }
	float entre(float a, float b) { return a + (b - a) * uno(); }
};

class Ruido {
public:
	static const Ruido &tabla() {
		static const Ruido unico;
		return unico;
	}

	// ciclos cada 96 casilleros, como r_() de arte/terreno/mundo.py; x, z en casilleros. De -1 a 1, más o menos
	float operator()(float x, float z, float ciclos, int semilla) const {
		uint32_t h = mezcla32(semilla * 2654435761U);
		float k = ciclos * (ONDA / 96.f);
		return leer(x * k + (h & 511), z * k + (h >> 9 & 511));
	}
	// Lo mismo, repartido parejo entre 0 y 1
	float parejo(float x, float z, float ciclos, int semilla) const {
		return 0.5f * (1.f + erff((*this)(x, z, ciclos, semilla) / (desvio * 1.41421356f)));
	}

private:
	enum { M = 512 };
	static constexpr float ONDA = 32.f;		// texeles por ciclo de la octava más grande
	std::vector<float> v;
	float desvio;

	Ruido() : v(M * M) {
		float amplitud = 1, suma = 0;
		for (int octava = 0, celdas = M / (int)ONDA; octava < 4; octava++, celdas *= 2, amplitud *= 0.5f) {
			std::vector<float> gx(celdas * celdas), gz(celdas * celdas);
			for (int i = 0; i < celdas * celdas; i++) {
				float a = Azar(i, octava, 77).uno() * 6.2831853f;
				gx[i] = cosf(a);
				gz[i] = sinf(a);
			}
			float paso = float(celdas) / M;
			for (int z = 0; z < M; z++) {
				for (int x = 0; x < M; x++) {
					float px = x * paso, pz = z * paso;
					int xi = (int)px, zi = (int)pz;
					float fx = px - xi, fz = pz - zi;
					auto punta = [&](int dx, int dz) {
						int i = (zi + dz) % celdas * celdas + (xi + dx) % celdas;
						return gx[i] * (fx - dx) + gz[i] * (fz - dz);
					};
					float u = fx * fx * fx * (fx * (fx * 6 - 15) + 10), w = fz * fz * fz * (fz * (fz * 6 - 15) + 10);
					v[z * M + x] += amplitud * mezclar(mezclar(punta(0, 0), punta(1, 0), u), mezclar(punta(0, 1), punta(1, 1), u), w);
				}
			}
			suma += amplitud;
		}
		double cuadrados = 0;
		for (float &e : v) {
			e *= 1.5f / suma;
			cuadrados += e * e;
		}
		desvio = sqrtf(cuadrados / v.size());
	}

	float leer(float x, float z) const {
		float fx = floorf(x), fz = floorf(z);
		int i = (int)fx & (M - 1), j = (int)fz & (M - 1), i2 = (i + 1) & (M - 1), j2 = (j + 1) & (M - 1);
		fx = x - fx;
		fz = z - fz;
		return mezclar(mezclar(v[j * M + i], v[j * M + i2], fx), mezclar(v[j2 * M + i], v[j2 * M + i2], fx), fz);
	}
};
