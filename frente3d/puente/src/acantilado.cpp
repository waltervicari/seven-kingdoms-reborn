// GPL-3.0-or-later
#include "acantilado.h"
#include "ruido.h"

#include <algorithm>
#include <unordered_map>

static const float PASO = 0.055f, ALCANCE = 0.54f;		// entre columnas; lo más que avanza el pie desde la línea
static const float SALTO = 0.04f;						// entre punto y punto de las líneas de salida
static const float CRESTA = 0.34f;						// lo más que asoma la piedra por encima de la meseta
enum { FUERA = 27, DENTRO = 11, CARA = 25, LABIO = 4, FILAS = CARA + LABIO };

namespace {

struct Linea {
	std::vector<float> x, z;
	bool cerrada;
};

struct Constructor {
	const float *linde, *alto;
	int n, por;

	float leer(const float *m, float x, float z) const {
		float u = tope(x * por - 0.5f, 0.f, n - 1.001f), w = tope(z * por - 0.5f, 0.f, n - 1.001f);
		int i = (int)u, j = (int)w;
		const float *p = m + int64_t(j) * n + i;
		return mezclar(mezclar(p[0], p[1], u - i), mezclar(p[n], p[n + 1], u - i), w - j);
	}

	// Líneas linde = 0 (marching squares), con lo alto siempre del mismo lado. Las que llegan al borde del mapa quedan abiertas
	// Mira sólo los casilleros marcados: una línea que sale de ahí queda cortada
	std::vector<Linea> contornos(const std::vector<uint8_t> &donde) const {
		std::unordered_map<int64_t, int64_t> sigue;
		std::vector<int64_t> llegan;
		const int celdas = n / por;
		for (int j = 0; j < n - 1; j++) {
			const float *f = linde + int64_t(j) * n;
			for (int i = 0; i < n - 1; i++) {
				if (!donde[j / por * celdas + i / por]) {
					i += por - 1 - i % por;
					continue;
				}
				const bool s[4] = { f[i] > 0, f[i + 1] > 0, f[n + i + 1] > 0, f[n + i] > 0 };
				if (s[0] == s[1] && s[1] == s[2] && s[2] == s[3]) {
					continue;
				}
				const int64_t c = (int64_t(j) * n + i) * 2;
				const int64_t lado[4] = { c, c + 3, c + int64_t(n) * 2, c + 1 };		// par: hacia el este; impar: hacia el sur
				for (int e = 0; e < 4; e++) {
					if (s[e] || !s[(e + 1) & 3]) {
						continue;		// sólo donde se entra a lo bajo
					}
					for (int k = 1; k < 4; k++) {
						int q = (e + k) & 3;
						if (s[q] && !s[(q + 1) & 3]) {
							sigue[lado[e]] = lado[q];
							llegan.push_back(lado[q]);
							break;
						}
					}
				}
			}
		}
		std::vector<Linea> lineas;
		auto punto = [&](int64_t k, Linea &l) {
			const int64_t a = k / 2, b = k & 1 ? a + n : a + 1;
			const float t = linde[a] / (linde[a] - linde[b]);
			l.x.push_back((a % n + (k & 1 ? 0 : t) + 0.5f) / por);
			l.z.push_back((a / n + (k & 1 ? t : 0) + 0.5f) / por);
		};
		auto seguir = [&](int64_t k, bool cerrada) {
			Linea l;
			l.cerrada = cerrada;
			for (;;) {
				punto(k, l);
				auto it = sigue.find(k);
				if (it == sigue.end()) {
					break;
				}
				k = it->second;
				sigue.erase(it);
			}
			if (cerrada) {
				l.x.pop_back();		// volvió al principio
				l.z.pop_back();
			}
			if (l.x.size() > 12) {
				lineas.push_back(l);
			}
		};
		// primero las abiertas: empiezan en un lado al que no llega nadie
		std::sort(llegan.begin(), llegan.end());
		std::vector<int64_t> puntas;
		for (const auto &p : sigue) {
			if (!std::binary_search(llegan.begin(), llegan.end(), p.first)) {
				puntas.push_back(p.first);
			}
		}
		std::sort(puntas.begin(), puntas.end());
		for (int64_t k : puntas) {
			seguir(k, false);
		}
		// las cerradas, siempre en el mismo orden y desde el mismo lugar
		std::vector<int64_t> resto;
		for (const auto &p : sigue) {
			resto.push_back(p.first);
		}
		std::sort(resto.begin(), resto.end());
		for (int64_t k : resto) {
			if (sigue.count(k)) {
				seguir(k, true);
			}
		}
		return lineas;
	}
};

// Un tramo de línea, con columnas de más a cada lado para que lo que pasa en la punta no se note
struct Pared {
	int n;					// columnas
	float ds;				// entre columnas
	std::vector<float> x, z;
	std::vector<float> avance;		// CARA x n

	int col(int i) const {
		return std::min(std::max(i, 0), n - 1);
	}
};

static void alisar(std::vector<float> &v, int vueltas, bool cerrada) {
	const int n = v.size();
	for (int k = 0; k < vueltas; k++) {
		const std::vector<float> a = v;
		for (int i = 0; i < n; i++) {
			const float antes = i ? a[i - 1] : cerrada ? a[n - 1] : a[0], despues = i < n - 1 ? a[i + 1] : cerrada ? a[0] : a[n - 1];
			v[i] = (antes + 2 * a[i] + despues) / 4;
		}
	}
}

// El alto de cada fila de la cara: 0 al pie, 1 arriba; las dos primeras van enterradas
static float fila_v(int f) {
	return f == 0 ? -0.16f : f == 1 ? -0.06f : 0.02f + 0.98f * (f - 2) / (CARA - 3);
}

// Un bloque de monte: el frente y los costados son planos; es lo que queda al partirse la piedra
static void masa(Pared &p, float medio, float w, float hasta, float desde, float sale, float tumba, Azar &r) {
	const int alcance = int((w * 2.2f + 0.1f) / p.ds);
	const float inclina = r.entre(-0.28f, 0.28f), i1 = r.entre(1.3f, 3.2f), i2 = r.entre(1.3f, 3.2f), i3 = r.entre(0.9f, 2.2f), i4 = r.entre(-0.5f, 0.5f);
	const float t = hasta * 1.2f, b = desde * 1.2f;
	float chanfle[3][4];
	for (auto &k : chanfle) {
		float g = r.entre(0, 6.2831853f);
		k[0] = r.entre(0.5f, 1.3f);
		k[1] = r.entre(0.55f, 0.95f);
		k[2] = cosf(g);
		k[3] = sinf(g);
	}
	for (int i = -alcance; i <= alcance; i++) {
		int q = (int)floorf(medio) + i;
		if (q < 0 || q >= p.n) {
			continue;
		}
		const float a = (q + 0.5f - medio) * p.ds;
		float *d = &p.avance[q];
		for (int f = 0; f < CARA; f++) {
			const float h = fila_v(f) * 1.2f;
			float s = sale + inclina * a - tumba * (h - b);
			s = std::min(s, sale + i1 * (w - a));
			s = std::min(s, sale + i2 * (w + a));
			s = std::min(s, sale + i3 * (t - h) + i4 * a);
			for (const auto &k : chanfle) {
				s = std::min(s, sale + k[0] * (k[1] * w - a * k[2] - (h - (t + b) / 2) * k[3]));
			}
			d[f * p.n] = std::max(d[f * p.n], s);
		}
	}
}

// Cuánto avanza la roca en cada punto de la cara
static void esculpir(Pared &p, std::vector<float> &veta, std::vector<float> &grieta) {
	const Ruido &ruido = Ruido::tabla();
	const int n = p.n;
	for (int f = 0; f < CARA; f++) {
		const float fondo = 0.045f + 0.19f * powf(tope(1 - fila_v(f), 0, 1.2f), 1.1f);
		for (int i = 0; i < n; i++) {
			p.avance[f * n + i] = fondo + 0.04f * ruido(p.x[i], p.z[i], 107, 201);
		}
	}

	// los tramos de la línea dentro de cada casillero, y en cada uno, lo que le tocó
	auto lugar = [&](int i) { return (int)floorf(p.z[i]) * 4096 + (int)floorf(p.x[i]); };
	struct Grieta {
		float medio, tuerce, desde, largo;
		int alcance;
	};
	std::vector<Grieta> grietas;
	for (int a = 0, k; a < n; a += k) {
		for (k = 1; a + k < n && lugar(a + k) == lugar(a);) {
			k++;
		}
		Azar r(lugar(a), 700);
		const float largo = k * p.ds;
		for (int m = int(largo * 0.95f + r.uno()); m > 0; m--) {		// contrafuertes, de punta a punta
			float donde = a + r.uno() * k, w = r.entre(0.34f, 0.82f), hasta = r.uno() < 0.38f ? r.entre(0.62f, 0.85f) : r.entre(0.95f, 1.12f);
			float sale = r.entre(0.20f, ALCANCE - 0.04f), tumba = r.entre(0.10f, 0.34f);
			masa(p, donde, w, hasta, 0, sale, tumba, r);
		}
		for (int m = int(largo * 1.9f + r.uno()); m > 0; m--) {			// masas medianas, a cualquier altura
			float donde = a + r.uno() * k, desde = r.entre(-0.1f, 0.62f), w = r.entre(0.14f, 0.36f), alto = r.entre(0.25f, 0.55f);
			float sale = r.entre(0.20f, 0.44f) * (1 - 0.45f * desde), tumba = r.entre(0.05f, 0.35f);
			masa(p, donde, w, desde + alto, desde, sale, tumba, r);
		}
		for (int m = int(largo * 1.5f + r.uno()); m > 0; m--) {			// derrumbe: bloques sueltos al pie
			float donde = a + r.uno() * k, w = r.entre(0.08f, 0.20f), hasta = r.entre(0.10f, 0.26f), sale = r.entre(0.36f, ALCANCE), tumba = r.entre(0.1f, 0.5f);
			masa(p, donde, w, hasta, -0.1f, sale, tumba, r);
		}
		for (int m = int(largo * 1.3f + r.uno()); m > 0; m--) {
			float g = (r.uno() + r.uno() + r.uno() - 1.5f) * 0.70f;		// casi todas derechas
			float desde = r.entre(0, 0.7f), l = r.entre(0.3f, 0.8f);
			grietas.push_back({ a + r.uno() * k, g, desde, l, int((fabsf(g) * 0.7f + 0.16f) / p.ds) + 1 });
		}
	}

	// capas: la misma veta cruza todas las masas del mapa, inclinada y con espesores desparejos
	float cortes[14], corre[14], marca[14], hasta = -0.4f;
	Azar rc(5, 5, 5);
	for (int k = 0; k < 14; k++) {
		cortes[k] = hasta += rc.entre(0.07f, 0.30f);
		corre[k] = rc.entre(-0.045f, 0.045f);
		marca[k] = rc.entre(0.3f, 1);
	}
	for (int i = 0; i < n; i++) {
		const float cae = ruido(p.x[i], p.z[i], 28, 202) * 0.16f + ruido(p.x[i], p.z[i], 87, 203) * 0.035f;
		for (int f = 0; f < CARA; f++) {
			const float v = fila_v(f), q = v * 1.2f + cae;
			float capa = 0, ve = 0;
			for (int k = 0; k < 14; k++) {
				const float d = q - cortes[k];
				if (d < -0.07f) {
					break;
				}
				capa = mezclar(capa, corre[k], suave(-0.018f, 0.018f, d));
				if (d < 0.07f) {
					ve = std::max(ve, expf(-d * d / (0.022f * 0.022f)) * marca[k]);
				}
			}
			float &d = p.avance[f * n + i];
			d += (capa - 0.022f * ve) * suave(-0.02f, 0.10f, v) * suave(0.05f, 0.16f, d);
			veta[f * n + i] = ve;
		}
	}
	for (const Grieta &g : grietas) {
		for (int i = -g.alcance; i <= g.alcance; i++) {
			int q = (int)floorf(g.medio) + i;
			if (q < 0 || q >= n) {
				continue;
			}
			for (int f = 0; f < CARA; f++) {
				const float v = fila_v(f), a = (q + 0.5f - g.medio) * p.ds - g.tuerce * (v - 0.5f) - 0.05f * sinf(v * 9 + g.desde * 20);
				float &e = grieta[f * n + q];
				e = std::max(e, expf(-a * a / (0.032f * 0.032f)) * suave(g.desde - 0.05f, g.desde + 0.08f, v) * suave(g.desde + g.largo + 0.05f, g.desde + g.largo - 0.08f, v));
			}
		}
	}
	for (int f = 0; f < CARA; f++) {
		const float v = fila_v(f) * 1.2f;
		for (int i = 0; i < n; i++) {
			float &d = p.avance[f * n + i];
			d -= 0.085f * grieta[f * n + i] * suave(0.05f, 0.2f, d);
			d += 0.036f * ruido(p.x[i] + v * 1.7f, p.z[i] - v * 1.3f, 290, 204) + 0.022f * ruido(p.x[i] - v * 1.1f, p.z[i] - v * 1.9f, 740, 205);
			d = tope(d, 0, ALCANCE + 0.06f);
		}
	}
}

// Promedio de la vecindad en la cara: a columnas y b filas
static std::vector<float> borronear(const Pared &p, int a, int b) {
	const int n = p.n;
	std::vector<float> s(CARA * n), r(CARA * n);
	std::vector<float> k(2 * a + 1), q(2 * b + 1);
	float suma = 0;
	for (int i = 0; i <= 2 * a; i++) {
		k[i] = expf(-float(i * i) / (a * a));
		suma += i ? 2 * k[i] : k[i];
	}
	for (int f = 0; f < CARA; f++) {
		for (int i = 0; i < n; i++) {
			float t = p.avance[f * n + i] * k[0];
			for (int e = 1; e <= 2 * a; e++) {
				t += (p.avance[f * n + p.col(i - e)] + p.avance[f * n + p.col(i + e)]) * k[e];
			}
			s[f * n + i] = t / suma;
		}
	}
	suma = 0;
	for (int i = 0; i <= 2 * b; i++) {
		q[i] = expf(-float(i * i) / (b * b));
		suma += i ? 2 * q[i] : q[i];
	}
	for (int f = 0; f < CARA; f++) {
		for (int e = -2 * b; e <= 2 * b; e++) {
			const float *o = &s[std::min(std::max(f + e, 0), CARA - 1) * n];
			const float w = q[abs(e)] / suma;
			for (int i = 0; i < n; i++) {
				r[f * n + i] += o[i] * w;
			}
		}
	}
	return r;
}

enum { MARGEN = 64 };		// columnas de más a cada lado de un tramo: más que el bloque más ancho

// Las columnas [desde, desde + cuantas] de una línea, sumadas a la malla de su sector
void armar_tramo(const Constructor &c, const Linea &l, float ds, int desde, int cuantas, const std::function<bool(float, float)> &es_paso,
		const std::function<bool(float, float)> &se_pisa, const std::function<float(float, float)> &tapada, MallaRoca &malla) {
	const Ruido &ruido = Ruido::tabla();
	const int total = l.x.size();
	const int a = l.cerrada ? desde - MARGEN : std::max(desde - MARGEN, 0);
	const int b = l.cerrada ? desde + cuantas + MARGEN : std::min(desde + cuantas + MARGEN, total - 1);
	const int n = b - a + 1;
	Pared p = { n, ds, std::vector<float>(n), std::vector<float>(n), std::vector<float>(CARA * n) };
	for (int i = 0; i < n; i++) {
		const int k = ((a + i) % total + total) % total;
		p.x[i] = l.x[k];
		p.z[i] = l.z[k];
	}

	// líneas de salida: siguen el campo, así no se cruzan ni en las esquinas de adentro
	std::vector<float> fx(FUERA * n), fz(FUERA * n), dx(DENTRO * n), dz(DENTRO * n);
	std::vector<float> tope_d(n, 9.f), arriba(n), pie(n);
	for (int i = 0; i < n; i++) {
		auto trazar = [&](std::vector<float> &vx, std::vector<float> &vz, int pasos, float signo) {
			float x = p.x[i], z = p.z[i];
			for (int k = 0; k < pasos; k++) {
				vx[k * n + i] = x;
				vz[k * n + i] = z;
				const float e = 0.27f;
				float gx = c.leer(c.linde, x + e, z) - c.leer(c.linde, x - e, z), gz = c.leer(c.linde, x, z + e) - c.leer(c.linde, x, z - e);
				const float g = signo * SALTO / (hypotf(gx, gz) + 1e-5f);
				x += gx * g;
				z += gz * g;
			}
		};
		trazar(fx, fz, FUERA, 1);
		trazar(dx, dz, DENTRO, -1);
		for (int k = 0; k < FUERA; k++) {
			if (es_paso(fx[k * n + i], fz[k * n + i]) || se_pisa(fx[k * n + i], fz[k * n + i])) {
				tope_d[i] = std::max(k * SALTO - 0.03f, 0.02f);
				break;
			}
		}
	}
	{
		const std::vector<float> antes = tope_d;
		for (int i = 0; i < n; i++) {
			for (int k = -3; k <= 3; k++) {
				tope_d[i] = std::min(tope_d[i], antes[p.col(i + k)]);
			}
		}
	}
	for (int i = 0; i < n; i++) {
		arriba[i] = c.leer(c.alto, dx[4 * n + i], dz[4 * n + i]);
		static const int lejos[4] = { 13, 17, 21, 25 }, cerca[4] = { 8, 11, 13, 13 };
		pie[i] = 99;
		for (int k : tope_d[i] < 1 ? cerca : lejos) {
			pie[i] = std::min(pie[i], c.leer(c.alto, fx[k * n + i], fz[k * n + i]));
		}
	}
	alisar(arriba, 3, false);
	alisar(pie, 3, false);

	std::vector<float> veta(CARA * n), grieta(CARA * n);
	esculpir(p, veta, grieta);
	for (int f = 0; f < CARA; f++) {
		for (int i = 0; i < n; i++) {
			float &d = p.avance[f * n + i];
			d = std::min(d * powf(tope((arriba[i] - pie[i]) / 1.05f, 0.15f, 1), 0.6f), tope_d[i]);
		}
	}
	const std::vector<float> fino = borronear(p, 4, 3), ancho = borronear(p, 10, 6);

	// los puntos: la cara, y arriba el labio, que se mete bajo el suelo de la meseta
	std::vector<float> P(FILAS * n * 3), luz(FILAS * n), hay(n), cresta(FILAS * n);
	for (int i = 0; i < n; i++) {
		const float h = arriba[i] - pie[i];
		// por la cabeza de una rampa la línea cruza sin roca, y en sus costados altos queda abajo de la tierra
		hay[i] = es_paso(p.x[i], p.z[i]) ? 0 : suave(0.10f, 0.42f, h) * (1 - tapada(p.x[i], p.z[i]));
		// Desde el lado alto la pared no se ve: lo que dice que ahí se corta es la piedra que asoma en el filo, en bloques, como en los dibujos del original.
		// Nunca falta: un hueco parecería un paso. Entera donde el risco baja para el norte, que es el que se mira desde atrás; donde se ve la cara, poca, que no tape la meseta
		const float al_sur = (fz[10 * n + i] - fz[i]) / (hypotf(fx[10 * n + i] - fx[i], fz[10 * n + i] - fz[i]) + 1e-5f);
		const float bloque = ruido.parejo(p.x[i], p.z[i], 150, 208), rota = ruido.parejo(p.x[i], p.z[i], 40, 209);
		const float asoma = CRESTA * hay[i] * mezclar(1, 0.30f, suave(-0.35f, 0.55f, al_sur)) * mezclar(0.45f, 1, suave(0.06f, 0.22f, rota))
				* (0.42f + 0.22f * suave(0.30f, 0.38f, bloque) + 0.36f * suave(0.62f, 0.69f, bloque));
		const float corona = 0.030f * ruido(p.x[i], p.z[i], 192, 206) + 0.030f * ruido(p.x[i], p.z[i], 565, 207) - 0.005f + asoma;
		const float gorda = 0.75f + 0.45f * ruido.parejo(p.x[i], p.z[i], 110, 210);
		for (int f = 0; f < CARA; f++) {
			const int k = f * n + i;
			const float d = p.avance[k], v = fila_v(f);
			const float t = tope(d / SALTO, 0, FUERA - 1.001f);
			const int e = (int)t;
			P[k * 3] = mezclar(fx[e * n + i], fx[(e + 1) * n + i], t - e);
			P[k * 3 + 1] = pie[i] + v * (h + corona) - (1 - hay[i]) * 0.35f;
			P[k * 3 + 2] = mezclar(fz[e * n + i], fz[(e + 1) * n + i], t - e);
			float o = tope(1 - 3.4f * std::max(fino[k] - d, 0.f) - 1.6f * std::max(ancho[k] - d, 0.f), 0.18f, 1);
			o *= 1 - 0.35f * veta[k] * suave(0.02f, 0.1f, v) - 0.35f * grieta[k];
			luz[k] = std::max(o, 0.f) * mezclar(0.55f, 1, suave(-0.02f, 0.42f, v));
			cresta[k] = asoma / CRESTA * suave(0.80f, 0.94f, v);
		}
		static const struct { float paso, baja, corona, luz; } labio[LABIO] = { { 1.4f, 0.f, 1.06f, 1 }, { 4, 0.01f, 0.90f, 1 }, { 6.2f, 0.03f, 0.42f, 0.80f }, { 8.2f, 0.20f, 0.3f, 0.55f } };
		for (int f = 0; f < LABIO; f++) {
			const float paso = std::min(labio[f].paso * gorda, DENTRO - 1.001f);
			const int k = (CARA + f) * n + i, e = (int)paso, q = e * n + i;
			const float x = mezclar(dx[q], dx[q + n], paso - e), z = mezclar(dz[q], dz[q + n], paso - e);
			P[k * 3] = x;
			P[k * 3 + 1] = c.leer(c.alto, x, z) + corona * labio[f].corona - labio[f].baja - (1 - hay[i]) * 0.35f;
			P[k * 3 + 2] = z;
			luz[k] = mezclar(1, labio[f].luz, asoma / CRESTA);
			cresta[k] = asoma / CRESTA;
		}
	}

	// normales, hacia afuera de la roca
	std::vector<float> N(FILAS * n * 3);
	double lado_bueno = 0;
	for (int f = 0; f < FILAS - 1; f++) {
		for (int i = 0; i < n - 1; i++) {
			const int v[4] = { f * n + i, f * n + i + 1, (f + 1) * n + i + 1, (f + 1) * n + i };
			const float *A = &P[v[0] * 3], *B = &P[v[1] * 3], *C = &P[v[2] * 3], *D = &P[v[3] * 3];
			const float q[3] = { C[0] - A[0], C[1] - A[1], C[2] - A[2] }, w[3] = { D[0] - B[0], D[1] - B[1], D[2] - B[2] };
			const float g[3] = { q[1] * w[2] - q[2] * w[1], q[2] * w[0] - q[0] * w[2], q[0] * w[1] - q[1] * w[0] };
			for (int o : v) {
				for (int e = 0; e < 3; e++) {
					N[o * 3 + e] += g[e];
				}
			}
			lado_bueno += g[0] * (fx[10 * n + i] - fx[i]) + g[2] * (fz[10 * n + i] - fz[i]);
		}
	}
	const float signo = lado_bueno < 0 ? -1.f : 1.f;
	for (size_t i = 0; i < N.size(); i += 3) {
		const float g = signo / (sqrtf(N[i] * N[i] + N[i + 1] * N[i + 1] + N[i + 2] * N[i + 2]) + 1e-12f);
		N[i] *= g;
		N[i + 1] *= g;
		N[i + 2] *= g;
	}

	std::vector<int32_t> num(FILAS * n, -1);		// número de cada punto en la malla del sector
	auto punto = [&](int k) {
		if (num[k] < 0) {
			num[k] = malla.puntos.size() / 3;
			malla.puntos.insert(malla.puntos.end(), &P[k * 3], &P[k * 3] + 3);
			malla.normales.insert(malla.normales.end(), &N[k * 3], &N[k * 3] + 3);
			malla.luz.push_back(luz[k]);
			malla.cresta.push_back(cresta[k]);
			malla.filo.push_back(k / n < CARA ? suave(0.70f, 1.f, fila_v(k / n)) : 1.f);
		}
		return num[k];
	};
	// una columna de más: el sector de al lado pudo haberse hecho en otro momento, con las columnas corridas
	const int primera = desde - a, ultima = std::min(primera + cuantas + 1, n - 1);
	for (int i = primera; i < ultima; i += 4) {
		const int i2 = std::min(i + 4, ultima);
		if (hay[i] + hay[i2] <= 0.02f) {
			continue;
		}
		float q[4][3];
		for (int e = 0; e < 4; e++) {
			const int k = e & 1 ? i2 : i;
			q[e][0] = dx[6 * n + k];
			q[e][1] = e < 2 ? pie[k] - 0.3f : arriba[k] - 0.08f - (1 - hay[k]) * 0.5f;
			q[e][2] = dz[6 * n + k];
		}
		for (int e : { 0, 1, 2, 1, 3, 2 }) {
			malla.nucleo.insert(malla.nucleo.end(), q[e], q[e] + 3);
		}
	}
	for (int nivel = 0; nivel < 3; nivel++) {
		const int salto = 1 << nivel;
		for (int i = primera; i < ultima; i += salto) {
			const int i2 = std::min(i + salto, ultima);
			if (hay[i] + hay[i2] <= 0.02f) {
				continue;
			}
			for (int f = 0; f < FILAS - 1;) {
				const int f2 = std::min(f + salto, FILAS - 1);
				const int v[4] = { f * n + i, f * n + i2, f2 * n + i2, f2 * n + i };
				const float *A = &P[v[0] * 3], *B = &P[v[1] * 3], *C = &P[v[2] * 3], *D = &P[v[3] * 3];
				// la diagonal, por donde menos se quiebra
				const float ac = (A[0] - C[0]) * (A[0] - C[0]) + (A[1] - C[1]) * (A[1] - C[1]) + (A[2] - C[2]) * (A[2] - C[2]);
				const float bd = (B[0] - D[0]) * (B[0] - D[0]) + (B[1] - D[1]) * (B[1] - D[1]) + (B[2] - D[2]) * (B[2] - D[2]);
				static const int corta[6] = { 0, 1, 2, 0, 2, 3 }, larga[6] = { 0, 1, 3, 1, 2, 3 };
				const int *t = ac <= bd ? corta : larga;
				for (int k = 0; k < 6; k += 3) {
					// para Godot el frente es el que gira como el reloj, al revés que la normal
					malla.caras[nivel].push_back(punto(v[t[k]]));
					malla.caras[nivel].push_back(punto(v[t[k + (signo > 0 ? 2 : 1)]]));
					malla.caras[nivel].push_back(punto(v[t[k + (signo > 0 ? 1 : 2)]]));
				}
				f = f2;
			}
		}
	}
}

} // namespace

std::map<int, MallaRoca> armar_acantilado(const float *linde, const float *alto, int lado, int por_celda, int sector, int sectores,
		const std::vector<uint8_t> &cuales, const std::function<bool(float, float)> &es_paso, const std::function<bool(float, float)> &se_pisa,
		const std::function<float(float, float)> &tapada, const std::function<void(int, const std::function<void(int)> &)> &repartir) {
	const Constructor c = { linde, alto, lado, por_celda };
	std::vector<Linea> lineas;		// con columnas parejas
	std::vector<float> entre;
	struct Tramo {
		int linea, desde, cuantas;
	};
	std::map<int, std::vector<Tramo>> por_sector;
	// los sectores que hay que hacer, y lo que influye en ellos desde al lado
	const int celdas = lado / por_celda, borde = 6;
	std::vector<uint8_t> donde(celdas * celdas);
	for (int s = 0; s < sectores * sectores; s++) {
		if (cuales[s]) {
			const int x = s % sectores * sector, z = s / sectores * sector;
			for (int j = std::max(z - borde, 0); j < std::min(z + sector + borde, celdas); j++) {
				for (int i = std::max(x - borde, 0); i < std::min(x + sector + borde, celdas); i++) {
					donde[j * celdas + i] = 1;
				}
			}
		}
	}
	for (const Linea &l : c.contornos(donde)) {
		const int m = l.x.size();
		std::vector<float> largo(1, 0.f);
		for (int i = 1; i < m + (l.cerrada ? 1 : 0); i++) {
			largo.push_back(largo.back() + hypotf(l.x[i % m] - l.x[i - 1], l.z[i % m] - l.z[i - 1]));
		}
		const int n = int(largo.back() / PASO);
		if (n < 24) {
			continue;
		}
		Linea p = { std::vector<float>(n), std::vector<float>(n), l.cerrada };
		const float ds = largo.back() / n;
		for (int i = 0, k = 0; i < n; i++) {
			const float s = (l.cerrada ? i : i + 0.5f) * ds;
			while (k + 2 < (int)largo.size() && largo[k + 1] < s) {
				k++;
			}
			const float t = tope((s - largo[k]) / std::max(largo[k + 1] - largo[k], 1e-6f), 0, 1);
			p.x[i] = mezclar(l.x[k], l.x[(k + 1) % m], t);
			p.z[i] = mezclar(l.z[k], l.z[(k + 1) % m], t);
		}
		alisar(p.x, 2, p.cerrada);
		alisar(p.z, 2, p.cerrada);
		auto su_sector = [&](int i) {
			return std::min(std::max(int(p.z[i]) / sector, 0), sectores - 1) * sectores + std::min(std::max(int(p.x[i]) / sector, 0), sectores - 1);
		};
		for (int i = 0, k; i < n; i += k) {
			for (k = 1; i + k < n && su_sector(i + k) == su_sector(i);) {
				k++;
			}
			if (cuales[su_sector(i)]) {
				por_sector[su_sector(i)].push_back({ (int)lineas.size(), i, k });
			}
		}
		lineas.push_back(p);
		entre.push_back(ds);
	}
	std::map<int, MallaRoca> mallas;
	std::vector<std::pair<const std::vector<Tramo> *, MallaRoca *>> trabajos;
	for (const auto &s : por_sector) {
		trabajos.push_back({ &s.second, &mallas[s.first] });
	}
	repartir(trabajos.size(), [&](int i) {
		for (const Tramo &t : *trabajos[i].first) {
			armar_tramo(c, lineas[t.linea], entre[t.linea], t.desde, t.cuantas, es_paso, se_pisa, tapada, *trabajos[i].second);
		}
	});
	return mallas;
}
