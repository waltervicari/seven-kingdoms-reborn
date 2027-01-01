# El puente para Windows, con mingw-w64 y desde Linux: ver windows/LEEME.md. Lo mismo que el Makefile de al lado, menos lo que en Linux dice configure.
# GPL-3.0-or-later. Parte de 7k-moderno.
#
#   make -f windows.mk              ../bin/7ksim.dll y ../bin/libpuente.windows.template_debug.x86_64.dll, y obj-windows/probar_sim.exe
#   make -f windows.mk ensayo       las ramas USE_WINDOWS de las reglas, compiladas y corridas en Linux: obj/ensayo/7ksim.so
#   make -f windows.mk probar-compat
MINGW     ?= x86_64-w64-mingw32-
CXX_WIN    = $(MINGW)g++-posix
GODOT_CPP ?= $(HOME)/.local/share/7k-moderno/godot-cpp-10.0.1
SIN_RUTAS  = -ffile-prefix-map=$(GODOT_CPP)=godot-cpp -ffile-prefix-map=$(abspath ../..)=.      # que lo compilado no diga en qué carpeta de qué PC se hizo
JUEGO      = ../../juego
BIN        = ../bin
SIM        = $(BIN)/7ksim.dll
PUENTE     = $(BIN)/libpuente.windows.template_debug.x86_64.dll
O          = obj-windows
E          = obj/ensayo

COMPROBAR  = $(BIN)/comprobar_partida.exe

all: $(SIM) $(PUENTE) $(COMPROBAR) $(O)/probar_sim.exe

# La lista de archivos es la misma, y además sin los de red
FRONTERA = ../../herramientas/frontera.py
SIN     := $(shell python3 $(FRONTERA) --fuera-de-la-biblioteca)
lista    = $(filter %.cpp,$(shell sed -n '/_SOURCES *=/,/[^\\]$$/p' $(JUEGO)/src/$(1)Makefile.am))
FUENTES := $(filter-out $(SIN),$(call lista,)) $(addprefix enet/,$(call lista,enet/)) imgfun/generic/CRC.cpp
SIM_CPP := $(wildcard sim/*.cpp)

# Las del juego, con las mismas -O1 y 387 de ./sk compilar. Las que cambian:
#   -fwrapv               en Windows long tiene 32 bits, y el azar cuenta con que al pasarse da la vuelta
#   -mno-ms-bitfields     las estructuras, como en Linux
#   __USE_MINGW_ANSI_STDIO     printf redondea y escribe como en Linux
OPC_REGLAS = -g -O1 -fsigned-char -mfpmath=387 -ffloat-store -fwrapv -ffunction-sections -fdata-sections -MD -MP \
             -include windows/config.h -include windows/forzado.h -Iwindows -Iwindows/compat -Iwindows/enet -I$(JUEGO)/include -DHAVE_CONFIG_H \
             -DPACKAGE_DATA_DIR='"/no-instalado"' -DLOCALE_DIR='"/no-instalado"'
OPC_WIN    = $(DEFENSA) -mno-ms-bitfields -D__USE_MINGW_ANSI_STDIO=1 -D_WIN32_WINNT=0x0A00
# Si algo de afuera se pasa de un lugar de la memoria, el programa se cierra en vez de seguir. En Linux, gcc ya viene con esto puesto; mingw, no
DEFENSA    = -fstack-protector-strong -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=2
# y en lo que lee lo que mandan otros jugadores, además, cada índice; y lo que se arma para mandar nace en cero
INDICES    = -fsanitize=bounds -fsanitize-undefined-trap-on-error -ftrivial-auto-var-init=zero
DE_LA_RED  = enet/multiplayer OREMOTE OREMOTE2 OREMOTEM OREMOTEQ RemoteCheck RemoteJoin OERRCTRL OCRC_STO
$(patsubst %,$(O)/juego/%.o,$(DE_LA_RED)) $(O)/sim/red.o: OPC_WIN += $(INDICES)
PRINTF     = -Wl,--wrap=__mingw_vsnprintf -Wl,--wrap=__mingw_vsprintf
ESTATICO   = -static -static-libgcc -static-libstdc++
ENET      := $(wildcard windows/enet/*.c)      # la de jugar en red, 1.3.17, sin tocar: la misma versión que usa Linux, que del Windows no viene
LIBS_ENET  = -lws2_32 -lwinmm

OBJ_SIM = $(patsubst %.cpp,$(O)/juego/%.o,$(FUENTES)) $(patsubst sim/%.cpp,$(O)/sim/%.o,$(SIM_CPP)) $(O)/sistema.o $(O)/memoria.o $(O)/iconv.o $(O)/printf.o $(patsubst windows/enet/%.c,$(O)/enet/%.o,$(ENET))

$(O)/enet/%.o: windows/enet/%.c windows.mk
	@mkdir -p $(@D)
	@$(MINGW)gcc-posix -g -O2 -w $(DEFENSA) -D_WIN32_WINNT=0x0A00 -Iwindows/enet -c $< -o $@

$(O)/ausentes.o: windows/ausentes.py $(OBJ_SIM)
	@python3 windows/ausentes.py $(MINGW) $(O)/ausentes.s $(OBJ_SIM)
	@$(MINGW)gcc-posix -c $(O)/ausentes.s -o $@

$(SIM): $(OBJ_SIM) $(O)/ausentes.o windows.mk
	@mkdir -p $(@D)
	@echo "enlazando $(@F)"
	@$(CXX_WIN) -shared $(ESTATICO) -Wl,--gc-sections -Wl,--exclude-all-symbols -Wl,--wrap=atexit $(PRINTF) -o $@.nuevo $(OBJ_SIM) $(O)/ausentes.o $(LIBS_ENET)
	@mv $@.nuevo $@

$(O)/juego/%.o: $(JUEGO)/src/%.cpp windows.mk
	@mkdir -p $(@D)
	@$(CXX_WIN) $(OPC_REGLAS) $(OPC_WIN) -w -c $< -o $@

$(O)/sim/%.o: sim/%.cpp windows.mk
	@mkdir -p $(@D)
	@echo "$<"
	@$(CXX_WIN) $(OPC_REGLAS) $(OPC_WIN) -w -c $< -o $@

$(O)/sistema.o: windows/sistema.cpp windows/windows.h windows.mk
	@mkdir -p $(@D)
	@$(CXX_WIN) -g -O1 -Wall $(OPC_WIN) -Iwindows -c $< -o $@

$(O)/memoria.o: windows/memoria.cpp windows.mk
	@mkdir -p $(@D)
	@$(CXX_WIN) -g -O1 -Wall $(DEFENSA) -c $< -o $@

$(O)/printf.o: windows/printf.cpp windows.mk
	@mkdir -p $(@D)
	@$(CXX_WIN) -g -O1 -Wall $(OPC_WIN) -c $< -o $@
	@$(CXX_WIN) -g -O1 -w -DPROBAR $(OPC_WIN) $(ESTATICO) $(PRINTF) $< -o $(O)/probar_printf.exe

$(O)/iconv.o: windows/compat/iconv.cpp windows/compat/iconv.h windows.mk
	@mkdir -p $(@D)
	@$(CXX_WIN) -g -O1 -Wall -c $< -o $@

$(O)/probar_sim.exe: prueba/probar_sim.cpp sim/sim.h windows/dlfcn.h windows.mk
	@mkdir -p $(@D)
	@$(CXX_WIN) -std=gnu++17 -O2 -g -w $(OPC_WIN) $(ESTATICO) -Isim -Iwindows $< -o $@

$(COMPROBAR): comprobar/comprobar_partida.cpp sim/sim.h windows/dlfcn.h windows.mk
	@mkdir -p $(@D)
	@$(CXX_WIN) -std=gnu++17 -O2 -g -Wall $(OPC_WIN) $(ESTATICO) -mwindows -Isim -Iwindows $< -o $@.nuevo
	@mv $@.nuevo $@

# ------------------------------------------------------------------ la extensión de Godot

OPC_PUENTE = -std=c++17 -O2 -g1 -fno-exceptions -Wall -MMD -MP -Isim $(OPC_WIN) \
             -DWINDOWS_ENABLED -DDEBUG_ENABLED -DTHREADS_ENABLED -DHOT_RELOAD_ENABLED -DGDEXTENSION \
             -isystem $(GODOT_CPP)/include -isystem $(GODOT_CPP)/gen/include $(SIN_RUTAS)
OBJ_PUENTE = $(patsubst src/%.cpp,$(O)/puente/%.o,$(wildcard src/*.cpp))

$(PUENTE): $(OBJ_PUENTE) $(GODOT_CPP)/bin/libgodot-cpp.windows.template_debug.x86_64.a
	@mkdir -p $(@D)
	@echo "enlazando $(@F)"
	@$(CXX_WIN) -shared $(ESTATICO) -Wl,--no-undefined -o $@.nuevo $^
	@mv $@.nuevo $@

$(O)/puente/%.o: src/%.cpp windows.mk
	@mkdir -p $(@D)
	@echo "$<"
	@$(CXX_WIN) $(OPC_PUENTE) -c $< -o $@

# ------------------------------------------------------------------ el ensayo, en Linux

OBJ_E = $(patsubst %.cpp,$(E)/juego/%.o,$(FUENTES)) $(patsubst sim/%.cpp,$(E)/sim/%.o,$(SIM_CPP)) $(E)/sistema_posix.o $(E)/memoria.o $(E)/iconv.o
OPC_E = -DSIN_RED $(OPC_REGLAS) -isystem windows/ensayo/incluir -fPIC -fvisibility=hidden

ensayo: $(E)/7ksim.so
	g++ -std=c++17 -fsyntax-only -Wall -Iwindows -isystem windows/ensayo/incluir windows/sistema.cpp

$(E)/7ksim.so: $(OBJ_E) windows.mk
	@g++ -shared -Wl,-Bsymbolic -Wl,--no-undefined -Wl,--gc-sections -Wl,--version-script=sim/exporta.map -Wl,--wrap=__cxa_atexit -o $@ $(OBJ_E)

$(E)/juego/%.o: $(JUEGO)/src/%.cpp windows.mk
	@mkdir -p $(@D)
	@g++ $(OPC_E) -w -c $< -o $@

$(E)/sim/%.o: sim/%.cpp windows.mk
	@mkdir -p $(@D)
	@g++ $(OPC_E) -w -c $< -o $@

$(E)/sistema_posix.o: windows/ensayo/sistema_posix.cpp windows.mk
	@mkdir -p $(@D)
	@g++ -g -O1 -Wall -fPIC -Iwindows -isystem windows/ensayo/incluir -c $< -o $@

$(E)/memoria.o: windows/memoria.cpp windows.mk
	@mkdir -p $(@D)
	@g++ -g -O1 -Wall -fPIC -c $< -o $@

$(E)/iconv.o: windows/compat/iconv.cpp windows.mk
	@mkdir -p $(@D)
	@g++ -g -O1 -Wall -fPIC -c $< -o $@

probar-compat:
	@mkdir -p obj
	@g++ -O2 -w windows/compat/probar.cpp windows/compat/iconv.cpp -o obj/probar_compat && obj/probar_compat

clean:
	rm -rf $(O) $(E) $(SIM) $(PUENTE) $(COMPROBAR)

.PHONY: all clean ensayo probar-compat
-include $(OBJ_SIM:.o=.d) $(OBJ_PUENTE:.o=.d) $(OBJ_E:.o=.d)
