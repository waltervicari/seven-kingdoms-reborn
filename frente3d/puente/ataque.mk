# La simulación con el detector de gcc de accesos a memoria ajena (ASan), y con prueba/ataque.cpp, que le manda órdenes
# rotas o tramposas. Lo usa "./sk probar ataque". No toca lo que arma el Makefile. GPL-3.0-or-later.
#   obj-ataque/lib7ksim.so          con el detector
#   obj-ataque/rapida/lib7ksim.so   sin él, para las partidas en red: los .o de siempre y ataque.cpp
include Makefile

DETECTOR  = -fsanitize=address,bounds,null -fno-sanitize-recover=bounds,null -fno-omit-frame-pointer
OBJ_ATAQUE = $(patsubst obj/%,obj-ataque/%,$(OBJ_SIM)) obj-ataque/ataque.o
ENLAZAR   = $(CXX) -shared -Wl,-Bsymbolic -Wl,--gc-sections -Wl,--version-script=prueba/ataque.map $(addprefix -Wl$(,)--wrap=,$(ENVUELTAS))
LIBS_SIM  = $(filter-out -lSDL2 -lopenal -lcurl,$(SIM_LIBS))

ataque: obj-ataque/lib7ksim.so obj-ataque/rapida/lib7ksim.so obj/probar_sim

# font_san es de pantalla: con el detector, el enlazador no llega a sacar todas las funciones que la nombran
obj-ataque/lib7ksim.so: $(OBJ_ATAQUE) prueba/ataque.map ataque.mk
	@$(ENLAZAR) $(DETECTOR) -Wl,--defsym=font_san=0 -o $@ $(OBJ_ATAQUE) $(LIBS_SIM)

obj-ataque/rapida/lib7ksim.so: $(OBJ_SIM) obj-ataque/rapida/ataque.o prueba/ataque.map ataque.mk
	@$(ENLAZAR) -Wl,--no-undefined -o $@ $(OBJ_SIM) obj-ataque/rapida/ataque.o $(LIBS_SIM)

obj-ataque/juego/%.o: $(JUEGO)/src/%.cpp obj/opciones ataque.mk
	@mkdir -p $(@D)
	@$(CXX) $(OPC_SIM) $(DETECTOR) -w -c $< -o $@

obj-ataque/sim/%.o: sim/%.cpp obj/opciones ataque.mk
	@mkdir -p $(@D)
	@$(CXX) $(patsubst -I$(JUEGO)/%,-isystem $(JUEGO)/%,$(OPC_SIM)) $(DETECTOR) -w -c $< -o $@

obj-ataque/ataque.o: prueba/ataque.cpp obj/opciones ataque.mk
	@mkdir -p $(@D)
	@$(CXX) $(patsubst -I$(JUEGO)/%,-isystem $(JUEGO)/%,$(OPC_SIM)) -Isim $(DETECTOR) -Wall -c $< -o $@

obj-ataque/rapida/ataque.o: prueba/ataque.cpp obj/opciones ataque.mk
	@mkdir -p $(@D)
	@$(CXX) $(patsubst -I$(JUEGO)/%,-isystem $(JUEGO)/%,$(OPC_SIM)) -Isim -Wall -c $< -o $@

-include $(OBJ_ATAQUE:.o=.d) obj-ataque/rapida/ataque.d
