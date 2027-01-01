# El puente entre la simulación (C++ de juego/) y Godot. GPL-3.0-or-later.
# Se compila con "./sk puente"; ./sk godot lo hace solo si hace falta.
#
# Son dos bibliotecas, porque los dos lados definen String, Node, Error... y piden opciones distintas:
#   lib7ksim.so   los fuentes del juego menos los de pantalla y sonido, y sim/, con las opciones del juego. No usa SDL ni
#                 OpenAL. Sólo exporta sim_api() (sim/sim.h).
#                 Al lado puede ir libenet.so.7: el instalador la lleva para quien no la tiene.
#   libpuente.so  la extensión de Godot (src/). Abre la otra con dlopen al empezar una partida, así que el
#                 editor nunca carga código del juego.
# Y un programa chico, comprobar_partida: prueba una partida guardada en otro proceso antes de cargarla.
# Ningún .cpp puede incluir a la vez cabeceras del juego y de Godot.

GODOT_CPP ?= $(HOME)/.local/share/7k-moderno/godot-cpp-10.0.1
SIN_RUTAS  = -ffile-prefix-map=$(GODOT_CPP)=godot-cpp -ffile-prefix-map=$(abspath ../..)=.      # que lo compilado no diga en qué carpeta de qué PC se hizo
JUEGO      = ../../juego
BIN        = ../bin
PUENTE     = $(BIN)/libpuente.linux.template_debug.x86_64.so
SIM        = $(BIN)/lib7ksim.so
COMPROBAR  = $(BIN)/comprobar_partida

all: $(SIM) $(PUENTE) $(COMPROBAR) obj/probar_sim

# ------------------------------------------------------------------ la simulación
#
# Las opciones salen de lo que armó configure (./sk compilar), para que no puedan ser otras que las del juego
# 2D: con -mfpmath=387 el redondeo depende de ellas, y hasta puede depender de -O. Acá sólo se suma -fPIC.
top_builddir = $(JUEGO)
$(foreach v,CXXFLAGS GLOBAL_CFLAGS SDL_CFLAGS OPENAL_CFLAGS ENET_CFLAGS CURL_CFLAGS LIBS,\
  $(eval SIM_$(v) := $(shell sed -n 's/^$(v) = //p' $(JUEGO)/src/Makefile 2>/dev/null)))

# La lista de archivos es la del juego, sin los de pantalla y sin los que reemplaza sim/aislar.cpp: los dice frontera.py.
# En los que quedan todavía hay funciones de dibujo sueltas. Cada función va en su sección, y --gc-sections saca las que nadie
# llama: si una regla o el puente usaran una, el enlace falla porque le faltan la pantalla y SDL.
FRONTERA = ../../herramientas/frontera.py
SIN     := $(shell python3 $(FRONTERA) --fuera-de-la-biblioteca)
lista    = $(filter %.cpp,$(shell sed -n '/_SOURCES *=/,/[^\\]$$/p' $(JUEGO)/src/$(1)Makefile.am))
FUENTES := $(filter-out $(SIN),$(call lista,)) $(addprefix enet/,$(call lista,enet/)) imgfun/generic/CRC.cpp
OBJ_SIM = $(patsubst %.cpp,obj/juego/%.o,$(FUENTES)) $(patsubst sim/%.cpp,obj/sim/%.o,$(wildcard sim/*.cpp))
OPC_SIM = $(SIM_CXXFLAGS) $(SIM_GLOBAL_CFLAGS) $(SIM_SDL_CFLAGS) $(SIM_OPENAL_CFLAGS) $(SIM_ENET_CFLAGS) \
          $(SIM_CURL_CFLAGS) -I$(JUEGO)/include -DHAVE_CONFIG_H -DPACKAGE_DATA_DIR='"/no-instalado"' \
          -DLOCALE_DIR='"/no-instalado"' -fPIC -fvisibility=hidden -ffunction-sections -fdata-sections -MD -MP
# -MD y no -MMD: sim/ toma las cabeceras del juego con -isystem, y ésas -MMD no las anota: al cambiar una, sim/ quedaba compilado con la vieja

# Lo que en vez de ir a libc va a sim/aislar.cpp
ENVUELTAS = fopen access stat mkdir remove rename glob chdir getenv abort _Exit __cxa_atexit

# Lo que lee lo que mandan otros jugadores: si un índice se pasa, el programa se cierra en vez de seguir. Y lo que se arma para mandar nace en cero
DE_LA_RED = enet/multiplayer OREMOTE OREMOTE2 OREMOTEM OREMOTEQ RemoteCheck RemoteJoin OERRCTRL OCRC_STO
OBJ_RED = $(patsubst %,obj/juego/%.o,$(DE_LA_RED)) obj/sim/red.o
$(OBJ_RED): INDICES = -fsanitize=bounds -fsanitize-undefined-trap-on-error -ftrivial-auto-var-init=zero
# y las direcciones de las funciones de afuera quedan de sólo lectura
DEFENSA = -Wl,-z,relro,-z,now

$(SIM): $(OBJ_SIM) sim/exporta.map $(FRONTERA) Makefile
	@test -n '$(SIN)' || { echo "frontera.py no dijo qué archivos son de pantalla"; exit 1; }
	@mkdir -p $(@D)
	@echo "enlazando $(@F)"
	@$(CXX) -shared $(DEFENSA) -Wl,-Bsymbolic -Wl,--no-undefined -Wl,--gc-sections -Wl,--version-script=sim/exporta.map \
		-Wl,-rpath,'$$ORIGIN' $(addprefix -Wl$(,)--wrap=,$(ENVUELTAS)) -o $@.nuevo $(OBJ_SIM) $(filter-out -lSDL2 -lopenal -lcurl,$(SIM_LIBS))
	@mv $@.nuevo $@

, := ,

obj/juego/%.o: $(JUEGO)/src/%.cpp obj/opciones
	@mkdir -p $(@D)
	@$(CXX) $(OPC_SIM) $(INDICES) -w -c $< -o $@

obj/sim/%.o: sim/%.cpp obj/opciones
	@mkdir -p $(@D)
	@echo "$<"
	@$(CXX) $(patsubst -I$(JUEGO)/%,-isystem $(JUEGO)/%,$(OPC_SIM)) $(INDICES) -Wall -c $< -o $@

# obj/opciones no sabe de INDICES: si cambia, una carpeta ya compilada se quedaba sin la protección
$(OBJ_RED): Makefile

# Cambia sólo si cambian las opciones: ahí se recompila todo
obj/opciones: FORCE
	@mkdir -p $(@D)
	@test -n '$(SIM_GLOBAL_CFLAGS)' || { echo "falta ./sk compilar: de ahí salen las opciones del juego"; exit 1; }
	@echo '$(subst ','\'',$(CXX) $(OPC_SIM))' | cmp -s - $@ || echo '$(subst ','\'',$(CXX) $(OPC_SIM))' > $@

FORCE:

# ------------------------------------------------------------------ el que prueba una partida antes de cargarla

$(COMPROBAR): comprobar/comprobar_partida.cpp sim/sim.h Makefile
	@mkdir -p $(@D)
	@echo "$<"
	@$(CXX) -std=c++17 -O2 -g -Wall -Isim $< -o $@.nuevo -ldl
	@mv $@.nuevo $@

# ------------------------------------------------------------------ el programa de prueba, sin Godot

obj/probar_sim: prueba/probar_sim.cpp prueba/por_internet.h sim/sim.h
	@mkdir -p $(@D)
	@echo "$<"
	@$(CXX) -std=c++17 -O2 -g -Wall -Isim $< -o $@ -ldl

# ------------------------------------------------------------------ la extensión de Godot

OBJ_PUENTE = $(patsubst src/%.cpp,obj/puente/%.o,$(wildcard src/*.cpp))
OPC_PUENTE = -std=c++17 -fPIC -O2 -g1 -fvisibility=hidden -fno-exceptions -Wall -MMD -MP -Isim \
             -DLINUX_ENABLED -DUNIX_ENABLED -DDEBUG_ENABLED -DTHREADS_ENABLED -DHOT_RELOAD_ENABLED -DGDEXTENSION \
             -isystem $(GODOT_CPP)/include -isystem $(GODOT_CPP)/gen/include $(SIN_RUTAS)

$(PUENTE): $(OBJ_PUENTE)
	@mkdir -p $(@D)
	@echo "enlazando $(@F)"
	@$(CXX) -shared $(DEFENSA) -Wl,-Bsymbolic -Wl,--no-undefined -o $@.nuevo $^ \
		$(GODOT_CPP)/bin/libgodot-cpp.linux.template_debug.x86_64.a -ldl
	@mv $@.nuevo $@

obj/puente/%.o: src/%.cpp Makefile
	@mkdir -p $(@D)
	@echo "$<"
	@$(CXX) $(OPC_PUENTE) -c $< -o $@

clean:
	rm -rf obj $(PUENTE) $(SIM) $(COMPROBAR)

.PHONY: all clean FORCE
-include $(OBJ_SIM:.o=.d) $(OBJ_PUENTE:.o=.d)
