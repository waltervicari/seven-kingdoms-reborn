// El acantilado: una pared de roca continua que sigue el borde de cada meseta. Es arte/terreno/acantilado.py (G-07)
// pasado a C++. GPL-3.0-or-later.
//
// La diferencia: allá la forma se sortea a lo largo de cada línea, y acá en cada casillero. Así, cuando se explora un
// tramo nuevo o cambia algo lejos, la roca que ya se veía queda como estaba.
#pragma once

#include <stdint.h>

#include <functional>
#include <map>
#include <vector>

struct MallaRoca {
	std::vector<float> puntos, normales, luz, filo;	// x, y, z en casilleros; luz: 0 tapado, 1 a la vista; filo: 1 arriba
	std::vector<float> cresta;						// cuánto asoma ahí la piedra por encima de la meseta, de 0 a 1: ésa no lleva tierra encima
	std::vector<float> nucleo;						// triángulos sueltos: una pared lisa adentro, que sólo hace sombra
	std::vector<int32_t> caras[3];					// enteras, a la mitad y a la cuarta parte del detalle
};

// linde (0 en la línea del borde, negativo arriba) y alto: n x n muestras. Arma sólo los sectores marcados en
// "cuales". es_paso: el camino de una rampa, donde no hay roca. se_pisa: hasta donde puede avanzar el pie. tapada: 1 donde el
// escalón es un talud de tierra y la roca queda enterrada (los costados altos de una rampa). repartir(n, f): llama a f(0..n-1), en varios hilos si quiere
std::map<int, MallaRoca> armar_acantilado(const float *linde, const float *alto, int n, int por_celda, int sector, int sectores,
		const std::vector<uint8_t> &cuales, const std::function<bool(float, float)> &es_paso, const std::function<bool(float, float)> &se_pisa,
		const std::function<float(float, float)> &tapada, const std::function<void(int, const std::function<void(int)> &)> &repartir);
