// Prueba una partida guardada en un proceso aparte, antes de dejar la que se está jugando: un archivo dañado puede cortar el programa al
// leerlo o unos pasos después, y eso sólo lo aguanta otro proceso. Lo llama Simulacion::sirve() (src/simulacion.cpp). GPL-3.0-or-later.
//
//   comprobar_partida lib7ksim.so DATOS CONFIG PARTIDA
//
// Sale con 0 si se puede jugar y con NO_SIRVE si no. Cualquier otra cosa es que no se pudo probar, y de la partida no dice nada.
// No escribe ningún archivo. Mira también el .TRASPASO, si hay uno al lado.
#include "sim.h"

#include <dlfcn.h>
#include <initializer_list>
#include <signal.h>
#include <stdio.h>
#include <string.h>
#ifndef _WIN32
#include <sys/resource.h>
#endif
#include <unistd.h>
#ifdef _WIN32
#include <shellapi.h>
#include <string>
#endif

enum { NO_SIRVE = 3, NO_SE_PUDO = 4, PASOS = 40, SEGUNDOS = 5, MEGAS = 2048 };

static void no_sirve(int)
{
	_exit(NO_SIRVE);
}

#ifdef _WIN32
static LONG WINAPI se_cayo(EXCEPTION_POINTERS *)
{
	TerminateProcess(GetCurrentProcess(), NO_SIRVE);
	return EXCEPTION_EXECUTE_HANDLER;
}

// Lo mismo que abajo. El tiempo lo cuida quien lo llama
static void poner_limites()
{
	ULONG pila = 65536;
	SetThreadStackGuarantee(&pila);
	SetErrorMode(SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX);
	SetUnhandledExceptionFilter(se_cayo);
	signal(SIGABRT, no_sirve);
	JOBOBJECT_EXTENDED_LIMIT_INFORMATION tope = {};
	tope.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_PROCESS_MEMORY;
	tope.ProcessMemoryLimit = SIZE_T(MEGAS) << 20;
	HANDLE grupo = CreateJobObjectW(nullptr, nullptr);
	SetInformationJobObject(grupo, JobObjectExtendedLimitInformation, &tope, sizeof(tope));
	AssignProcessToJobObject(grupo, GetCurrentProcess());
}
#else

// Las caídas salen por acá, sin el informe de errores del sistema. El tiempo es de procesador y no de reloj: con la PC ocupada, una buena
// tarda más. Y la memoria, porque una cantidad dañada puede pedir toda la que haya
static void poner_limites()
{
	static char pila[65536];			// para cuando lo que se acabó es la pila
	stack_t otra = {};
	otra.ss_sp = pila;
	otra.ss_size = sizeof(pila);
	sigaltstack(&otra, nullptr);
	struct sigaction hacer = {};
	hacer.sa_handler = no_sirve;
	hacer.sa_flags = SA_ONSTACK;
	for( int cual : { SIGSEGV, SIGBUS, SIGFPE, SIGILL, SIGABRT, SIGXCPU } )
		sigaction(cual, &hacer, nullptr);
	rlimit tiempo = { SEGUNDOS, SEGUNDOS+1 }, memoria = { rlim_t(MEGAS) << 20, rlim_t(MEGAS) << 20 };
	setrlimit(RLIMIT_CPU, &tiempo);
	setrlimit(RLIMIT_AS, &memoria);
}
#endif

int main(int cuantos, char **args)
{
#ifdef _WIN32		// los de main() no traen bien las tildes
	static std::string textos[5];
	static char *punteros[5];
	wchar_t **anchos = CommandLineToArgvW(GetCommandLineW(), &cuantos);
	for( int i = 0; anchos && i < cuantos && i < 5; i++ )
	{
		textos[i].resize(WideCharToMultiByte(CP_UTF8, 0, anchos[i], -1, nullptr, 0, nullptr, nullptr));
		WideCharToMultiByte(CP_UTF8, 0, anchos[i], -1, &textos[i][0], textos[i].size(), nullptr, nullptr);
		punteros[i] = &textos[i][0];
	}
	args = punteros;
#endif
	if( cuantos != 5 )
		return NO_SE_PUDO;
	void *lib = dlopen(args[1], RTLD_NOW | RTLD_LOCAL | RTLD_NODELETE);
	auto pedir = lib ? (const SimApi *(*)(void)) dlsym(lib, "sim_api") : nullptr;
	const SimApi *sim = pedir ? pedir() : nullptr;
	if( !sim || sim->version != SIM_VERSION )
		return NO_SE_PUDO;

	SimOpciones o = {};
	o.datos = args[2];
	o.config = args[3];
	if( sim->preparar(&o) != SIM_SIGUE )		// lo que falle acá no es de la partida
		return NO_SE_PUDO;
	o.modo = SIM_CARGAR;
	o.partida = args[4];
	poner_limites();
	if( sim->iniciar(&o) != SIM_SIGUE || !sim->foto() )
		_exit(NO_SIRVE);
	int32_t sigue = SIM_SIGUE;
	for( int i = 0; i < PASOS && sigue == SIM_SIGUE; i++ )
		sigue = sim->paso();
	_exit(sigue == SIM_ERROR || !sim->foto() ? NO_SIRVE : 0);
}
