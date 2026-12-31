// Relieve: el suelo en 3D de una partida, a partir de las capas de la foto. GPL-3.0-or-later.
//
//	var r := Relieve.new()
//	var sectores := r.actualizar(sim.capa(Simulacion.CAPA_SUELO), sim.capa(Simulacion.CAPA_COSAS),
//			sim.capa(Simulacion.CAPA_ALTURA), huellas, arboles)		# los de 8x8 casilleros que cambiaron: z*25 + x
//	var y := r.altura(x, z)
//
// Es el generador de la propuesta de estilo (arte/terreno/mundo.py y acantilado.py) pasado a C++, porque acá el mapa
// recién se conoce al empezar la partida y cambia mientras se juega. Lo que allá se dibuja a mano, acá sale de los
// casilleros: agua, meseta, colina (el acantilado) y rampas son los de la simulación, uno por uno; la capa ALTURA
// sólo da las lomas del llano, porque el juego corre las mesetas un casillero al norte después de guardarla.
//
// Coordenadas: 1 casillero = 1 unidad, con el medio del mapa en (0, 0). x al este, z al sur.
// No sabe nada de la simulación: recibe arreglos. Lo desconocido (0) se continúa con lo que tiene al lado.
#pragma once

#include <godot_cpp/classes/ref_counted.hpp>
#include <godot_cpp/variant/dictionary.hpp>
#include <godot_cpp/variant/packed_byte_array.hpp>
#include <godot_cpp/variant/packed_float32_array.hpp>
#include <godot_cpp/variant/packed_int32_array.hpp>

#include "acantilado.h"

#include <stdint.h>

#include <algorithm>
#include <array>
#include <future>
#include <map>
#include <vector>

class Relieve : public godot::RefCounted {
	GDCLASS(Relieve, godot::RefCounted)

public:
	enum {
		LADO = 200,				// casilleros
		POR_CELDA = 8,			// muestras por casillero
		N = LADO * POR_CELDA,
		SECTOR = 8,				// casilleros por sector del suelo
		SECTORES = LADO / SECTOR,
		SECTOR_ROCA = 16,		// los del acantilado y el decorado
		SECTORES_ROCA = (LADO + SECTOR_ROCA - 1) / SECTOR_ROCA,
	};
	enum Clase { DESCONOCIDA, AGUA, LLANO, MESETA, COLINA, RAMPA };
	// Qué es cada huella. PUERTO: mitad en el agua, no aplana. TIRADO: mineral o peñasco, no pisa el pasto. DE_YESO: pueblo sin casas todavía.
	// FUERTE: sus caminos salen del portón. GUARIDA: de Fryhtan; nadie hizo un camino hasta ahí
	// YACIMIENTO: mineral sin explotar; como TIRADO, pero con la tierra a la vista alrededor
	enum Construido { EDIFICIO, PUEBLO, PUERTO, TIRADO, DE_YESO, CON_ARENA, FUERTE, GUARIDA, YACIMIENTO };
	enum Textura { ALTURAS, MASCARAS, ZONAS };		// las de sombreadores/mundo.gdshaderinc: RGBAH, RGBA8 y RGBA8
	enum Dato { LINDE, MAR, EN_RAMPA };

	Relieve();
	~Relieve();

	// huellas: x1, z1, x2, z2 (en casilleros) y clase (Construido) de cada construcción y de lo que está tirado en el mapa.
	// arboles: x, z (casilleros, con fracción) y radio de sombra; con radio 0 no cuenta. Devuelve los sectores que cambiaron.
	// Donde cambia el relieve lo rehace ya, hasta "ya" sectores; lo demás, y la sombra de un árbol que creció, queda para continuar()
	godot::PackedInt32Array actualizar(const godot::PackedByteArray &suelo, const godot::PackedByteArray &cosas,
			const godot::PackedByteArray &alturas, const godot::PackedInt32Array &huellas, const godot::PackedFloat32Array &arboles,
			int ya = SECTORES * SECTORES);
	godot::PackedInt32Array continuar(int sectores);
	// Si de algún casillero de ahí ya se sabía qué es, la última vez que se rehízo el suelo
	bool conocido(const godot::Rect2i &h) const;
	// Un pedazo de textura entre dos, de "a" (0) a "b" (1): para que el suelo cambie de a poco
	static godot::PackedByteArray entre_dos(int cual, const godot::PackedByteArray &a, const godot::PackedByteArray &b, float cuanto);
	// Cómo eran las tres texturas de ese sector, si acaba de cambiar por algo que se construyó o que ya no está. Vacío si cambió por otra cosa (un
	// árbol, un pedazo de mapa recién descubierto), si quedó igual o si se rehizo el mapa entero
	godot::Array antes(int sector) const;
	// Lo mismo con las plantas y las piedras, que son renglones de MultiMesh (16 números cada uno). emparejar() pone los mismos renglones en los dos
	// lados: lo que está en uno solo va en el otro sin tamaño. mezclar_filas() da los del medio
	static godot::Array emparejar(const godot::PackedFloat32Array &de, const godot::PackedFloat32Array &a);
	static godot::PackedFloat32Array mezclar_filas(const godot::PackedFloat32Array &de, const godot::PackedFloat32Array &a, float cuanto);
	// De los últimos que cambiaron, en cuáles cambió la altura: ahí hay que volver a apoyar las cosas
	godot::PackedInt32Array movidos() const;

	// Los casilleros con árbol que cambiaron desde la vez anterior, de a dos números: casillero y DATO, o -1 si ya no hay
	godot::PackedInt32Array arboles_nuevos(const godot::PackedByteArray &cosas, const godot::PackedByteArray &dato);

	// La misma que dibuja el sombreador del suelo
	float altura(float x, float z) const;
	// Cuánto se inclina: normal del suelo
	godot::Vector3 normal(float x, float z) const;
	// LINDE: distancia al borde de la meseta, negativa arriba. MAR: a la costa, positiva mar adentro. EN_RAMPA: 0 a 1
	float dato(int cual, float x, float z) const;
	// Un rectángulo de muestras, listo para subir a la placa
	godot::PackedByteArray textura(int cual, int x, int z, int ancho, int alto) const;
	// Clase de cada casillero, como la entendió
	godot::PackedByteArray celdas() const;
	// Qué adornos lleva el suelo, de los que no están en el juego original (mapa3d.gd los elige). Antes del primer actualizar()
	// nevado: contra las paredes el viento arrima nieve
	void llevar(bool caminos, bool tiras, bool nevado) {
		con_nieve = nevado;
		con_caminos = caminos;
		con_tiras = tiras;
	}

	// Los caminos y los campos dependen de lo que fue pasando, y no sólo de lo que hay: uno que ya estaba no se corre, y al que le construyeron encima no
	// vuelve. Eso es lo que hay que llevarse al guardar. recordar() va antes del primer actualizar(); false si no se entiende, y se hacen de nuevo
	godot::PackedByteArray memoria() const;
	bool recordar(const godot::PackedByteArray &memoria);

	// x, z del casillero y hacia dónde baja: 4 números por rampa
	godot::PackedInt32Array rampas() const;

	// La pared de roca. Rehace hasta tantos sectores de los que cambiaron, y los devuelve: número -> arreglos de una malla y
	// sus tres listas de caras, de más a menos detalle, y los triángulos del núcleo que hace la sombra; o vacío si
	// ahí ya no hay. Un sector son 10 a 50 ms: "de_fondo" lo arma en otro hilo y lo devuelve ESPERA_ROCA llamadas después,
	// siempre las mismas, tarde lo que tarde. Mientras, se sigue viendo la pared de antes.
	godot::Dictionary acantilado(int cuantos, bool de_fondo = false);
	// Adorno chico de un sector de roca: nombre -> buffer de MultiMesh (transformación y 4 datos por cosa).
	// variantes: nombre -> cuántas mallas distintas hay; lo que no figura no se siembra. tapado: x, z y radio de cada casa, huerta o bandera
	// de un pueblo, en casilleros: ahí no crece nada
	godot::Dictionary decorado(int sector, const godot::Dictionary &variantes, const godot::PackedFloat32Array &tapado, float cuanto) const;

	// La capa VISTA en dos canales (RG8) para el sombreador de la niebla: si se exploró, y cuánto se ve ahora
	static godot::PackedByteArray niebla(const godot::PackedByteArray &vista);

	godot::Dictionary tiempos() const;

protected:
	static void _bind_methods();

private:
	struct Huella {
		int x1, z1, x2, z2, clase;		// Construido
		float nivel;
		bool operator==(const Huella &o) const {
			return x1 == o.x1 && z1 == o.z1 && x2 == o.x2 && z2 == o.z2 && clase == o.clase && fabsf(nivel - o.nivel) < 0.002f;
		}
	};
	struct Rampa {
		float x, z;
		int dx, dz;
		// s: a lo largo, 0 en el borde de arriba y 1 al terminar el casillero. t: cuánto al costado del eje
		void lugar(float px, float pz, float &s, float &t) const {
			s = (px - x) * dx + (pz - z) * dz + 0.5f;
			t = fabsf((px - x) * dz - (pz - z) * dx);
		}
	};
	struct Arbol {
		float x, z, radio;
	};
	// Un camino gastado entre dos lugares construidos: puntos seguidos cada medio casillero, y cuánto se usa (0 a 1)
	struct Senda {
		std::vector<float> x, z;
		float uso = 0;				// 0: entre esos dos no hay por dónde
		float x1 = 0, z1 = 0, x2 = 0, z2 = 0;		// la caja que la contiene
		bool a_pie = false;			// un sendero: una sola huella, sin surcos de carro
		bool operator==(const Senda &o) const { return uso == o.uso && x == o.x && z == o.z; }
		void caja() {
			if (!x.empty()) {
				x1 = *std::min_element(x.begin(), x.end());
				x2 = *std::max_element(x.begin(), x.end());
				z1 = *std::min_element(z.begin(), z.end());
				z2 = *std::max_element(z.begin(), z.end());
			}
		}
	};

	// Una tira arada al lado de un pueblo: el medio, para dónde van los surcos, medio largo y medio ancho
	struct Besana {
		float x, z, dx, dz, largo, ancho, comba, onda;
		int cultivo;				// 0 tierra recién arada, 1 centeno maduro, 2 brotes
		// u: a lo largo; v: a lo ancho. Los bueyes doblaban de a poco: las tiras viejas tienen forma de ese
		void lugar(float px, float pz, float &u, float &v) const {
			u = (px - x) * dx + (pz - z) * dz;
			v = (pz - z) * dx - (px - x) * dz - comba * sinf(u * onda);
		}
	};

	void cambiar_forma(const uint8_t *suelo, const uint8_t *cosas, const uint8_t *alturas);
	void clasificar(const uint8_t *suelo, const uint8_t *cosas);
	void ablandar_claro();
	void medir_distancias();
	void subir_mesetas();
	void suavizar_llano(const uint8_t *alturas, const uint8_t *suelo);
	void poner_huellas(const godot::PackedInt32Array &lista);
	void poner_arboles(const godot::PackedFloat32Array &lista);
	void suavizar_costa();
	void trazar_sendas(const std::vector<Huella> &habia);
	std::vector<Senda> caminos_en_orden() const;
	void arar();
	void trazar_senderos();
	bool sendero(float x, float z, float hasta_x, float hasta_z, const Huella &de, Senda &s) const;
	void marcar_sendas(const std::vector<Senda> &unas, const std::vector<Senda> &otras);
	bool se_puede_arar(const Besana &b, const std::vector<Huella> &estorban) const;
	void marcar_besana(const Besana &b);
	std::vector<const Besana *> besanas_cerca(float x1, float z1, float x2, float z2) const;
	bool buscar_camino(const Huella &de, const Huella &a, Senda &s) const;
	float al_arbol(float x, float z, float &ax, float &az) const;
	void hacer_alturas(int cx, int cz);
	void hacer_mapas(int sector);
	godot::PackedInt32Array terminar(int ya, int cuantos);
	float campo(const std::vector<float> &v, float x, float z) const;		// de casilleros, suave; x, z en casilleros
	float muestra(const std::vector<float> &v, float x, float z) const;		// de muestras, bilineal
	void marcar_yacimientos(const std::vector<Huella> &unos, const std::vector<Huella> &otros);
	float a_huella(float x, float z, const std::vector<const Huella *> &cuales) const;
	void pisar(float x, float z, const std::vector<const Huella *> &cerca, float senda, float &pisado, float &andado) const;
	float arrimada(float x, float z, const std::vector<const Huella *> &cerca, float andado) const;
	std::vector<const Huella *> huellas_cerca(float x1, float z1, float x2, float z2, float margen) const;
	std::vector<const Rampa *> rampas_cerca(float x1, float z1, float x2, float z2, float margen) const;
	void marcar(int x1, int z1, int x2, int z2, int que = 2);
	std::map<int, MallaRoca> armar_roca(const std::vector<uint8_t> &cuales) const;
	godot::Dictionary entregar_roca(const std::map<int, MallaRoca> &mallas, const std::vector<uint8_t> &cuales) const;
	void esperar_roca() const;		// antes de tocar el terreno: el otro hilo lo está leyendo
	bool hay_pared(int cx, int cz) const;
	float talud(float x, float z) const;		// 1 donde el costado de una rampa es de tierra y la roca queda enterrada
	const Rampa *en_labio(float x, float z) const;		// la rampa, si es en su costado: ahí no va ningún adorno

	// por qué hay que rehacer un casillero
	enum Causa { UN_ARBOL = 1, LO_CONSTRUIDO = 2, EL_TERRENO = 4 };

	bool vacio = true;
	bool recordado = false;			// los caminos y los campos vienen de una partida guardada, y todavía no se usaron
	uint8_t causa = EL_TERRENO;		// la de lo que se marca ahora
	// por casillero
	std::vector<uint8_t> clase, sucia, a_mano;			// sucia: 2 si hay que rehacer la altura. a_mano: cerca de algo explorado
	std::vector<uint8_t> porque;						// Causa, sumadas
	std::vector<uint8_t> falta;							// por sector: 2 mapas ya, 1 cuando se pueda
	std::vector<uint8_t> porque_falta;
	std::map<int, std::array<godot::PackedByteArray, 3>> eran;		// ver antes()
	std::vector<int> con_altura;						// sectores donde cambió, en la última vez
	std::vector<int32_t> arbol_antes;
	std::vector<uint8_t> forma_antes, vertices_antes;
	std::vector<float> loma, mar, escalon, claro, abierto;		// abierto: 1 en el mar o un lago grande, 0 en una charca
	std::vector<std::vector<Arbol>> arboles;
	std::vector<float> lista_antes;		// la de la última vez, tal como vino
	std::vector<Huella> huellas;
	std::vector<Rampa> lista_rampas;
	std::vector<Senda> sendas, senderos;
	std::vector<Huella> sitios;		// minerales y peñascos: no son de nadie ni pisan el pasto, pero ahí no se ara ni se pasa
	std::map<std::array<int, 8>, Senda> caminos;		// los que ya se buscaron, por las dos huellas que unen
	std::map<std::array<int, 4>, std::vector<Besana>> campos;		// las tiras de cada pueblo, por su huella
	std::vector<uint8_t> agua_antes;		// si no cambió, la costa tampoco: son 15 ms
	bool otro_terreno = true;		// los caminos hay que volver a buscarlos
	bool con_caminos = true, con_tiras = true, con_nieve = false;
	// por muestra
	std::vector<float> alto, linde, costa, rampa;
	std::vector<uint8_t> labio, macizo;		// 0 a 255: los costados de las rampas; y dónde habría meseta si la rampa no la mordiera
	std::vector<uint16_t> tex_alturas;
	std::vector<uint8_t> tex_mascaras, tex_zonas;
	std::vector<uint8_t> roca_sucia;		// por sector de roca: falta rehacerlo
	enum { ESPERA_ROCA = 3 };
	std::future<std::map<int, MallaRoca>> roca_de_fondo;
	std::vector<uint8_t> cuales_de_fondo;
	int faltan_llamadas = 0;
	float peso[POR_CELDA][3];
	double ms_celdas = 0, ms_alturas = 0, ms_mapas = 0, ms_roca = 0;
};
