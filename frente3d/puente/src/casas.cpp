// GPL-3.0-or-later
#include "casas.h"

#include <godot_cpp/core/class_db.hpp>
#include <godot_cpp/variant/dictionary.hpp>

#include <algorithm>
#include <vector>

using namespace godot;

static const double AIRE[2] = { -0.02, 0.0 };		// el que queda entre dos: abajo, donde pasa un gato, y entre los aleros, que se tocan

struct Casa {
	Vector2 d, x, z, c[2], m[2], va;
	bool nueva;
};

static std::vector<Casa> leer(const Array &casas) {
	std::vector<Casa> r(casas.size());
	for (size_t i = 0; i < r.size(); i++) {
		const Dictionary de = casas[i];
		const Array c = de["c"], m = de["m"];
		r[i] = { de["d"], de["x"], de["z"], { c[0], c[1] }, { m[0], m[1] }, de["va"], de["nueva"] };
	}
	return r;
}

// Para dónde y cuánto habría que correr a para que no pise a b, en la altura en que más se pisan. Cero: no se pisan
static Vector2 empuje(const Casa &a, const Casa &b) {
	Vector2 r;
	for (int capa = 0; capa < 2; capa++) {
		const Vector2 ma = a.m[capa], mb = b.m[capa];
		if (ma == Vector2() || mb == Vector2()) {
			continue;
		}
		const Vector2 d = a.c[capa] + a.va - b.c[capa] - b.va;
		double menos = INFINITY;
		Vector2 eje;
		for (const Vector2 &e : { a.x, a.z, b.x, b.z }) {
			const double pisa = Math::abs((double)a.x.dot(e)) * ma.x + Math::abs((double)a.z.dot(e)) * ma.y + Math::abs((double)b.x.dot(e)) * mb.x
					+ Math::abs((double)b.z.dot(e)) * mb.y - Math::abs((double)d.dot(e));
			if (pisa < menos - 0.0001) {
				menos = pisa;
				eje = d.dot(e) >= 0 ? e : -e;
			}
		}
		if (menos - AIRE[capa] > r.length()) {
			r = eje * (real_t)(menos - AIRE[capa]);
		}
	}
	return r;
}

PackedInt32Array Casas::vecinas(const Array &casas) {
	PackedInt32Array r;
	std::vector<Vector2> d(casas.size());
	for (size_t i = 0; i < d.size(); i++) {
		const Dictionary esta = casas[i];
		d[i] = esta["d"];
		for (size_t j = 0; j < i; j++) {
			if ((double)d[i].distance_to(d[j]) < 1.9) {
				r.push_back(i);
				r.push_back(j);
			}
		}
	}
	return r;
}

PackedFloat64Array Casas::empujes(const Array &casas, const PackedInt32Array &pares) {
	const std::vector<Casa> c = leer(casas);
	PackedFloat64Array r;
	for (int i = 0; i + 1 < pares.size(); i += 2) {
		r.push_back(empuje(c[pares[i]], c[pares[i + 1]]).length());
	}
	return r;
}

void Casas::apartar(const Array &casas, const PackedInt32Array &pares, double tope) {
	std::vector<Casa> c = leer(casas);
	for (int vuelta = 0; vuelta < 8; vuelta++) {
		bool listo = true;
		for (int i = 0; i + 1 < pares.size(); i += 2) {
			Casa &a = c[pares[i]], &b = c[pares[i + 1]];
			if (!a.nueva && !b.nueva) {
				continue;
			}
			Vector2 q = empuje(a, b);
			if (q == Vector2()) {
				continue;
			}
			listo = false;
			q *= a.nueva && b.nueva ? 0.5f : 1.f;
			if (a.nueva) {
				a.va = (a.va + q).limit_length(tope);
			}
			if (b.nueva) {
				b.va = (b.va - q).limit_length(tope);
			}
		}
		if (listo) {
			break;
		}
	}
	for (size_t i = 0; i < c.size(); i++) {
		if (c[i].nueva) {
			Dictionary esta = casas[i];
			esta["va"] = c[i].va;
		}
	}
}

double Casas::encima(const Array &casas, const PackedInt32Array &pares) {
	const std::vector<Casa> c = leer(casas);
	double r = 0;
	for (int i = 0; i + 1 < pares.size(); i += 2) {
		r += std::max((double)empuje(c[pares[i]], c[pares[i + 1]]).length() - 0.01, 0.0);
	}
	return r;
}

Array Casas::plantas(const PackedVector3Array &caras, const PackedFloat64Array &alturas) {
	Array r;
	const Vector3 *v = caras.ptr();
	for (int capa = 0; capa + 1 < alturas.size(); capa++) {
		const double desde = alturas[capa], hasta = alturas[capa + 1];
		Vector2 a(INFINITY, INFINITY), b(-INFINITY, -INFINITY);
		auto suma = [&](const Vector3 &p) {
			a = Vector2(std::min(a.x, p.x), std::min(a.y, p.z));
			b = Vector2(std::max(b.x, p.x), std::max(b.y, p.z));
		};
		for (int k = 0; k + 2 < caras.size(); k += 3) {
			for (int j = 0; j < 3; j++) {		// cada lado del triángulo, la parte que cae en esta altura
				Vector3 p = v[k + j], q = v[k + (j + 1) % 3];
				if (std::max(p.y, q.y) < desde || std::min(p.y, q.y) > hasta) {
					continue;
				}
				if (p.y < desde || p.y > hasta) {
					p = p.lerp(q, (std::clamp((double)p.y, desde, hasta) - p.y) / ((double)q.y - p.y));
				}
				suma(p);
				if (q.y < desde || q.y > hasta) {
					q = p.lerp(q, (std::clamp((double)q.y, desde, hasta) - p.y) / ((double)q.y - p.y));
					suma(q);
				}
			}
		}
		r.push_back(b.x >= a.x ? Rect2(a, b - a) : Rect2());
	}
	return r;
}

void Casas::_bind_methods() {
	ClassDB::bind_static_method("Casas", D_METHOD("plantas", "caras", "alturas"), &Casas::plantas);
	ClassDB::bind_static_method("Casas", D_METHOD("vecinas", "casas"), &Casas::vecinas);
	ClassDB::bind_static_method("Casas", D_METHOD("empujes", "casas", "pares"), &Casas::empujes);
	ClassDB::bind_static_method("Casas", D_METHOD("apartar", "casas", "pares", "tope"), &Casas::apartar);
	ClassDB::bind_static_method("Casas", D_METHOD("encima", "casas", "pares"), &Casas::encima);
}
