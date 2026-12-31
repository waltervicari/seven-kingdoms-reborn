# Las reglas del juego, compiladas otra vez con el detector de cuentas sin definir de gcc (UBSan), en .sk/7kaa-detector.
# No toca lo que compila "./sk compilar". Lo usa "./sk probar sin-definir": make -f pruebas/vigilar/detector.mk, desde la raíz.
# Sólo las reglas, que son los mismos archivos de lib7ksim.so (los dice frontera.py): la pantalla, el sonido y la red van con los .o de siempre.
# -r: sin las reglas propias de make, que recompilarían por su cuenta los .o del juego
MAKEFLAGS += -r
JUEGO = juego
top_builddir = $(JUEGO)
DONDE = .sk/7kaa-detector
# Las opciones, de lo que armó configure: tienen que ser las del juego
$(foreach v,CXXFLAGS GLOBAL_CFLAGS SDL_CFLAGS OPENAL_CFLAGS ENET_CFLAGS CURL_CFLAGS LIBS,\
  $(eval SIM_$(v) := $(shell sed -n 's/^$(v) = //p' $(JUEGO)/src/Makefile 2>/dev/null)))
# "undefined" en gcc no trae estas dos: pasar a entero un decimal que no entra, y dividir decimales por cero
DETECTOR = -fsanitize=undefined,float-cast-overflow,float-divide-by-zero
OPC = $(SIM_CXXFLAGS) $(SIM_GLOBAL_CFLAGS) $(SIM_SDL_CFLAGS) $(SIM_OPENAL_CFLAGS) $(SIM_ENET_CFLAGS) $(SIM_CURL_CFLAGS) \
      -I$(JUEGO)/include -DHAVE_CONFIG_H -DPACKAGE_DATA_DIR='"/no-instalado"' -DLOCALE_DIR='"/no-instalado"' $(DETECTOR) -w

SIN    := $(shell python3 herramientas/frontera.py --fuera-de-la-biblioteca)
REGLAS := $(filter-out $(SIN),$(filter %.cpp,$(shell sed -n '/_SOURCES *=/,/[^\\]$$/p' $(JUEGO)/src/Makefile.am)))
OBJ     = $(REGLAS:%.cpp=$(DONDE)/%.o)
RESTO   = $(filter-out $(REGLAS:%.cpp=$(JUEGO)/src/%.o),$(wildcard $(JUEGO)/src/*.o))
BIBLIOTECAS = $(shell find $(JUEGO)/src -mindepth 2 -name '*.a')

$(DONDE)/7kaa: $(OBJ) $(DONDE)/testigo.o $(RESTO) $(BIBLIOTECAS)
	@test -n '$(SIN)' || { echo "frontera.py no dijo qué archivos son de pantalla"; exit 1; }
	@g++ $(DETECTOR) -o $@.nuevo $^ $(SIM_LIBS)
	@mv $@.nuevo $@

$(DONDE)/%.o: $(JUEGO)/src/%.cpp $(DONDE)/opciones pruebas/vigilar/detector.mk
	@g++ $(OPC) -MD -MP -c $< -o $@

$(DONDE)/testigo.o: pruebas/vigilar/testigo.cpp $(DONDE)/opciones pruebas/vigilar/detector.mk
	@g++ $(OPC) -c $< -o $@

# Estos tres nombran las clases de las partidas de la versión 1, que tienen métodos virtuales declarados y sin escribir: el control del tipo
# de cada objeto necesita su tabla, que no existe
$(DONDE)/OGF_REC.o $(DONDE)/OGF_V1.o $(DONDE)/OGFILE3.o: OPC += -fno-sanitize=vptr

# Cambia sólo si cambian las opciones o el compilador: ahí se recompila todo
$(DONDE)/opciones: FORCE
	@mkdir -p $(@D)
	@test -n '$(SIM_GLOBAL_CFLAGS)' || { echo "falta ./sk compilar: de ahí salen las opciones del juego"; exit 1; }
	@g++ --version | head -1 > $@.nueva
	@echo '$(subst ','\'',$(OPC))' >> $@.nueva
	@cmp -s $@.nueva $@ || cp $@.nueva $@

FORCE:

-include $(OBJ:.o=.d)
