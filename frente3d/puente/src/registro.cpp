// Registro de la extensión en Godot. GPL-3.0-or-later.
#include "casas.h"
#include "relieve.h"
#include "simulacion.h"

#include <godot_cpp/core/class_db.hpp>
#include <godot_cpp/godot.hpp>

static void iniciar(godot::ModuleInitializationLevel nivel) {
	if (nivel == godot::MODULE_INITIALIZATION_LEVEL_SCENE) {
		GDREGISTER_CLASS(Simulacion);
		GDREGISTER_CLASS(Relieve);
		GDREGISTER_ABSTRACT_CLASS(Casas);
	}
}

static void terminar(godot::ModuleInitializationLevel) {}

extern "C" GDExtensionBool GDE_EXPORT puente_iniciar(GDExtensionInterfaceGetProcAddress obtener,
		GDExtensionClassLibraryPtr biblioteca, GDExtensionInitialization *inicio) {
	godot::GDExtensionBinding::InitObject init(obtener, biblioteca, inicio);
	init.register_initializer(iniciar);
	init.register_terminator(terminar);
	init.set_minimum_library_initialization_level(godot::MODULE_INITIALIZATION_LEVEL_SCENE);
	return init.init();
}
