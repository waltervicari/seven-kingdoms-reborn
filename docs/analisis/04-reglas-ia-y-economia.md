# 04 · Reglas de juego que no se pueden romper: economía, guerra, espías, diplomacia, IA

Rutas relativas a `juego/src/` (`.cpp`) y `juego/include/` (`.h`). Base **2.15.7**; líneas verificadas contra el commit `03433b1`.
Si no coinciden, buscá por nombre de función.

Cómo leer la certeza: **[M]** medido ejecutando el juego (2026-12-24) · sin marca: leído en el código, no trazado · **[I]** inferido.

## 1. Lo esencial

1. **Las etapas 1 (idiomas) y 2 (gráficos) no cambian la simulación ni en un bit.** La prueba es
   `./sk probar simulacion`: compara el hash del estado contra `pruebas/referencia/`. Si cambia y tu tarea no era
   cambiar una regla, rompiste algo. No uses `--actualizar-referencia` para que pase.
2. **El hash dice que algo cambió, no si quedó bien.** Cuando se cambia una regla a propósito, lo que se comprueba
   son los invariantes de la sección 4: `./sk probar invariantes` (2 s).
3. **`-speed 9` no es rápido** (la tecla 9 sí: pone 99): da unos 9 cuadros/s **[M]**, 2,2 h para 20 años de juego. Sólo `-speed 99` corre
   sin esperas (`Sys::should_next_frame`, OSYS.cpp:1346): 20 años en 1 a 9 s **[M]**.
4. **La referencia sólo cubre la dificultad "muy fácil"**: 3 reinos de IA **[M]**, Fryhtans defensivos, sin terremotos y
   sin reinos nuevos (tablas en OCONFIG.cpp:40-54). Lo que toque esas reglas hay que probarlo aparte.

Qué da el mismo hash y qué no **[M]** (más casos en el documento 01, sección 5):

| Comparación | Alcance | Resultado |
|---|---|---|
| Misma semilla, 3 corridas | partida completa (15 años) | idéntico |
| Inglés, español, alemán, ruso y francés **con ventana** y catálogo abierto | 9.000 cuadros con jugador | idéntico. Con `-noif` no se traduce nada: ahí la prueba no vale |
| `-O1` con x87 (`./sk`) contra `-O2` con SSE2 | 4 semillas de referencia, 401 puntos cada una | idéntico |
| Con interfaz (Xvfb) contra `-noif` | 1 semilla, 20.000 cuadros (5 años y medio) | idéntico |
| **Una** llamada extra a `misc.random()` en el día 100 | 3 años | otra partida: distintos pueblos, unidades y caja |

## 2. Reloj de la simulación

- `Sys::process` (SysGame.cpp:410) es el paso fijo. Orden: unidades, edificios, pueblos, naciones, proyectiles, mundo,
  efectos; al cerrar el día, fecha, sitios, rebeldes, espías, materias primas, mensajes. El orden es regla.
- **El día dura 10 cuadros**, igual que el ciclo de los objetos: `++day_frame_count >= FRAMES_PER_DAY` (SysGame.cpp:486) y
  `i%FRAMES_PER_DAY == frame_count%FRAMES_PER_DAY` (OTOWNA.cpp:190, OFIRMA.cpp:379, ONATIONA.cpp:318, OUNITA.cpp:544). Cada
  objeto pasa por `next_day` una vez por fecha, y lo que mira sólo la fecha, como el impuesto del 1 de enero (OTOWN.cpp:521), se
  cobra una vez. **[M]**, 60 partidas: 0 pasadas dobles en 10,8 millones, 0 cobros dobles en 18.084. Un año son 3.650 cuadros.
- El dibujo va entre `misc.lock_seed()` y `unlock_seed()` (OSYS.cpp:733-736). Fuera de `process()` la semilla sólo se
  bloquea en multijugador (OSYS.cpp:738-739): código de interfaz que llame a `misc.random()` altera la partida de un jugador.

## 3. Mapa: qué archivo implementa cada regla

### Pueblos (Village) — `OTOWN.cpp`, constantes en OTOWN.h:49-82
| Regla | Dónde | Detalle |
|---|---|---|
| Ciclo diario | `next_day` :358 | crecimiento cada 30 días; objetivos, migración, rebelión y rendición cada 15; lealtad cada 5 |
| Comida | `process_food` :657 | cada campesino produce 30/año; cada persona consume 10/año (GAMEDEF.h:109-110) |
| Crecimiento | `population_grow` :1104 | más rápido con calidad de vida; tope 60; nada si hay defensores afuera |
| Lealtad (Loyalty) | `update_target_loyalty` :1195, `update_loyalty` :1365 | armonía racial, reputación, empleo, rey de la misma raza, fuertes propios (+) y enemigos (−) |
| Resistencia (independientes) | `update_target_resistance` :1461, `update_resistance` :1550 | 100 − influencia, sólo para la raza del general; sólo baja; en cero el pueblo se entrega |
| Influencia del fuerte | `camp_influence` :1527 | 2/3 del liderazgo, +1/3 si rey y general comparten raza, + reputación/2, tope 100 |
| Impuesto anual | `collect_yearly_tax` :1617 | 5 por persona, no baja lealtad |
| Impuesto especial | `collect_tax` :1628 | necesita fuerte propio enlazado; −10 de lealtad más penalidad por repetir |
| Subsidio (Grant) | `reward` :1690, `grant_to_non_own_town` :4477 | 10 por persona, +10; ajeno 30 por persona, −10 de resistencia |
| Rendición | `think_surrender` :1735 | 2/3 de la gente con lealtad ≤29, con fuerte enemigo y sin fuerte propio |
| Rebelión | `think_rebel` :1842, `OREBEL.cpp` | 2/3 con lealtad ≤29; se rebela el 30-60 % de cada raza descontenta |
| Migración | `think_migrate` :2212 | entre pueblos enlazados, según atractivo |
| Defensa y bajas | `mobilize_defender` :2870, `being_attacked` :2684, `kill_town_people` :3023 | defienden con lealtad ≥50 (reino) o resistencia ≥30 (independiente) |
| Calidad de vida | `update_quality_of_life` :4360 | ventas de 30 días sobre demanda; **supera 100**: visto hasta 489 **[M]** |
| Independientes nuevos | OTOWNA.cpp:254; OTOWNIND.cpp:131 | nacen pueblos; uno de ≥30 personas puede fundar un reino de IA |

### Edificios y comercio — `OFIRM.cpp` y uno por tipo
| Regla | Dónde | Detalle |
|---|---|---|
| Ciclo, gastos, obra | `Firm::next_day` :1560, `pay_expense` :1769, `process_construction` :1376 | sin plata el edificio pierde vida |
| Productividad | `calc_productivity` :2225, `update_worker` :2284 | habilidad × vida de hasta 8 trabajadores, menos sabotaje |
| Enlaces (Links) | `setup_link` :3055 y OTOWN.cpp:3276 | distancia 8 (OTOWNRES.h:44-46); siempre se guardan de los dos lados. Al cargar una partida se agregan los que falten (`setup_link(1)`) |
| Venta y captura | `sell_firm` :1910, `capture_firm` :3375, `change_nation` :3404 | se recupera el 50 % × vida |
| Mina | `FirmMine::produce_raw` OF_MINE.cpp:243 | cada 3 días, baja la reserva; agotado, el sitio desaparece |
| Fábrica | OF_FACT.cpp:264, 292, 392 | 1 materia prima → 1 producto; la ajena se importa y se paga |
| Mercado | OF_MARK.cpp:266, 429, 587 | compra a 1 (materia prima) o 2 (producto), vende a 4; comprar afuera exige tratado comercial |
| Caravana | OU_CARA.cpp:342, 761; OU_CARAT.cpp; límite en OF_MARK.cpp:203 | 3 paradas, 100 **por mercancía** (total visto 300 **[M]**), 1 cada 10 habitantes |
| Barcos y puerto | OU_MARI.cpp, OU_MARIT.cpp; OF_HARB.cpp:287, 437 | 9 unidades a bordo, 3 paradas, 4 barcos por puerto |
| Fuerte (Fort) | OF_CAMP.cpp:362, 479 | entrena soldados hasta el liderazgo del general; sin plata las armas se deterioran |
| Fábrica de guerra | OF_WAR.cpp:112, 153 | cobra al empezar |
| Posada (Inn) | OF_INN.cpp:117, 223 | hasta 6 contratables; cada vez menos con los años |
| Torre de la Ciencia | OF_RESE.cpp:147; OTECHRES.cpp:304, 322, 380 | tecnología madre y nivel máximo; `inc/dec_nation_is_researching` (:354, :365) van de a pares |

Costos anuales: obrero extranjero 10, soldado 10, general 50, espía 100 (OFIRM.h:56, OUNIT.h:123-125). Coinciden con
`juego/doc/src/assorted_costs_amounts.tex`, que es la tabla que lee el jugador: si cambiás un número, cambiá las dos.

### Combate y tropas — `OUNITAT.cpp`, `OUNIT.cpp`
| Regla | Dónde | Detalle |
|---|---|---|
| Daño | `actual_damage` OUNITAT.cpp:823; `hit_target` :108, `hit_firm` :565, `hit_town` :675 | bono de liderazgo si el líder está cerca; dividido por `ATTACK_SLOW_DOWN` 4; a edificios, un tercio |
| Experiencia | `gain_experience` :853 | sube combate del que pega y liderazgo del jefe. Los decimales y el potencial se conservan al entrar y salir de un edificio (`assign_worker` OFIRM.cpp:907, `create_worker_unit` :2463) |
| A quién se ataca | `nation_can_attack` :922 | la IA no ataca a amigos ni aliados |
| Nivel y rango | `set_combat_level` OUNIT.cpp:1836, `set_rank` :1888 | vida máxima = base × combate/100; ascenso +20 de lealtad, degradación −40 |
| Lealtad y traición | `update_loyalty` :1095, `think_betray` :1281, `betray` :1386 | por debajo de 30 puede cambiar de reino |
| Sueldo y comida | `pay_expense` :1646 | sin plata −1 de lealtad por día; sin comida −1 cada 5 días |
| Honor | `reward` :2075 | 30 de costo, +10 |
| Muerte del rey | `king_die` :706; `succeed_king` ONATIONB.cpp:1605 | sin rey, −1 de lealtad cada 3 días |

### Espías — `OSPY.cpp`, `OSPYA.cpp`
Sembrar discordia `process_town_action` OSPY.cpp:373 · sabotaje OSPYA.cpp:249 (skill/5 por espía, máx. 100) · contraespionaje
`catch_spy` OSPYA.cpp:473 · cambio de capa OSPY.cpp:900 (sin enemigos a 5 casillas) · captura de edificio :927 ·
asesinato :1328 y :1427 · espía que llega a rey y entrega el reino :1192. Un espía tiene **dos** naciones,
`true_nation_recno` y `cloaked_nation_recno`: lo que se muestre en pantalla (texto o color) no puede delatar la verdadera.

### Sedes de Poder, seres superiores y Fryhtans
- Sede (Seat of Power): `FirmBase::next_day` OF_BASE.cpp:165 junta rezos (máx. 400); `can_invoke` :644 pide encargado y ≥40;
  invocación en OGODRES.cpp:177. La vida del ser (Greater Being) son sus rezos y se gastan por cuadro: OU_GOD.cpp:54.
- Pergaminos (Scroll of Power): los deja el rey Fryhtan al morir (`UnitMonster::die` OU_MONS.cpp:144); sólo los toma una
  unidad de esa raza (OSITE.cpp:749).
- Guaridas: OF_MONS.cpp:159; sólo en modo ofensivo (:280) se expanden (:1118) y atacan a humanos (:1174), esto último después del día 1000.
  Atacarlas sube la reputación.

### Reinos, diplomacia y victoria — `ONATIONB.cpp`, `ONATIONA.cpp`
| Regla | Dónde | Detalle |
|---|---|---|
| Caja | `add_income` :910, `add_expense` :934 | por acá pasa casi todo; excepción de juego: el capital de un reino nuevo (OTOWNIND.cpp:242). No agregues `cash +=` directos |
| Reputación | `change_reputation` :1031 | −100..100; cuanto más alta, menos suma |
| Relaciones | `set_relation_status` :1086 | Hostil 0, Tensa 1, Neutral 2, Amistosa 3, Alianza 4; simétrica; la guerra corta el comercio |
| Tratados | :1284, :1299, `end_treaty` :1330 | la alianza obliga a tratado comercial; romper cuesta reputación |
| Agresión y civiles | `being_attacked` :1400, `civilian_killed` :1558 | atacar a un reino con buena reputación cuesta reputación |
| Entrega y derrota | `surrender` :1790, `defeated` :1818, `hand_over_to` :427 | derrota: sin rey y sin gente (`check_lose` :1978) |
| Victoria | `check_win` :1953, metas :2262-2336 | queda un solo reino (siempre activa); las demás se eligen y arrancan apagadas |
| Mensajes | OTALKRES.cpp:514, 835, 1154; OTALKRE2.cpp:40 | qué se puede proponer según la relación |

`Game::game_end` (OGAMEND.cpp:78) en demo sólo pide salir. Una demo sin ganador **no termina nunca**: usá `-testframes` y timeout.

### IA — 16 690 líneas en `OAI_*.cpp`, `OTOWNAI`, `OFIRMAI`, `OUNITAI`, `OSPY2`
- `Nation::init_personalty` OAI_MAIN.cpp:194 sortea unos 30 rasgos `pref_*`; el **orden** de los sorteos es parte del determinismo.
- `process_ai_main` :370 reparte 12 tareas por fecha (`intervalDays` 90/30/15/15 según agresividad, :378).
- Por tema: ataque ATTK · obras BUIL, SEEK · captura CAPT, CAP2 · defensa DEFE · diplomacia DIPL, TALK · gasto ECO (:84) ·
  gran estrategia GRAN · listas de objetos INFO · mar MARI, MAR2, MAR3 · tropas MILI, UNIT · Fryhtans MONS · espías SPY · comercio TRAD.
- La IA juega con las mismas reglas y funciones que el jugador: un cambio en `can_*`, `should_*` o en un costo la afecta.
- Criterios fáciles de romper: evalúa cada tratado comercial antes de aceptar (OAI_TALK.cpp:105) y no pacta con su mayor rival si ella
  pasa de 50 puntos relativos (:508); deja de contratar espías por encima del 10 a 30 % de su gente (OF_INN2.cpp:105); aun con pérdidas
  hace armas si tiene caja (OF_WAR2.cpp:170); un edificio atacado hace 8 días o menos retiene al constructor (OAI_UNIT.cpp:208).

### Opciones de `config.txt` que cambian reglas — `ConfigAdv.cpp`
Valores de fábrica en `ConfigAdv::reset` (:265). La referencia se mide con estos valores: `./sk` usa una carpeta de configuración limpia.

| Opción (fábrica) | Efecto |
|---|---|
| `firm_ai_enable_think_spy_capture` (no) | Revisión cada 60 días que entrega un edificio al reino de IA que ya domina a sus trabajadores (`Firm::think_capture` OFIRMAI.cpp:453, llamada en OFIRMA.cpp:440). **Apagada**; los espías de la IA capturan igual por su cuenta (OSPY2.cpp:120) |
| `rebel_think_town_action` (no) | Un pueblo rebelde asentado actúa cada 30 días (OREBEL.cpp:928) |
| `nation_ai_defeat_when_no_towns` (no) | Un reino de IA sin gente se rinde o cae (OAI_MAIN.cpp:260) |
| `fix_ai_consider_trade_treaty`, `nation_ai_no_treaty_with_biggest` (sí) | Los dos criterios de tratados de arriba |
| `fix_path_blocked_by_team`, `fix_recruit_dec_loyalty`, `fix_sea_travel_final_move`, `fix_town_unjob_worker` (sí) | Correcciones; en "no" vuelve la conducta anterior |
| `monster_attack_divisor` (4), `monster_alternate_attack_curve` (no) | Frecuencia de ataque de los Fryhtans (OF_MONS.cpp:251-262) |
| `nation_ai_unite_min_relation_level`, `nation_start_god_level`, `nation_start_tech_inc_all_level`, `race_random_list` | Con quién se une la IA, con qué se empieza, qué razas salen |
| `town_ai_emerge_nation_pop_limit` (420), `town_ai_emerge_town_pop_limit` (1000), `town_migration`, `town_loyalty_qol` (sí) | Reinos y pueblos nuevos, migración, efecto de la calidad de vida en la lealtad |
| `firm_*` (2), `unit_*` (6), `mine_unlimited_reserve`, `wall_building_allowed` | Movilización, combate, minas sin fin, murallas |

Los escenarios y tutoriales traen las suyas (`data/SCENARI*/config.txt`, `data/TUTORIAL/config.txt`: divisor 6 y sin efecto de la calidad de
vida). Siete viajan dentro de la partida guardada y pisan las del jugador al cargar (01, sección 8). `news_notify_complete` (no) sólo
agrega avisos de obra, barco o entrenamiento terminado.

## 4. Invariantes para una partida automática

`./sk probar invariantes` los revisa cada 5 días de juego (comprobador en `pruebas/invariantes/`) en 10 partidas de 12 años. Barrido más
largo **[M]**: 60 partidas (5 dificultades × 12 semillas, 20 años), **una sola violación**, la S3 que se explica abajo.
El código de la tabla es el comienzo del que imprime la prueba.

| Código | Condición |
|---|---|
| T1, T2 | población = suma de `race_pop_array`; desocupados = suma de `jobless_race_pop_array`; 0 ≤ desocupados ≤ población ≤ 60 |
| T3, T4 | lealtad 0..100; resistencia ≤ 100 (puede ser negativa) |
| T5 | por raza: desocupados + empleados en edificios enlazados (con encargado) = población de esa raza |
| T6 | espías contados en el pueblo = espías reales con `spy_place==SPY_TOWN` |
| T7, F3, U5 | la nación dueña de pueblo, edificio o unidad existe; las guaridas no tienen |
| T8 | la unidad que el pueblo dice estar entrenando existe, está en `UNIT_MODE_UNDER_TRAINING` y es de ese pueblo |
| L1, L2, L3 | el edificio enlazado está vivo, el enlace existe del otro lado y su estado está espejado |
| F1, F2, F4, F9 | 0 ≤ vida ≤ máxima; ≤ 8 trabajadores; productividad 0..100; habilidad, combate y vida de cada trabajador en rango |
| F5 a F8 | el encargado está vivo, es general o rey, es de la misma nación y tiene `UNIT_MODE_OVERSEE` hacia ese edificio |
| E1 a E4 | existencias de mina, fábrica y mercado entre 0 y su máximo; reserva ≥ 0; ranura de mercado con materia prima **o** producto |
| E5, E6, F10 | carga de caravana ≥ 0; ≤ 9 unidades por barco; ≤ 6 en la posada |
| G1, G2, M1, M2 | rezos 0..400; el reino conoce su sede; guarida ≤ 8 generales con ≤ 8 soldados |
| U1 a U4 | vida ≤ máxima (menos los seres superiores); combate, habilidad y lealtad 0..100 |
| U6 a U8, U10 | el líder está vivo, es general o rey y de la misma nación; un rebelde no tiene nación ni espía |
| U9, N2 | un solo rey por reino, y es `king_unit_recno` |
| S1 a S5 | el espía existe; su capa = nación de la unidad o del pueblo donde está; habilidad y lealtad 0..100; su nación verdadera existe |
| N1, N4, N5 | reputación −100..100; `total_human_count` = recuento de ONATIONA.cpp:836 (humanos sin contar reyes + soldados en fuertes y sedes); `nation_count` = reinos vivos ≤ 7 |
| N3, D1 a D6 | consigo mismo = Alianza; relación y tratado comercial simétricos; alianza ⇒ comercio; hostil ⇒ sin comercio; nivel 0..100 |
| C1, C2 | variación de caja = variación de ganancia, y de comida igual, con tolerancia 0,5 + 0,01 % del saldo |
| R1 | nivel de tecnología entre 0 y el máximo |

Cuatro trampas:
- **`unit_array.is_deleted()` da verdadero para unidades que están muriendo** (OUNITA.cpp:750). Para referencias usá
  `is_truly_deleted()` (:767); si no, U9 falla en falso mientras el rey hace su animación de muerte.
- **La resistencia negativa es del original**: apareció en 12 de 60 partidas, hasta −62 **[M]**. `mobilize_defender` resta a todos los
  reinos sin topar en cero (OTOWN.cpp:2943); los otros cinco lugares que restan sí topan.
- **La lealtad de un espía puede bajar de 0** (S3): 1 de 60 partidas **[M]**. `Spy::update_loyalty` (OSPY.cpp:717) calcula su objetivo con
  `overall_rank_rating()`, que es muy negativo si el puntaje del reino es negativo (visto: −45 sobre un máximo de 9 da objetivo −55), y
  no tiene piso. Es del original: si la prueba marca sólo S3 con −1 o parecido, no lo rompiste vos.
- **Caja y ganancia se separan de a poco**: hasta 1,3 con saldos de más de 43 000, en 5 de 60 partidas **[M]**; parece redondeo de `float` **[I]**.

Rangos normales, 60 partidas que mezclan las 5 dificultades **[M]** (mínimo / mediana / máximo; entre paréntesis, las que seguían sin
ganador). Fuera de rango no es error seguro, es motivo para mirar:

| 1 de enero | Reinos | Gente en reinos | Lealtad media | Caja media | Comida media | Unidades |
|---|---|---|---|---|---|---|
| 1005 (60) | 3 / 6 / 7 | 119 / 281 / 446 | 51 / 71 / 84 | 1827 / 8292 / 18161 | 4112 / 5290 / 6428 | 32 / 96 / 163 |
| 1010 (57) | 2 / 5 / 7 | 101 / 346 / 738 | 45 / 69 / 79 | 5335 / 13989 / 27891 | −726 / 4661 / 7385 | 40 / 150 / 374 |
| 1015 (55) | 2 / 5 / 7 | 109 / 327 / 1338 | 43 / 68 / 79 | 4184 / 13140 / 35940 | −847 / 2688 / 12197 | 74 / 174 / 340 |
| 1020 (52) | 2 / 4 / 6 | 69 / 316 / 2577 | 40 / 62 / 78 | 2092 / 9425 / 59883 | −2184 / 2269 / 48022 | 42 / 158 / 495 |

**No cubierto** por estas partidas: jugador humano, guardar y cargar, multijugador, y errores que se corrigen en menos de 5 días.
Poco cubierto: seres superiores (ninguno en 41 de 60 partidas, nunca más de 2 a la vez) y barcos (ninguno en 40 de 60).

## 5. Partes frágiles

1. **La animación decide el combate.** `Sprite::process_attack` (OSPRITE2.cpp:418) avanza `cur_frame` hasta el `frame_count` del
   sprite, y el proyectil sale cuando `cur_frame == bullet_out_frame` (OUNITAT2.cpp:747, 1312, 1782, 2171; OUNITAC.cpp:1713).
   `cur_frame`, `cur_dir` y `cur_x/cur_y` entran en el CRC (OMP_CRC.cpp:120-142). Un modelo 3D **lee** ese estado e interpola aparte;
   nunca cambia `frame_count`, velocidades ni tamaños de los recursos originales.
2. **Azar de la simulación en cosas que parecen adorno**: pájaros (OW_SOUND.cpp:37-46), nieve (OSNOWG.cpp:48, 66, 91), rayos
   (OWORLD.cpp:180-183), dirección inicial del sprite (OSPRITE.cpp:71), tornado (OTORNADO.cpp:67, 86). Al rehacer clima o efectos,
   dejá esas llamadas donde están y usá otro generador para lo visual.
3. **`Town::next_day` y parecidos borran al propio objeto.** Tras cada paso se vuelve a comprobar `town_array.is_deleted()`
   (OTOWN.cpp:424-515). Si agregás un paso, agregá la comprobación.
4. **Listas y contadores duplicados**: enlaces, `ai_*_array` (OAI_INFO.cpp), contadores por nación, `race_spy_count_array`. Cambiar de dueño
   se hace sólo con `set_nation` / `change_nation`, nunca asignando `nation_recno`.
5. **`race_pop_growth_array` es `unsigned char`**: subir el tope de 60 habitantes puede desbordarlo **[I]**.
6. **Guardado y red**: el formato de partida está en los registros `...GF` de `OGF_REC.h` y se copia campo por campo en `OGF_REC.cpp`.
   Agregar un campo a `Town`, `Unit`, `Firm` o `Nation` no rompe partidas guardadas, pero tampoco se guarda si no lo sumás ahí (01,
   sección 8). El CRC de red tiene su propia copia de campos (`OMP_CRC.cpp`): lo que no esté ahí, `./sk probar simulacion` no lo ve.
7. **Punto flotante**: `-mfpmath=387 -ffloat-store -fsigned-char` (configure.ac:27-50) no se tocan. En 14 partidas SSE2 dio lo mismo **[M]**
   (01, sección 5), pero eso no prueba que nunca difiera.
8. **`--enable-debug` no sirve para comparar hashes**: suma `restart_recno` a la semilla (OSPRITEA.cpp:358) y llama a `misc.random(100)`
   en `update_stop_list` (OU_CARA.cpp:348, OU_MARIT.cpp:334), así que es otra partida **[M]**. Sí sirve para activar los `err_when`: 6
   partidas de 35 000 a 60 000 cuadros, sin fallas **[M]**.

## 6. Rarezas del original (anotadas, no corregir sin decidirlo)

- ONATIONB.cpp:1331 compara la relación (0..4) con `TALK_END_FRIENDLY_TREATY` (5): romper una amistad cuesta siempre 20 %, nunca 10 %.
- ONATIONB.cpp:1754 devuelve +30: al asumir un rey de otra raza, la raza del rey muerto **gana** lealtad. El nombre `..._DEC` sugiere −30.
- La resistencia y la lealtad de espías sin piso (sección 4).
- Cargar una partida adelanta el recálculo de la demanda en los mercados de la IA y a veces la partida sigue distinta (01, sección 8).

Corregir cualquiera cambia reglas del juego, así que no se hace sin decidirlo antes.

## 7. Cómo medir

```
./sk probar simulacion      # hash contra la referencia: 4 semillas, 40 000 cuadros (hasta mayo de 1011)
./sk probar invariantes     # reglas de la sección 4: 10 partidas; arma .sk/7kaa-sonda
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy SKDATA=<repo>/juego/data SKCONFIG=<carpeta temporal> \
  timeout 60 juego/src/7kaa -demo -noif -rnd 7 -speed 99 -testframes 40000 -testreport salida.jsonl
SKDATA=<repo>/juego/data SKCONFIG=<carpeta temporal> DIF=4 ANIOS=20 SALIDA=<ruta absoluta> \
  timeout 60 .sk/7kaa-sonda -demo -noif -rnd 7 -speed 99
```

- `-noif` va **después** de `-demo`; antes no tiene efecto.
- La dificultad no se elige por línea de comandos: sale de `CONFIG.DAT`, y sin ese archivo es "muy fácil" (OCONFIG.cpp:112). La sonda la
  cambia con `DIF` (0 a 4).
- La sonda enlaza los `.o` del juego con `-Wl,--wrap`, sin tocarlo, y leer el estado así no altera el hash. Escribe en `SALIDA` un renglón
  por año (`MENSUAL=1`, por mes) con reinos, gente, caja, comida y unidades, los máximos, y las `FALLA` con su primer caso. Con `AZAR=n`
  gasta un número al azar el día n: sirve para comprobar que una prueba detecta el cambio.

## 8. Sin revisar

Detalle de `OTOWNAI`, `OFIRMAI` y del puerto; `NationArray::del_nation`; escenarios y tutorial; el manual completo (leí por encima pueblos,
costos, espías, diplomacia, rebeldes, Fryhtans, sedes y armas). El efecto de cada opción de `ConfigAdv.cpp` está leído, no medido.
