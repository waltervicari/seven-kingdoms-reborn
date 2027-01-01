// GPL-3.0-or-later
#include "simulacion.h"

#include <godot_cpp/classes/dir_access.hpp>
#include <godot_cpp/classes/engine.hpp>
#include <godot_cpp/classes/file_access.hpp>
#include <godot_cpp/classes/project_settings.hpp>
#include <godot_cpp/classes/time.hpp>
#include <godot_cpp/core/class_db.hpp>
#include <godot_cpp/variant/char_string.hpp>
#include <godot_cpp/variant/packed_string_array.hpp>

#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#undef ERROR		// los nombres de Godot
#else
#include <dlfcn.h>
#include <errno.h>
#include <signal.h>
#include <spawn.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>
#endif
#include <string.h>
#include <set>
#include <string>
#include <utility>

using godot::ClassDB;
using godot::D_METHOD;
using godot::Dictionary;
using godot::PackedByteArray;
using godot::PackedInt32Array;
using godot::String;
using godot::Variant;

// ------------------------------------------------------------------ la biblioteca

static const SimApi *sim = nullptr;
static bool ocupada = false;		// de alguna Simulacion
static const SimApi *por_internet = nullptr;		// la que tiene esa conexión: la usa otro hilo, y renovar() cambia la de arriba
// Ojo: ningún objeto de Godot puede ser global, porque se construiría antes de que la extensión esté lista

bool Simulacion::fallar(const String &que) {
	falla = que;
	ERR_PRINT("Simulacion: " + que);
	return false;
}

#ifdef _WIN32
static const char BIBLIOTECA[] = "7ksim.dll", COMPROBAR[] = "comprobar_partida.exe";
#else
static const char BIBLIOTECA[] = "lib7ksim.so", COMPROBAR[] = "comprobar_partida";
#endif

// La carpeta de esta misma extensión, donde está lo demás del puente
static String carpeta_del_puente() {
#ifdef _WIN32
	HMODULE aca = nullptr;
	wchar_t donde[4096];
	const bool se_sabe = GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (LPCWSTR)&sim, &aca) && GetModuleFileNameW(aca, donde, 4096);
	return se_sabe ? String(donde).replace("\\", "/").get_base_dir() : String();
#else
	Dl_info aca;
	return dladdr((const void *)&sim, &aca) && aca.dli_fname ? String::utf8(aca.dli_fname).get_base_dir() : String();
#endif
}

// lib7ksim.so se abre recién con la primera partida, y no se cierra más. Todo en ella es global, así que hay una sola partida. Va al
// lado de esta misma extensión.
bool Simulacion::cargar_biblioteca() {
	if (sim) {
		return true;
	}
	if (carpeta_del_puente().is_empty()) {
		return fallar("no sé dónde está la extensión");
	}
	return abrir_biblioteca(carpeta_del_puente().path_join(BIBLIOTECA));
}

bool Simulacion::abrir_biblioteca(const String &ruta) {
#ifdef _WIN32
	HMODULE lib = LoadLibraryExW((LPCWSTR)ruta.replace("/", "\\").wide_string().get_data(), nullptr, LOAD_WITH_ALTERED_SEARCH_PATH);
	if (!lib) {
		return fallar(String("no se pudo abrir la simulación, error ") + String::num_int64(GetLastError()));
	}
	auto pedir = (const SimApi *(*)(void))(void *)GetProcAddress(lib, "sim_api");
#else
	void *lib = dlopen(ruta.utf8().get_data(), RTLD_NOW | RTLD_LOCAL | RTLD_NODELETE);
	if (!lib) {
		return fallar(String("no se pudo abrir la simulación: ") + String::utf8(dlerror()));
	}
	auto pedir = (const SimApi *(*)(void))dlsym(lib, "sim_api");
#endif
	const SimApi *api = pedir ? pedir() : nullptr;
	if (!api || api->version != SIM_VERSION) {
		return fallar(ruta + String(" es de otra versión: ./sk puente"));
	}
	sim = api;
	return true;
}

static String ruta_real(const String &ruta) {
	return godot::ProjectSettings::get_singleton()->globalize_path(ruta).simplify_path();
}

// Cuando la simulación falló, su memoria no sirve más, y sin esto habría que cerrar el programa. dlopen() devuelve siempre la misma si el archivo es
// el mismo, así que se abre una copia, que está sólo en la memoria. La otra queda, sin usarse: son unos 40 MB, y pasa una vez cada muchas. El
// archivo de la copia no se cierra, para que la próxima no se llame igual.
bool Simulacion::renovar(const SimOpciones &o) {
	const godot::PackedByteArray todo = godot::FileAccess::get_file_as_bytes(carpeta_del_puente().path_join(BIBLIOTECA));
#ifdef _WIN32
	// En Windows, un archivo de verdad con otro nombre: mientras está abierto no se puede borrar, y se borran los que quedaron de otras veces
	const String carpeta = ruta_real("user://simulacion"), empieza = "7ksim-copia-";
	godot::DirAccess::make_dir_recursive_absolute(carpeta);
	for (const String &viejo : godot::DirAccess::get_files_at(carpeta)) {
		if (viejo.begins_with(empieza)) {
			DeleteFileW((LPCWSTR)carpeta.path_join(viejo).replace("/", "\\").wide_string().get_data());
		}
	}
	static int vez = 0;
	const String copia = carpeta.path_join(empieza + String::num_int64(GetCurrentProcessId()) + "-" + String::num_int64(vez++) + ".dll");
	const godot::Ref<godot::FileAccess> archivo = godot::FileAccess::open(copia, godot::FileAccess::WRITE);
	if (todo.is_empty() || archivo.is_null() || !archivo->store_buffer(todo)) {
		return false;
	}
	archivo->close();
	return abrir_biblioteca(copia) && sim->preparar(&o) == SIM_SIGUE;
#else
	const int archivo = memfd_create("lib7ksim", MFD_CLOEXEC);
	if (archivo < 0 || todo.is_empty() || write(archivo, todo.ptr(), todo.size()) != todo.size()) {
		return false;
	}
	return abrir_biblioteca("/proc/self/fd/" + String::num_int64(archivo)) && sim->preparar(&o) == SIM_SIGUE;
#endif
}

static const char DATOS[] = "res://../juego/data", CONFIG[] = "user://simulacion";		// si no se dice otra cosa

static PackedInt32Array copiar(const void *datos, int64_t bytes) {
	PackedInt32Array res;
	res.resize(bytes / sizeof(int32_t));
	if (bytes) {
		memcpy(res.ptrw(), datos, bytes);
	}
	return res;
}

// ------------------------------------------------------------------ la partida

bool Simulacion::iniciar(const Dictionary &opciones) {
	return abrir(opciones, UNA_PARTIDA);
}

bool Simulacion::preparar(const Dictionary &opciones) {
	return abrir(opciones, SOLO_PREPARAR);
}

bool Simulacion::red_buscar(const Dictionary &opciones) {
	return abrir(opciones, UNA_BUSQUEDA);
}

bool Simulacion::red_crear(const Dictionary &opciones, const String &nombre, const String &clave) {
	return abrir(opciones, UNA_SALA, nombre, clave);
}

bool Simulacion::leer_ajustes(const Dictionary &de, SimAjustes &a) {
	int leidos = 0;
#define SIM_AJUSTE(nombre, desde, hasta) \
	if (de.has(#nombre)) { \
		a.nombre = (int32_t)(int64_t)de[#nombre]; \
		leidos++; \
	}
	SIM_AJUSTES(SIM_AJUSTE)
#undef SIM_AJUSTE
	return leidos == de.size();
}

Dictionary Simulacion::ajustes(int nivel, const Dictionary &antes) const {
	Dictionary d;
	SimAjustes a = {};
	ERR_FAIL_NULL_V_MSG(sim, d, "falta preparar()");
	sim->ajustar(&a, 0);
	leer_ajustes(antes, a);
	sim->ajustar(&a, nivel);
#define SIM_AJUSTE(nombre, desde, hasta) d[#nombre] = a.nombre;
	SIM_AJUSTES(SIM_AJUSTE)
#undef SIM_AJUSTE
	return d;
}

int Simulacion::dificultad(const Dictionary &de) const {
	SimAjustes a = {};
	return sim && leer_ajustes(de, a) ? sim->dificultad(&a) : 0;
}

bool Simulacion::abrir(const Dictionary &opciones, Abre que, const String &nombre, const String &clave, int papel, int cual_soy) {
	static const char *modos[] = { "demo", "nueva", "cargar", "escenario", "leccion", "red" };
	SimOpciones o;
	memset(&o, 0, sizeof(o));
	const struct { const char *nombre; int32_t *donde; } numeros[] = {
		{ "semilla", &o.semilla }, { "dificultad", &o.dificultad }, { "reinos", &o.reinos }, { "raza", &o.raza },
		{ "color", &o.color }, { "tierra", &o.tierra }, { "terreno", &o.terreno }, { "velocidad", &o.velocidad }, { "cada", &o.cada }, { "cuadros", &o.cuadros },
		{ "voces", &o.voces },
	};
	struct { const char *nombre; const char **donde; String comun; godot::CharString texto; } rutas[] = {
		{ "datos", &o.datos, DATOS, {} }, { "config", &o.config, CONFIG, {} },
		{ "partida", &o.partida, "", {} }, { "ordenes", &o.ordenes, "", {} }, { "idiomas", &o.idiomas, "res://../.sk/locale", {} },
		{ "informe", &o.informe, "", {} }, { "partes", &o.partes, "", {} },
	};

	const godot::CharString cual = String(opciones.get("escenario", opciones.get("leccion", ""))).utf8(), idioma = String(opciones.get("idioma", "")).utf8(), jugador = String(opciones.get("jugador", "")).utf8();
	o.idioma = idioma.get_data();
	o.jugador = jugador.get_data();
	SimAjustes ajustes = {};
	falla = "";
	if (godot::Engine::get_singleton()->is_editor_hint()) {
		return fallar("en el editor no corre: es código de 1997 y una caída suya se llevaría el editor");
	}
	if (ocupada) {
		return fallar("ya hay una partida en marcha, y no puede haber dos: terminar() la otra");
	}
	o.modo = opciones.has("partida") ? SIM_CARGAR : opciones.has("escenario") ? SIM_ESCENARIO : opciones.has("leccion") ? SIM_LECCION : SIM_DEMO;
	const godot::Array claves = opciones.keys();
	for (int i = 0; i < claves.size(); i++) {
		const String clave = claves[i];
		const Variant valor = opciones[claves[i]];
		bool conocida = clave == String("idioma") || clave == String("jugador") || clave == String("escenario") || clave == String("leccion");
		for (const auto &n : numeros) {
			if (clave == n.nombre) {
				*n.donde = (int32_t)(int64_t)valor;
				conocida = true;
			}
		}
		for (auto &r : rutas) {
			if (clave == r.nombre) {
				r.comun = valor;
				conocida = true;
			}
		}
		if (clave == String("ajustes")) {
			conocida = leer_ajustes(valor, ajustes);
			o.ajustes = &ajustes;
		}
		if (clave == String("modo")) {
			for (int m = 0; m <= SIM_RED; m++) {
				if (String(valor) == modos[m]) {
					o.modo = m;
					conocida = true;
				}
			}
		}
		if (!conocida) {
			return fallar(String("no entiendo la opción ") + clave + " = " + String(valor));
		}
	}
	for (auto &r : rutas) {
		if (!r.comun.is_empty()) {
			r.texto = ruta_real(r.comun).utf8();
			*r.donde = r.texto.get_data();
		}
	}
	if (o.modo == SIM_ESCENARIO || o.modo == SIM_LECCION) {
		o.partida = cual.get_data();
	}
	if (!cargar_biblioteca()) {
		return false;
	}
	godot::DirAccess::make_dir_recursive_absolute(String::utf8(o.config));

	ultima = nullptr;
	if (que == UNA_BUSQUEDA || que == UNA_SALA || que == POR_INTERNET) {
		if (que == POR_INTERNET) {
			por_internet = sim;
		}
		const int32_t res = que == POR_INTERNET ? sim->red_internet(&o, papel, cual_soy, nombre.utf8().get_data()) : que == UNA_BUSQUEDA ? sim->red_buscar(&o) : sim->red_crear(&o, nombre.utf8().get_data(), clave.utf8().get_data());
		en_sala = res == SIM_SIGUE;
		return en_sala || fallar(String::utf8(sim->error()));
	}
	if (que == SOLO_PREPARAR) {
		return sim->preparar(&o) == SIM_SIGUE || fallar(String::utf8(sim->error()));
	}
	if (sim->iniciar(&o) != SIM_SIGUE) {
		const String que = String::utf8(sim->error());
		if (sim->muerta() && !renovar(o)) {
			WARN_PRINT("Simulacion: no se pudo abrir otra vez la simulación");
		}
		return fallar(que);
	}
	mia = ocupada = true;
	en_sala = false;
	return true;
}

bool Simulacion::paso(int cuantos) {
	if (!mia) {
		return fallar("no hay ninguna partida: primero iniciar()");
	}
	int32_t sigue = SIM_SIGUE;
	for (int i = 0; i < cuantos && sigue == SIM_SIGUE; i++) {
		sigue = sim->paso();
	}
	if (sigue == SIM_ERROR) {
		return fallar(String("la simulación se cortó: ") + String::utf8(sim->error()));
	}
	esperando = sigue == SIM_ESPERA;
	return sigue == SIM_SIGUE || esperando;
}

// ------------------------------------------------------------------ en red

bool Simulacion::espera() const {
	return mia && esperando;
}

String Simulacion::red_partidas() const {
	return sim ? String::utf8(sim->red_partidas()) : String();
}

bool Simulacion::red_unirse(int cual, const String &direccion, const String &clave) {
	return sim && sim->red_unirse(cual, direccion.strip_edges().utf8().get_data(), clave.utf8().get_data()) == SIM_SIGUE;
}

bool Simulacion::red_clave(const String &clave) {
	return sim && sim->red_clave(clave.utf8().get_data()) == SIM_SIGUE;
}

bool Simulacion::red_atender() {
	return !sim || sim->red_atender() == SIM_SIGUE || fallar(String("la red se cortó: ") + String::utf8(sim->error()));
}

String Simulacion::red_sala() {
	if (!sim) {
		return "#\tnada\t0\t0\t1\t1\t\t\n";
	}
	if (!mia) {
		sim->red_atender();
	}
	return String::utf8(sim->red_sala());
}

bool Simulacion::red_elegir(const String &que, int valor) {
	return sim && sim->red_elegir(que.utf8().get_data(), valor) == SIM_SIGUE;
}

Dictionary Simulacion::red_ajustes() const {
	Dictionary d;
	if (sim) {
		SimAjustes a = {};
		sim->red_ajustes(&a);
#define SIM_AJUSTE(nombre, desde, hasta) d[#nombre] = a.nombre;
		SIM_AJUSTES(SIM_AJUSTE)
#undef SIM_AJUSTE
	}
	return d;
}

bool Simulacion::red_poner_ajustes(const Dictionary &de) {
	SimAjustes a = {};
	if (sim) {
		sim->red_ajustes(&a);
	}
	return sim && leer_ajustes(de, a) && sim->red_poner_ajustes(&a) == SIM_SIGUE;
}

String Simulacion::red_charla() const {
	return sim ? String::utf8(sim->red_charla()) : String();
}

bool Simulacion::red_decir(const String &texto) {
	return sim && sim->red_decir(texto.utf8().get_data()) == SIM_SIGUE;
}

bool Simulacion::red_hay() const {
	return sim && sim->red_hay();
}

void Simulacion::red_salir() {
	en_sala = false;
	if (sim) {
		sim->red_salir();
	}
}

String Simulacion::red_aviso() const {
	return mia ? String::utf8(sim->red_aviso()) : String();
}

bool Simulacion::red_velocidad(int velocidad) {
	return mia && sim->red_velocidad(velocidad) == SIM_SIGUE;
}

bool Simulacion::red_internet(const Dictionary &opciones, int papel, int cual_soy, const String &nombre) {
	return abrir(opciones, POR_INTERNET, nombre, String(), papel, cual_soy);
}

PackedByteArray Simulacion::red_sale() const {
	PackedByteArray res;
	int32_t largo = 0;
	const uint8_t *datos = por_internet ? por_internet->red_sale(&largo) : nullptr;
	if (largo) {
		res.resize(largo);
		memcpy(res.ptrw(), datos, largo);
	}
	return res;
}

void Simulacion::red_entra(const PackedByteArray &datos) const {
	if (por_internet) {
		por_internet->red_entra(datos.ptr(), datos.size());
	}
}

void Simulacion::red_enlace(bool volvio) const {
	if (por_internet) {
		por_internet->red_enlace(volvio);
	}
}

int Simulacion::red_tanda() const {
	return por_internet ? por_internet->red_tanda() : -1;
}

int Simulacion::red_faltan() const {
	return mia ? sim->red_faltan() : 0;
}

int Simulacion::red_entrada() const {
	return mia ? sim->red_entrada() : 0;
}

void Simulacion::red_surgir() {
	if (mia) {
		sim->red_surgir();
	}
}

int Simulacion::red_lugares() const {
	return mia ? sim->red_lugares() : -1;
}

bool Simulacion::seguir() {
	return mia && (sim->seguir() == SIM_SIGUE || fallar(String::utf8(sim->error())));
}

bool Simulacion::mirar_secretos(int espia, int cual) {
	return mia && sim->mirar_secretos(espia, cual);
}

int Simulacion::de_paso(int recno) const {
	return mia ? sim->de_paso(recno) : 0;
}

int Simulacion::agrupar(int grupo, const PackedInt32Array &unidades) {
	return mia ? sim->agrupar(grupo, unidades.ptr(), unidades.size()) : 0;
}

PackedInt32Array Simulacion::buscar(const String &que, const String &clase, int recno, int desde) const {
	const SimBuscado *b = mia ? sim->buscar(letra(que), letra(clase), recno, desde) : nullptr;
	return copiar(b, b ? sizeof(SimBuscado) : 0);
}

void Simulacion::minimapa(int modo, bool en_el_suelo) {
	if (mia) {
		sim->minimapa(modo, en_el_suelo);
	}
}

int Simulacion::mirando() const {
	return mia ? sim->mirando() : 0;
}

String Simulacion::reporte(int cual, int modo, int elegido) const {
	return mia ? String::utf8(sim->reporte(cual, modo, elegido)) : String();
}

String Simulacion::salon(const String &archivo) const {
	return sim ? String::utf8(sim->salon(archivo.utf8().get_data())) : String();
}

// Que no se pueda guardar no corta la partida, como en el 2D: no va a error(), que es de la que no puede seguir. Si lo que falló fue el
// juego, lo dice el paso o la foto siguiente.
static bool no_guardo(const char *por_que) {
	WARN_PRINT(String("Simulacion: ") + String::utf8(por_que));
	return false;
}

bool Simulacion::guardar(const String &ruta, const godot::Vector2i &lugar, bool pisar) {
	return mia && (sim->guardar(ruta.utf8().get_data(), lugar.x, lugar.y, pisar) == SIM_SIGUE || no_guardo(sim->error()));
}

bool Simulacion::aplicar() {
	return mia && sim->aplicar() == SIM_SIGUE;
}

String Simulacion::enciclopedia(int clase, int cual) const {
	return sim ? String::utf8(sim->enciclopedia(clase, cual)) : String();
}

String Simulacion::escenarios(const String &cual) const {
	return sim ? String::utf8(sim->escenarios(cual.utf8().get_data())) : String();
}

String Simulacion::lecciones(const String &cual) const {
	return sim ? String::utf8(sim->lecciones(cual.utf8().get_data())) : String();
}

String Simulacion::paginas(const String &cual) const {
	return sim ? String::utf8(sim->paginas(cual.utf8().get_data())) : String();
}

godot::Vector2i Simulacion::leccion() const {
	int32_t pagina = 0;
	const int32_t cual = mia ? sim->leccion(&pagina) : 0;
	return godot::Vector2i(cual, pagina);
}

void Simulacion::pasar_pagina(int cual) {
	if (mia) {
		sim->pasar_pagina(cual);
	}
}

bool Simulacion::dejar_leccion() {
	return mia && sim->dejar_leccion() == SIM_SIGUE;
}

String Simulacion::que_partida(const String &ruta) const {
	return sim ? String::utf8(sim->que_partida(ruta.utf8().get_data())) : String();
}

bool Simulacion::sirve(const String &ruta, const Dictionary &opciones) const {
	const int NO_SIRVE = 3;
	const uint64_t ESPERA = 8000;      // milisegundos de reloj: el tope que se pone el otro es de procesador, y no cuenta lo que espera a un disco que no contesta
#ifndef _WIN32
	struct stat archivo;
	if (!stat(ruta_real(ruta).utf8().get_data(), &archivo) && !S_ISREG(archivo.st_mode)) {
		return false;                  // de una tubería se podría esperar para siempre
	}
#endif
	const String programa = carpeta_del_puente().path_join(COMPROBAR);
	if (!godot::FileAccess::file_exists(programa)) {
		return true;                   // no vino con el juego: se carga sin probar
	}
	const String config = ruta_real(opciones.get("config", CONFIG));
	godot::DirAccess::make_dir_recursive_absolute(config);
#ifdef _WIN32
	String orden;
	for (const String &parte : { programa, carpeta_del_puente().path_join(BIBLIOTECA), ruta_real(opciones.get("datos", DATOS)), config, ruta_real(ruta) }) {
		orden += (orden.is_empty() ? "\"" : " \"") + parte + "\"";      // ninguna termina en barra, y una ruta no puede llevar comillas
	}
	STARTUPINFOW como = {};
	como.cb = sizeof(como);
	PROCESS_INFORMATION proceso = {};
	DWORD salida = 0;
	godot::Char16String renglon = orden.utf16();
	bool termino = CreateProcessW((LPCWSTR)programa.replace("/", "\\").utf16().get_data(), (LPWSTR)renglon.ptrw(), nullptr, nullptr, FALSE, CREATE_NO_WINDOW, nullptr, nullptr, &como, &proceso);
	if (termino) {
		termino = WaitForSingleObject(proceso.hProcess, ESPERA) == WAIT_OBJECT_0 && GetExitCodeProcess(proceso.hProcess, &salida);
		if (!termino) {
			TerminateProcess(proceso.hProcess, 1);
			WaitForSingleObject(proceso.hProcess, 1000);
		}
		CloseHandle(proceso.hThread);
		CloseHandle(proceso.hProcess);
	}
	if (!termino || (salida && salida != NO_SIRVE)) {
		WARN_PRINT("Simulacion: no se pudo probar antes la partida " + ruta);
		return true;
	}
	return salida == 0;
#else
	godot::CharString textos[] = { programa.utf8(), carpeta_del_puente().path_join(BIBLIOTECA).utf8(),
		ruta_real(opciones.get("datos", DATOS)).utf8(), config.utf8(), ruta_real(ruta).utf8() };
	char *args[6] = {};
	for (int i = 0; i < 5; i++) {
		args[i] = textos[i].ptrw();
	}
	// Los hilos de Godot pueden tener señales tapadas, y el otro proceso las heredaría
	posix_spawnattr_t como;
	sigset_t ninguna;
	sigemptyset(&ninguna);
	posix_spawnattr_init(&como);
	posix_spawnattr_setsigmask(&como, &ninguna);
	posix_spawnattr_setflags(&como, POSIX_SPAWN_SETSIGMASK);
	pid_t proceso = 0;
	int salida = 0;
	const int error = posix_spawn(&proceso, args[0], nullptr, &como, args, environ);
	posix_spawnattr_destroy(&como);
	const uint64_t hasta = godot::Time::get_singleton()->get_ticks_msec() + ESPERA;
	pid_t termino = error ? -1 : 0;
	while (!error && ((termino = waitpid(proceso, &salida, WNOHANG)) == 0 || (termino < 0 && errno == EINTR))) {
		if (godot::Time::get_singleton()->get_ticks_msec() > hasta) {
			kill(proceso, SIGKILL);
			waitpid(proceso, &salida, 0);
			termino = -1;
			break;
		}
		usleep(1000);
	}
	if (termino < 0 || !WIFEXITED(salida) || (WEXITSTATUS(salida) && WEXITSTATUS(salida) != NO_SIRVE)) {
		WARN_PRINT("Simulacion: no se pudo probar antes la partida " + ruta);
		return true;
	}
	return WEXITSTATUS(salida) == 0;
#endif
}

bool Simulacion::traspasar(const String &ruta, const godot::Vector2i &lugar) {
	return mia && (sim->traspasar(ruta.utf8().get_data(), lugar.x, lugar.y) == SIM_SIGUE || no_guardo(sim->error()));
}

bool Simulacion::toca_guardar() const {
	SimEstado e;
	return mia && sim->estado(&e) == SIM_SIGUE && e.toca_guardar;
}

bool Simulacion::guardar_sola(const String &carpeta, const godot::Vector2i &lugar) {
	return mia && (sim->guardar_sola(carpeta.utf8().get_data(), lugar.x, lugar.y) == SIM_SIGUE || no_guardo(sim->error()));
}

String Simulacion::nombre_para_guardar(const String &carpeta) const {
	return mia ? String::utf8(sim->nombre_para_guardar(carpeta.utf8().get_data())) : String();
}

godot::Vector2i Simulacion::vista() const {
	int32_t x, y;
	return mia && sim->vista(&x, &y) == SIM_SIGUE ? godot::Vector2i(x, y) : godot::Vector2i(-1, -1);
}

void Simulacion::terminar() {
	if (mia) {
		sim->terminar();
		mia = ocupada = false;
	}
	ultima = nullptr;
}

Simulacion::~Simulacion() {
	terminar();
	if (en_sala) {		// el programa se cierra en la sala: que los demás se enteren
		red_salir();
	}
}

bool Simulacion::activa() const {
	return mia;
}

String Simulacion::error() const {
	return falla;
}

Dictionary Simulacion::estado() const {
	Dictionary d;
	SimEstado e;
	if (!mia || sim->estado(&e) != SIM_SIGUE) {
		return d;
	}
#define SIM_CAMPO(nombre) d[#nombre] = e.nombre;
	SIM_CAMPOS_ESTADO(SIM_CAMPO)
#undef SIM_CAMPO
	return d;
}

String Simulacion::nombre(const String &clase, int recno) const {
	return sim && !clase.is_empty() ? String::utf8(sim->nombre(clase[0], recno)) : String();
}

String Simulacion::texto(const String &cual) const {
	const char *t = sim ? sim->texto(cual.utf8().get_data()) : nullptr;
	ERR_FAIL_NULL_V_MSG(t, cual, String("no hay ningún texto que se llame ") + cual + " (sim/textos.cpp), o falta preparar()");
	return String::utf8(t);
}

String Simulacion::rotulo(int cual, int de) const {
	return sim ? String::utf8(sim->rotulo(cual, de)) : String();
}

static std::set<std::string> pedidos;

godot::Ref<godot::Image> Simulacion::dibujo(const String &clase, int cual, int rango) const {
	pedidos.insert(std::string(clase.utf8().get_data()) + std::to_string(cual) + (rango ? ":" + std::to_string(rango) : ""));
	int32_t ancho = 0, alto = 0;
	const uint8_t *puntos = sim && !clase.is_empty() ? sim->dibujo(clase[0], cual, rango, &ancho, &alto) : nullptr;
	if (!puntos) {
		return godot::Ref<godot::Image>();
	}
	PackedByteArray datos;
	datos.resize(ancho * alto * 4);
	memcpy(datos.ptrw(), puntos, datos.size());
	return godot::Image::create_from_data(ancho, alto, false, godot::Image::FORMAT_RGBA8, datos);
}

godot::PackedStringArray Simulacion::dibujos_pedidos() {
	godot::PackedStringArray r;
	for (const std::string &p : pedidos) {
		r.push_back(String(p.c_str()));
	}
	return r;
}

// ------------------------------------------------------------------ la foto

bool Simulacion::foto() {
	if (!mia) {
		return fallar("no hay ninguna partida: primero iniciar()");
	}
	ultima = sim->foto();
	return ultima || fallar(String("no salió la foto: ") + String::utf8(sim->error()));
}

int Simulacion::numero_de_foto() const {
	return ultima ? ultima->numero : 0;
}

#define SIM_LISTA(plural, Tipo, X) \
	PackedInt32Array Simulacion::plural() const { \
		return ultima ? copiar(ultima->plural, ultima->cantidad_##plural * sizeof(Sim##Tipo)) : PackedInt32Array(); \
	}
SIM_LISTAS(SIM_LISTA)
#undef SIM_LISTA

const SimCapa *Simulacion::capa_de(int cual) const {
	ERR_FAIL_INDEX_V(cual, SIM_CANTIDAD_CAPAS, nullptr);
	return ultima ? &ultima->capas[cual] : nullptr;
}

PackedByteArray Simulacion::capa(int cual) const {
	PackedByteArray res;
	if (const SimCapa *c = capa_de(cual)) {
		res.resize(c->lado * c->lado * c->bytes);
		memcpy(res.ptrw(), c->datos, res.size());
	}
	return res;
}

int Simulacion::capa_cambio(int cual) const {
	const SimCapa *c = capa_de(cual);
	return c ? c->cambio : 0;
}

PackedInt32Array Simulacion::parches(int cual, int desde) const {
	PackedInt32Array res;
	if (const SimCapa *c = capa_de(cual)) {
		for (int i = 0; i < SIM_PARCHES * SIM_PARCHES; i++) {
			if (c->parches[i] > desde) {
				res.push_back(i);
			}
		}
	}
	return res;
}

// ------------------------------------------------------------------ órdenes

static SimOrden armar(int tipo, const PackedInt32Array &unidades, const PackedInt32Array &datos) {
	SimOrden o = {};
	o.tipo = datos.size() <= 5 ? tipo : SIM_ORDEN_NINGUNA;
	for (int i = 0; i < datos.size() && i < 5; i++) {
		o.dato[i] = datos[i];
	}
	o.unidades = unidades.ptr();
	o.cantidad = unidades.size();
	return o;
}

int Simulacion::puedo(int orden, const PackedInt32Array &unidades, const PackedInt32Array &datos) const {
	const SimOrden o = armar(orden, unidades, datos);
	return mia ? sim->puedo(&o) : SIM_MOTIVO_SIN_JUGADOR;
}

int Simulacion::ordenar(int orden, const PackedInt32Array &unidades, const PackedInt32Array &datos) {
	const SimOrden o = armar(orden, unidades, datos);
	return mia ? sim->ordenar(&o) : SIM_MOTIVO_SIN_JUGADOR;
}

int Simulacion::que_haria(const PackedInt32Array &unidades, int x, int y, const String &clase, int recno) const {
	const SimOrden o = armar(SIM_ORDEN_MANDAR, unidades, juntar(x, y, letra(clase), recno));
	return mia ? sim->que_haria(&o) : SIM_ORDEN_NINGUNA;
}

String Simulacion::motivo(int cual) {
	static const char *nombres[] = {
#define SIM_MOTIVO(NOMBRE, texto) #texto,
		SIM_MOTIVOS(SIM_MOTIVO)
#undef SIM_MOTIVO
	};
	return cual >= 0 && cual < SIM_CANTIDAD_MOTIVOS ? nombres[cual] : "error";
}

PackedInt32Array Simulacion::acciones(const String &clase, const PackedInt32Array &recnos) const {
	int32_t filas = 0;
	const SimAccion *a = mia && !clase.is_empty() ? sim->acciones(letra(clase), recnos.ptr(), recnos.size(), &filas) : nullptr;
	return copiar(a, filas * sizeof(SimAccion));
}

PackedInt32Array Simulacion::detalle(int cual, const String &clase, int recno) const {
	static const int largos[] = {
#define SIM_DETALLE(plural, Tipo, X, con_clase) sizeof(Sim##Tipo),
		SIM_DETALLES(SIM_DETALLE)
#undef SIM_DETALLE
	};
	int32_t filas = 0;
	ERR_FAIL_INDEX_V(cual, SIM_CANTIDAD_DETALLES, PackedInt32Array());
	const void *d = mia ? sim->detalle(cual, letra(clase), recno, &filas) : nullptr;
	return copiar(d, int64_t(filas) * largos[cual]);
}

PackedInt32Array Simulacion::eventos() {
	int32_t filas = 0;
	const SimEvento *e = mia ? sim->eventos(&filas) : nullptr;
	return copiar(e, filas * sizeof(SimEvento));
}

PackedInt32Array Simulacion::unidades_en(int x1, int y1, int x2, int y2) const {
	int32_t cuantas = 0;
	const int32_t *u = mia ? sim->unidades_en(x1, y1, x2, y2, &cuantas) : nullptr;
	return copiar(u, cuantas * sizeof(int32_t));
}

PackedInt32Array Simulacion::tropa_de(int recno) const {
	int32_t cuantas = 0;
	const int32_t *u = mia ? sim->tropa_de(recno, &cuantas) : nullptr;
	return copiar(u, cuantas * sizeof(int32_t));
}

int Simulacion::la_que_manda(const PackedInt32Array &unidades) const {
	return mia ? sim->la_que_manda(unidades.ptr(), unidades.size()) : 0;
}

PackedByteArray Simulacion::donde_construir(int unidad, int tipo) const {
	PackedByteArray res;
	if (const uint8_t *l = mia ? sim->donde_construir(unidad, tipo) : nullptr) {
		res.resize(SIM_MAPA * SIM_MAPA);
		memcpy(res.ptrw(), l, res.size());
	}
	return res;
}

Dictionary Simulacion::dialogo(int reino, int tema, int dato1) const {
	Dictionary d;
	const godot::PackedStringArray renglones = String::utf8(mia ? sim->dialogo(reino, tema, dato1) : "").split("\n");
	if (renglones.size() < 2) {
		return d;
	}
	godot::Array opciones;
	for (int i = 1; i < renglones.size(); i++) {
		Dictionary o;
		o["dato"] = renglones[i].get_slice("\t", 0).to_int();
		o["texto"] = renglones[i].get_slice("\t", 1);
		opciones.push_back(o);
	}
	d["pregunta"] = renglones[0];
	d["opciones"] = opciones;
	return d;
}

PackedInt32Array Simulacion::guaridas() const {
	int32_t cuantos = 0;
	const int32_t *g = mia ? sim->guaridas(&cuantos) : nullptr;
	return copiar(g, cuantos * sizeof(int32_t));
}

PackedInt32Array Simulacion::sonidos(int x, int y, int giro, int libres) {
	int32_t filas = 0;
	const SimSonido *s = mia ? sim->sonidos(x, y, giro, libres, &filas) : nullptr;
	return copiar(s, filas * sizeof(SimSonido));
}

void Simulacion::hablar(int que, const String &clase, int recno, int cual) {
	if (mia) {
		sim->hablar(que, letra(clase), recno, cual);
	}
}

PackedByteArray Simulacion::onda(const String &nombre) const {
	int32_t largo = 0;
	const uint8_t *datos = sim ? sim->onda(nombre.utf8().get_data(), &largo) : nullptr;
	PackedByteArray res;
	if (datos) {
		res.resize(largo);
		memcpy(res.ptrw(), datos, largo);
	}
	return res;
}

bool Simulacion::idioma(const String &codigo) {
	return sim && sim->idioma(codigo.utf8().get_data());
}

String Simulacion::grabacion() const {
	return mia ? String::utf8(sim->grabacion()) : String();
}

// ------------------------------------------------------------------ para GDScript

static void constante(const godot::StringName &clase, const String &nombre, int64_t valor) {
	ClassDB::bind_integer_constant(clase, "", nombre, valor);
}

template <size_t> using Entero = int;

// &Simulacion::orden<TIPO, int, int...>, con tantos int como números lleva la orden
template <int Tipo, bool Lista, size_t... I> static auto metodo_de(std::index_sequence<I...>) {
	if constexpr (Lista) {
		return &Simulacion::orden_en_grupo<Tipo, Entero<I>...>;
	} else {
		return &Simulacion::orden<Tipo, Entero<I>...>;
	}
}

template <int Tipo, int Lista, int Cantidad, typename... Nombres> static void orden_a_godot(const char *nombre, Nombres... nombres) {
	static_assert(sizeof...(Nombres) == Cantidad, "en SIM_ORDENES, tantos nombres como números");
	if constexpr (Tipo == SIM_ORDEN_MANDAR) {
		return;		// el suyo recibe la clase como texto
	}
	const auto metodo = metodo_de<Tipo, Lista != 0>(std::make_index_sequence<Cantidad>());
	if constexpr (Lista != 0) {
		ClassDB::bind_method(D_METHOD(nombre, "unidades", nombres...), metodo);
	} else {
		ClassDB::bind_method(D_METHOD(nombre, nombres...), metodo);
	}
}

void Simulacion::_bind_methods() {
	ClassDB::bind_method(D_METHOD("iniciar", "opciones"), &Simulacion::iniciar, DEFVAL(Dictionary()));
	ClassDB::bind_method(D_METHOD("ajustes", "nivel", "antes"), &Simulacion::ajustes, DEFVAL(Dictionary()));
	ClassDB::bind_method(D_METHOD("dificultad", "ajustes"), &Simulacion::dificultad);
	ClassDB::bind_method(D_METHOD("paso", "cuantos"), &Simulacion::paso, DEFVAL(1));
	ClassDB::bind_method(D_METHOD("espera"), &Simulacion::espera);
	ClassDB::bind_method(D_METHOD("red_buscar", "opciones"), &Simulacion::red_buscar);
	ClassDB::bind_method(D_METHOD("red_partidas"), &Simulacion::red_partidas);
	ClassDB::bind_method(D_METHOD("red_crear", "opciones", "nombre", "clave"), &Simulacion::red_crear, DEFVAL(""));
	ClassDB::bind_method(D_METHOD("red_unirse", "cual", "direccion", "clave"), &Simulacion::red_unirse, DEFVAL(""), DEFVAL(""));
	ClassDB::bind_method(D_METHOD("red_clave", "clave"), &Simulacion::red_clave);
	ClassDB::bind_method(D_METHOD("red_atender"), &Simulacion::red_atender);
	ClassDB::bind_method(D_METHOD("red_sala"), &Simulacion::red_sala);
	ClassDB::bind_method(D_METHOD("red_elegir", "que", "valor"), &Simulacion::red_elegir);
	ClassDB::bind_method(D_METHOD("red_ajustes"), &Simulacion::red_ajustes);
	ClassDB::bind_method(D_METHOD("red_poner_ajustes", "ajustes"), &Simulacion::red_poner_ajustes);
	ClassDB::bind_method(D_METHOD("red_charla"), &Simulacion::red_charla);
	ClassDB::bind_method(D_METHOD("red_decir", "texto"), &Simulacion::red_decir);
	ClassDB::bind_method(D_METHOD("red_salir"), &Simulacion::red_salir);
	ClassDB::bind_method(D_METHOD("red_hay"), &Simulacion::red_hay);
	ClassDB::bind_method(D_METHOD("red_aviso"), &Simulacion::red_aviso);
	ClassDB::bind_method(D_METHOD("red_velocidad", "velocidad"), &Simulacion::red_velocidad);
	ClassDB::bind_method(D_METHOD("red_internet", "opciones", "papel", "cual_soy", "nombre"), &Simulacion::red_internet);
	ClassDB::bind_integer_constant(get_class_static(), "", "RED_INVITADO", SIM_RED_INVITADO);
	ClassDB::bind_integer_constant(get_class_static(), "", "RED_CREA", SIM_RED_CREA);
	ClassDB::bind_integer_constant(get_class_static(), "", "RED_MIRA", SIM_RED_MIRA);
	ClassDB::bind_integer_constant(get_class_static(), "", "RED_ENTRA", SIM_RED_ENTRA);
	ClassDB::bind_integer_constant(get_class_static(), "", "ENTRA_NADA", SIM_ENTRA_NADA);
	ClassDB::bind_integer_constant(get_class_static(), "", "ENTRA_REPASA", SIM_ENTRA_REPASA);
	ClassDB::bind_integer_constant(get_class_static(), "", "ENTRA_AL_DIA", SIM_ENTRA_AL_DIA);
	ClassDB::bind_integer_constant(get_class_static(), "", "ENTRA_PIDIO", SIM_ENTRA_PIDIO);
	ClassDB::bind_integer_constant(get_class_static(), "", "ENTRA_NO", SIM_ENTRA_NO);
	ClassDB::bind_integer_constant(get_class_static(), "", "ENTRA_NADIE", SIM_ENTRA_NADIE);
	ClassDB::bind_method(D_METHOD("red_sale"), &Simulacion::red_sale);
	ClassDB::bind_method(D_METHOD("red_entra", "datos"), &Simulacion::red_entra);
	ClassDB::bind_method(D_METHOD("red_enlace", "volvio"), &Simulacion::red_enlace);
	ClassDB::bind_method(D_METHOD("red_tanda"), &Simulacion::red_tanda);
	ClassDB::bind_method(D_METHOD("red_faltan"), &Simulacion::red_faltan);
	ClassDB::bind_method(D_METHOD("red_entrada"), &Simulacion::red_entrada);
	ClassDB::bind_method(D_METHOD("red_surgir"), &Simulacion::red_surgir);
	ClassDB::bind_method(D_METHOD("red_lugares"), &Simulacion::red_lugares);
	ClassDB::bind_method(D_METHOD("seguir"), &Simulacion::seguir);
	ClassDB::bind_method(D_METHOD("guardar", "ruta", "lugar", "pisar"), &Simulacion::guardar);
	ClassDB::bind_method(D_METHOD("aplicar"), &Simulacion::aplicar);
	ClassDB::bind_method(D_METHOD("que_partida", "ruta"), &Simulacion::que_partida);
	ClassDB::bind_method(D_METHOD("sirve", "ruta", "opciones"), &Simulacion::sirve);
	ClassDB::bind_method(D_METHOD("traspasar", "ruta", "lugar"), &Simulacion::traspasar);
	ClassDB::bind_method(D_METHOD("toca_guardar"), &Simulacion::toca_guardar);
	ClassDB::bind_method(D_METHOD("guardar_sola", "carpeta", "lugar"), &Simulacion::guardar_sola);
	ClassDB::bind_method(D_METHOD("nombre_para_guardar", "carpeta"), &Simulacion::nombre_para_guardar);
	ClassDB::bind_method(D_METHOD("vista"), &Simulacion::vista);
	ClassDB::bind_method(D_METHOD("mirar_secretos", "espia", "cual"), &Simulacion::mirar_secretos);
	ClassDB::bind_method(D_METHOD("de_paso", "recno"), &Simulacion::de_paso);
	ClassDB::bind_method(D_METHOD("agrupar", "grupo", "unidades"), &Simulacion::agrupar);
	ClassDB::bind_method(D_METHOD("buscar", "que", "clase", "recno", "desde"), &Simulacion::buscar, DEFVAL(""), DEFVAL(0), DEFVAL(0));
	ClassDB::bind_method(D_METHOD("minimapa", "modo", "en_el_suelo"), &Simulacion::minimapa);
	ClassDB::bind_method(D_METHOD("mirando"), &Simulacion::mirando);
	ClassDB::bind_method(D_METHOD("guaridas"), &Simulacion::guaridas);
	ClassDB::bind_method(D_METHOD("reporte", "cual", "modo", "elegido"), &Simulacion::reporte);
	ClassDB::bind_method(D_METHOD("salon", "archivo"), &Simulacion::salon, DEFVAL(""));
	ClassDB::bind_method(D_METHOD("enciclopedia", "clase", "cual"), &Simulacion::enciclopedia, DEFVAL(0));
	ClassDB::bind_method(D_METHOD("escenarios", "cual"), &Simulacion::escenarios, DEFVAL(""));
	ClassDB::bind_method(D_METHOD("lecciones", "cual"), &Simulacion::lecciones, DEFVAL(""));
	ClassDB::bind_method(D_METHOD("paginas", "cual"), &Simulacion::paginas);
	ClassDB::bind_method(D_METHOD("leccion"), &Simulacion::leccion);
	ClassDB::bind_method(D_METHOD("pasar_pagina", "cual"), &Simulacion::pasar_pagina);
	ClassDB::bind_method(D_METHOD("dejar_leccion"), &Simulacion::dejar_leccion);
	ClassDB::bind_method(D_METHOD("terminar"), &Simulacion::terminar);
	ClassDB::bind_method(D_METHOD("activa"), &Simulacion::activa);
	ClassDB::bind_method(D_METHOD("error"), &Simulacion::error);
	ClassDB::bind_method(D_METHOD("estado"), &Simulacion::estado);
	ClassDB::bind_method(D_METHOD("nombre", "clase", "recno"), &Simulacion::nombre);
	ClassDB::bind_method(D_METHOD("foto"), &Simulacion::foto);
	ClassDB::bind_method(D_METHOD("numero_de_foto"), &Simulacion::numero_de_foto);
	ClassDB::bind_method(D_METHOD("capa", "cual"), &Simulacion::capa);
	ClassDB::bind_method(D_METHOD("capa_cambio", "cual"), &Simulacion::capa_cambio);
	ClassDB::bind_method(D_METHOD("parches", "cual", "desde"), &Simulacion::parches);

	ClassDB::bind_method(D_METHOD("puedo", "orden", "unidades", "datos"), &Simulacion::puedo);
	ClassDB::bind_method(D_METHOD("ordenar", "orden", "unidades", "datos"), &Simulacion::ordenar);
	ClassDB::bind_method(D_METHOD("mandar", "unidades", "x", "y", "clase", "recno"), &Simulacion::mandar, DEFVAL(""), DEFVAL(0));
	ClassDB::bind_method(D_METHOD("que_haria", "unidades", "x", "y", "clase", "recno"), &Simulacion::que_haria, DEFVAL(""), DEFVAL(0));
	ClassDB::bind_method(D_METHOD("grabacion"), &Simulacion::grabacion);
	ClassDB::bind_method(D_METHOD("acciones", "clase", "recnos"), &Simulacion::acciones);
	ClassDB::bind_method(D_METHOD("eventos"), &Simulacion::eventos);
	ClassDB::bind_method(D_METHOD("sonidos", "x", "y", "giro", "libres"), &Simulacion::sonidos);
	ClassDB::bind_method(D_METHOD("hablar", "que", "clase", "recno", "cual"), &Simulacion::hablar, DEFVAL(0));
	ClassDB::bind_method(D_METHOD("onda", "nombre"), &Simulacion::onda);
	ClassDB::bind_method(D_METHOD("unidades_en", "x1", "y1", "x2", "y2"), &Simulacion::unidades_en);
	ClassDB::bind_method(D_METHOD("tropa_de", "recno"), &Simulacion::tropa_de);
	ClassDB::bind_method(D_METHOD("la_que_manda", "unidades"), &Simulacion::la_que_manda);
	ClassDB::bind_method(D_METHOD("donde_construir", "unidad", "tipo"), &Simulacion::donde_construir);
	ClassDB::bind_method(D_METHOD("dialogo", "reino", "tema", "dato1"), &Simulacion::dialogo, DEFVAL(0), DEFVAL(0));
	ClassDB::bind_method(D_METHOD("idioma", "codigo"), &Simulacion::idioma);
	ClassDB::bind_method(D_METHOD("preparar", "opciones"), &Simulacion::preparar, DEFVAL(Dictionary()));
	ClassDB::bind_method(D_METHOD("texto", "cual"), &Simulacion::texto);
	ClassDB::bind_method(D_METHOD("rotulo", "cual", "de"), &Simulacion::rotulo, DEFVAL(0));
	ClassDB::bind_method(D_METHOD("dibujo", "clase", "cual", "rango"), &Simulacion::dibujo, DEFVAL(0));
	ClassDB::bind_static_method("Simulacion", D_METHOD("dibujos_pedidos"), &Simulacion::dibujos_pedidos);
	ClassDB::bind_static_method("Simulacion", D_METHOD("motivo", "cual"), &Simulacion::motivo);
#define SIM_ORDEN(NOMBRE, metodo, lista, cantidad, ...) \
	orden_a_godot<SIM_ORDEN_##NOMBRE, lista, cantidad>(#metodo __VA_OPT__(, ) __VA_ARGS__);
	SIM_ORDENES(SIM_ORDEN)
#undef SIM_ORDEN

	// UNIDAD_X, UNIDAD_CAMPOS (cuántos tiene cada fila), EDIFICIO_RECNO...
	const godot::StringName clase = get_class_static();
	int campo;
#define SIM_CAMPO(nombre) constante(clase, prefijo + String(#nombre).to_upper(), campo++);
#define SIM_LISTA(plural, Tipo, X) \
	ClassDB::bind_method(D_METHOD(#plural), &Simulacion::plural); \
	{ \
		const String prefijo = #X "_"; \
		campo = 0; \
		SIM_CAMPOS_##X(SIM_CAMPO) \
		constante(clase, prefijo + String("CAMPOS"), campo); \
	}
	SIM_LISTAS(SIM_LISTA)
#undef SIM_LISTA
	{
		const String prefijo = "ACCION_";
		campo = 0;
		SIM_CAMPOS_ACCION(SIM_CAMPO)
		constante(clase, prefijo + String("CAMPOS"), campo);
	}
	{
		const String prefijo = "EVENTO_";
		campo = 0;
		SIM_CAMPOS_EVENTO(SIM_CAMPO)
		constante(clase, prefijo + String("CAMPOS"), campo);
	}
	{
		const String prefijo = "SONIDO_";
		campo = 0;
		SIM_CAMPOS_SONIDO(SIM_CAMPO)
		constante(clase, prefijo + String("CAMPOS"), campo);
	}
	{
		const String prefijo = "BUSCADO_";
		campo = 0;
		SIM_CAMPOS_BUSCADO(SIM_CAMPO)
		constante(clase, prefijo + String("CAMPOS"), campo);
	}
#define SIM_DETALLE(plural, Tipo, X, con_clase) \
	if (con_clase) { \
		ClassDB::bind_method(D_METHOD(#plural, "clase", "recno"), &Simulacion::plural##_con_clase, DEFVAL(""), DEFVAL(0)); \
	} else { \
		ClassDB::bind_method(D_METHOD(#plural, "recno"), &Simulacion::plural##_de, DEFVAL(0)); \
	} \
	{ \
		const String prefijo = #X "_"; \
		campo = 0; \
		SIM_CAMPOS_##X(SIM_CAMPO) \
		constante(clase, prefijo + String("CAMPOS"), campo); \
	}
	SIM_DETALLES(SIM_DETALLE)
#undef SIM_DETALLE
#undef SIM_CAMPO

	const struct { const char *nombre; int valor; } sueltas[] = {
		{ "BAJA_DESTRUIDO", SIM_BAJA_DESTRUIDO }, { "BAJA_VENDIDO", SIM_BAJA_VENDIDO }, { "BAJA_CANCELADO", SIM_BAJA_CANCELADO },
		{ "BAJA_DEMOLIDO", SIM_BAJA_DEMOLIDO }, { "BAJA_CERRADO", SIM_BAJA_CERRADO },
		{ "EV_OBJETO", SIM_EV_OBJETO }, { "EV_SONIDO", SIM_EV_SONIDO }, { "EV_SONIDO_LEJOS", SIM_EV_SONIDO_LEJOS },
		{ "EV_AMBIENTE", SIM_EV_AMBIENTE }, { "EV_AVISO", SIM_EV_AVISO }, { "EV_SALEN", SIM_EV_SALEN }, { "EV_SALE", SIM_EV_SALE },
		{ "EV_TERRITORIO", SIM_EV_TERRITORIO }, { "EV_NOTICIA", SIM_EV_NOTICIA }, { "EV_NO_SE_PUDO", SIM_EV_NO_SE_PUDO },
		{ "ACTUALIZADO", SIM_ACTUALIZADO }, { "CAMBIADO", SIM_CAMBIADO }, { "RENOVADO", SIM_RENOVADO }, { "BORRADO", SIM_BORRADO },
		{ "ESCONDIDO", SIM_ESCONDIDO }, { "LLEGO", SIM_LLEGO }, { "TRABAJADORES", SIM_TRABAJADORES }, { "SE_FUE_UNO", SIM_SE_FUE_UNO },
		{ "SE_FUERON_DE_LA_POSADA", SIM_SE_FUERON_DE_LA_POSADA }, { "SOBORNADO", SIM_SOBORNADO }, { "ASESINADO", SIM_ASESINADO },
		{ "LICENCIADO", SIM_LICENCIADO }, { "ASUSTADO", SIM_ASUSTADO },
		{ "SUENA", SIM_SUENA }, { "SUENA_SIN_PARAR", SIM_SUENA_SIN_PARAR },
		{ "VOZ_ELEGIDA", SIM_VOZ_ELEGIDA }, { "VOZ_ORDEN", SIM_VOZ_ORDEN }, { "VOZ_CONTRATADA", SIM_VOZ_CONTRATADA },
	};
	for (const auto &c : sueltas) {
		constante(clase, c.nombre, c.valor);
	}

#define SIM_CAPA(nombre, bytes) constante(clase, "CAPA_" #nombre, SIM_CAPA_##nombre);
	SIM_CAPAS(SIM_CAPA)
#undef SIM_CAPA
#define SIM_ORDEN(NOMBRE, metodo, lista, cantidad, ...) constante(clase, "ORDEN_" #NOMBRE, SIM_ORDEN_##NOMBRE);
	SIM_ORDENES(SIM_ORDEN)
#undef SIM_ORDEN
#define SIM_MOTIVO(NOMBRE, texto) constante(clase, "MOTIVO_" #NOMBRE, SIM_MOTIVO_##NOMBRE);
	SIM_MOTIVOS(SIM_MOTIVO)
#undef SIM_MOTIVO
#define SIM_ROTULO(NOMBRE) constante(clase, "ROTULO_" #NOMBRE, SIM_ROTULO_##NOMBRE);
	SIM_ROTULOS(SIM_ROTULO)
#undef SIM_ROTULO
#define SIM_REPORTE(NOMBRE) constante(clase, "REPORTE_" #NOMBRE, SIM_REPORTE_##NOMBRE);
	SIM_REPORTES(SIM_REPORTE)
#undef SIM_REPORTE
	constante(clase, "OFICIO_GENERAL", SIM_OFICIO_GENERAL);
	constante(clase, "OFICIO_REY", SIM_OFICIO_REY);
	constante(clase, "FORMA_TEXTO", SIM_FORMA_TEXTO);
	constante(clase, "FORMA_NUMERO", SIM_FORMA_NUMERO);
	constante(clase, "FORMA_PLATA", SIM_FORMA_PLATA);
	constante(clase, "FORMA_META", SIM_FORMA_META);
	constante(clase, "FORMA_LUGAR", SIM_FORMA_LUGAR);
	constante(clase, "FORMA_AVANCE", SIM_FORMA_AVANCE);
	constante(clase, "FORMA_NOMBRE", SIM_FORMA_NOMBRE);
	constante(clase, "MAPA", SIM_MAPA);
	constante(clase, "PARCHE", SIM_PARCHE);
	constante(clase, "PARCHES", SIM_PARCHES);

	constante(clase, "EN_CURSO", SIM_EN_CURSO);
	constante(clase, "GANO", SIM_GANO);
	constante(clase, "PERDIO", SIM_PERDIO);
	constante(clase, "GANO_OTRO", SIM_GANO_OTRO);
	constante(clase, "SE_RETIRO", SIM_SE_RETIRO);
	constante(clase, "SIN_JUGADOR", SIM_SIN_JUGADOR);
	constante(clase, "CORTADA", SIM_CORTADA);
}
