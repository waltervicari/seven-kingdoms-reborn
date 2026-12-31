# La ropa: se corta, se cose y se deja caer

Un paño se dibuja **plano y en metros**; se cose a otros; cae sobre el cuerpo con su peso; y lo que quedó se pinta **sobre ese mismo plano**, con la trama al hilo y las costuras donde están. No hay tubos ni pintura de pliegues: los pliegues son los de la tela que sobra.

```bash
arte/personas/construir.sh normanda soldado --rapido # dos minutos, para probar formas; sin nombrar aspecto ni --rapido, lo que se entrega
./sk godot revision_gente --nombre x -- --etnias=normanda --aspectos=soldado --nivel=cerca --inclina=20 --clips=quieto,caminar,guardia,atacar_1 --ancho=3
arte/personas/construir.sh normanda --ropa=muestrario --como=persa      # las piezas que los normandos no usan. No comitear lo que deja
```

| Archivo | Qué tiene |
|---|---|
| `ETNIA.py` | **lo único que toca quien viste una etnia**: `ASPECTOS` y qué lleva cada uno. `normanda.py` es el modelo a copiar; `muestrario.py`, un ejemplo de todo lo demás; `muestrario_oficios.py`, las herramientas que los normandos no usan |
| `guardarropa.py` | las prendas, con parámetros |
| `herramientas.py` | las herramientas de los oficios, comunes a todas las etnias: «Los oficios» |
| `telas.py` | con qué se pintan |
| `fundas.py` | lo que no es tela suelta: cintos, correas, cordones, cosas torneadas. Para inventar una pieza nueva |
| `molde.py`, `medidas.py` | cortar, coser y caer; las medidas del cuerpo |
| `entrega.py` | lo que se le da a `armar.py`: canto, textura, pesos, pincel |
| `tela.c`, `nativo.py` | las cuentas: la caída, la oclusión, aliviar la malla. Se compila solo con `cc` |
| `mirar.py` | un dibujo en gris para probar formas sin pintar, en medio minuto: `arte/personas/blender.sh arte/personas/ropa/mirar.py normanda soldado /ruta/x.png`. Con `--persona=zulu:0`, sobre otro cuerpo |
| `medir_reino.py` | cuánto color del reino se ve de los cuatro lados, con lo que tapa lo que lleva: `python3 arte/personas/ropa/medir_reino.py normanda soldado aldeano` |

## Vestir a alguien
```python
def aldeano(c):
    k = medidas.de(c)                                                                    # el cuerpo, en metros de una persona de 1,74
    calzas = G.calzas(k, T.lana(T.rgb(.40, .33, .25), barro=.30, dobladillo=0))          # se piden de adentro para afuera
    t = G.tunica(k, T.lana(T.rgb(.47, .37, .26), barro=.30), ruedo=.53, vuelo=2.0, pesa="falda").cortar(.0125)       # .0125: cada cuánto hay un punto
    z = 1.045                                                                            # la cintura
    t.caer(k, encima_de=[calzas], aprieta=[(np.abs(t.st[:, 1] - z - .05) < .018, z, .012, .6, 1.4, .8)])
    cinto, aro, d = F.cincha("cinto", t.capa.copia().tela(*t.cerrada()), z, .036, T.correa(T.CUERO))
    return entregar_todo([calzas, t, cinto], c)                                          # y en este orden: la de arriba borra lo que tapa

ASPECTOS = {"aldeano": dict(persona=0, maneras=("libre", "suelto", "ballesta"), prendas=aldeano)}
```
- **Todo en metros**; la persona mide 1,739, está en z = 0, mira a -Y y su derecha es -X. Rodilla .51, ingle .93, cintura 1.045, hombro 1.40, cuello 1.49, ojos 1.62.
- **`caer`**: `encima_de`, lo que ya tiene puesto y la tocaría. `peso` (kg/m²) y `dobla` dicen qué tela es: lino .18 y 6e-6; lana .35 y 1e-5; cuero 1 y 4e-4 (con `cede=.004`); malla de hierro 5 y 6e-6 (con `separa=.008`).
- **`aprieta`** es el cinto: qué puntos del molde, a qué altura van, a cuánto del cuerpo quedan, cuándo empieza y cuándo termina (segundos), y a cuánto se frunce. Los puntos se eligen un poco más arriba que la cintura (`- .05`): eso es la tela que queda abuchada sobre el cinto.
- `calzas`, `vendas`, `calzado`, `capucha`, `falda`, `colgante`, `manto`, `esclavina` y todo lo rígido **ya vienen caídas**. `tunica` no: hay que cortarla y dejarla caer, porque ahí se decide el cinto.

## Las prendas (`G.`)
| | |
|---|---|
| Tronco | `tunica`: con sus medidas salen la camisa, el sayo, la bata hasta el suelo, la cota de malla, la coraza de placas o de cuero, el chaleco acolchado. `ruedo` (altura del borde), `holgura`, `vuelo` (ancho del ruedo contra el pecho), `manga` (1, a la muñeca; .5, al codo; .22, sin manga), `puno` y `brazo` (anchos), `tajo` (abierta adelante o atrás), `infla=.02` si va sobre otra |
| | `falda` (`abre`: cruzada), `colgante` (delantal, punta de taparrabo, colas de piel), `manto` (al hombro o por la espalda), `esclavina` (cuello de plumas o de piel) |
| Cabeza | `capucha` (`puesta=False`, caída en la espalda; con `T.cota`, el almófar), `yelmo_conico`, `casco` (por su perfil), `sombrero` (de ala, o cónico de paja), `turbante`, `vincha` |
| Para algunos | `parche(t, x, y, ancho, alto, T.retazo(color), clase=1)`: un remiendo que lleva sólo una parte de la gente; `sombrero(..., clase=2)`. Pintado con `T.remiendo`, lo tienen todos en el mismo lugar |
| Piernas | `calzas` (con `hueco=.022, ancho=1.25`, pantalón), `vendas`, `calzado` (`cana=.40`, bota), `sandalias` |
| Cinto | `F.cincha`, y con el `aro` y la `d` que devuelve: `hebilla`, `punta_de_cinto`, `bolsa`, `cuchillo`. El ángulo: 0 atrás, 90 a su derecha, 180 adelante |
| Armas | `espada`, `vaina`, `puno_en_la_vaina`, `asta`, `garrote`, `ballesta`, `escudo` (con cualquier contorno; `cometa` es el normando). `brazalete`, para brazos y piernas (y mechones de piel) |

| **De los chinos y los mayas** (`china.py`, `maya.py`) | |
| Ceñido a una pierna o un brazo | `canon`, por su perfil: greba, vuelta de la bota, puño doblado, tobillera, brazal. `donde="antebrazo"`, de 0 (codo) a 1 (muñeca). `canon_de_cabeza`, una vincha; `tocado`, la ancha entre dos aros |
| Tela enrollada | `rollos` (la bufanda), `faja` (devuelve también el aro, para colgarle `punta_de_cinto`, `lazo`, `calabaza`), `banda` (una tira cosida encima: el cuello cruzado), `nudo` (el de una manta en el hombro) |
| Armadura china | `tunica` con `T.laminas`, sin manga (`manga=.15`), dura (`peso=4, dobla=9e-4, cede=.003`); `hombreras`, `cubrenuca` (cuelga del casco, de sien a sien), `casco_gajos` |
| Plumas | `esclavina` y, de su borde (`borde_de`), un `fleco`; `hojas`, el brazalete. Con `T.plumon(n=...)`: el mismo `n` en la prenda y en la tela |
| Piernas y torso descubiertos | `piel="descubierta"` en `ASPECTOS`, y **siempre `braga`** debajo del taparrabo: la piel de la cadera se borra siempre, y sin ella al andar se ve un agujero. `falda(..., corte=f)`, el paño al sesgo. `talonera`, la sandalia cerrada atrás |
| Armas | `alabarda`, `arco` y `flecha` (el que tira con arco lleva los dos, y `"arco"` en sus maneras), `garrote_puas` (devuelve dos prendas) |
| Sombreros de paja | `sombrero_conico`, echado para atrás para que se vea la cara; `a_la_espalda(k, sombrero, encima_de=[...])`, colgado, con su `cordon_del_sombrero(k, sombrero, pincel, encima_de)` |
| De los zulúes | `pechera_de_tiras` y `falda_de_tiras`: el ruedo cortado en lenguas que caen cada una por su lado, pintadas con `T.tiras`, que sabe qué lengua es cada una. `piel_colgada` (con cualquier contorno), `mantilla` (manto corto en redondo, abierto adelante), `collar` (se apoya en lo que haya), `aros` (macizos, en brazos y piernas), `hoja_larga` y `palo_de_escudo` (el escudo largo, con su penacho), `lanza`, `maza` |
| De los japoneses (en `japonesa.py`) | `kabuto` (copa de nervios con visera, láminas de la nuca y orejeras: tres prendas), `astas`, `faldar` (paneles sueltos), `katana` (mango para dos manos, filo a +X), `katana_envainada` (vaina y puño). Pinceles: `_laminillas`, `_ferulas`, `_laca`, `_mango`, `_pespunte`. Todos con el color como parámetro, para el general y el rey |
| De los que mandan y los oficios chinos (en `china.py`; los japoneses las usan con `import china as H`) | `corona_de_tablero` (con sus sartas), `borla`, `bigotes`, `capa_al_hombro` (a la espalda, deja libres los brazos), `gorro_de_letrado`, `turbante`, `en_el_pecho` y `chapa_de_cinto` (chapas), `medallones` (pincel). Los japoneses suman `mempo` (la media máscara), `eboshi`, `_vincha_atada` y `_emblemas` |
| De los egipcios (en `egipcia.py`) | `corona` (copa, aro y cobra), `khopesh`, `collar_ancho`, `corto` (lo de abajo de una falda, de su color), `recortar` (corta derecho una túnica ya caída: la camisa que no llega a la cintura). Pinceles: `_peto`, `_cuentas_en_vueltas`, `_oro_en_vueltas`, `_plisado` |
| Del rey y el general egipcios | `tocado` (el paño de cabeza, a rayas o liso, y la peluca: según el pincel; `delante`, las dos caídas al pecho), `cobra`, `cayado`. Pinceles: `_rayas`, `_trencitas`, `_leopardo` (rosetas), `_coraza_de_escamas`, `_pluma` |
| Del caballero normando | en `normanda_acero.py`: `yelmo_cenido` (copia el cráneo medido a 14,5 mm; viseras `baja`, `hocico` y `alta`, cada una con su `clase`), `gorjal` (cuello apoyado en lo que haya abajo: de chapa o de malla, según el pincel), `escarcelas` (el faldar de acero), `plegar`, `meter`, `alisar` y `despegar` para una tela ya caída. En `guardarropa.py`: `rodilleras` (una chapa por rodilla, a medio camino entre el muslo y la canilla), `tarja` (el contorno del escudo de fondo redondo) y `yelmo_visera`, el casco alto de antes, que hoy no usa nadie |
| De los griegos | `coraza_de_chapa` (copia el torso, con músculos o lisa), `casco_corintio` (ojos almendrados, nasal y carrilleras; deja `p.cima` y `p.eje`), `copa_de_casco` (la copa de cualquier casco de chapa, a 17 mm del cráneo: **un casco no lleva domo**, que parece una cabeza inflada; el casco entero no pasa de 1,31 veces el alto de la cabeza), `cimera` (la crin; `traves=True`, de oreja a oreja, para el que manda), `redondo` (contorno de escudo), `disco` (el campo del escudo, aparte: cada `clase` lleva el suyo), `corto` (lo que va debajo de toda pollera corta), y las tiras de la coraza: `falda_de_tiras(..., fina=.90, corte=.10, suelto=0)` con `T.pteruges` |
| Del rey y el general griegos | `casco_atico` (cara abierta, con `visera_atica` y los nervios de `surcos_de_casco`), `corona_en_punta` (sobre el aro de cualquier copa), `capa_de_jefe` (capa prendida en las dos clavículas, con los bordes hacia atrás: un `manto` rectangular se junta en la nuca como una capucha; `aparta` la aleja de la espalda), `broches` para prenderla |
| De los vikingos | `cuernos`, `hacha_doble`, `puas_de_escudo`, `a_la_espalda_escudo` (cuelga en la espalda un escudo hecho para la mano, con todo lo que tenga encima) |
| De los reyes y generales mayas (en `maya.py`; `zulu.py` las importa) | `abanico` (penacho en abanico, de una sola pieza) y `corona_de_plumas`, con el pincel `pluma(colores, punta, n)`: el mismo `n`; `cuentas_grandes` (collar de cuentas gordas, apoyado en lo que haya), `diadema` (banda alta que no se cierra), `manto_real` (cosido al cuello, por la espalda, con los brazos afuera) y, después de `entregar_todo`, `sin_brazos`; `jaguar` (rosetas de jaguar o leopardo), `jade`. La lámina de los ocho: `lamina_mando.py` |
| Para cualquiera | `recortar(p, f)`: corta una prenda ya armada por donde una cuenta vale 0, con el borde parejo y su canto |
| De los persas y los mogoles | `turbante_plegado`: un turbante de una sola pieza (de lejos se achica sin romperse), con los pliegues al sesgo; `arco`, que en la frente asome el gorro de abajo; `tapa=False`, un paño enrollado con la coronilla a la vista. Devuelve `.pliegue`: píntese con `T.al_sesgo(T.pano_doblado(color, p.pliegue, .0036, "s"), p)`, como `_turbante` en `mogola.py`. `aljaba` (dos prendas: el cuerpo y las flechas), `tahali` (bandolera, correa o chal cruzado), `SinMangas(t)`: la túnica sin las mangas, para apoyarle una faja cuando las mangas son anchas (si no, la faja sale con un pico hasta el brazo). `con_fondo(k, pantalon, pincel)`: lo cierra entre las piernas, que si no al caído se le ve la ropa por dentro. `sable`, `puno_de_sable`, `vaina_de_sable`; `contorno_de_rodela` (el contorno de una rodela) y `bochas`. En `tunica`: `pico` (escote en punta) y `abre` (cuánto se separan las hojas del `tajo`). Una túnica por debajo de la rodilla lleva `falda=(.585, .500, (.38, .12))`, o la pantorrilla la atraviesa |
| De los reyes, generales y oficios persas y mogoles, en `persa.py` y `mogola.py` (no en `guardarropa.py`) | `_capa`: cuelga de los hombros y sigue a la espalda y a la falda, y abajo un poco a `capa_baja`; va por `_entregar`, no por `entregar_todo`, y necesita estar 2 cm por fuera de lo que tapa. `_corona` (de almenas), `_aro_de_oro`, `_borde_de_pliegues` (el borde plisado del gorro del general), `_pano_enrollado`, `_gorito` (la funda del arco, a la cadera), `_borla`, `_bola`, `_cenir` (faja sobre una prenda suelta). Pintura: `_brocado` (rosetas; `desde`, sólo junto al borde), `_filete`, `_joyas`, `_estrellas`. Mogoles: `_turbante_de_dos` (dos colores), y sobre el turbante `_cadenas`, `_joya`, `_airon`; `_espejos` (la coraza de cuatro placas), `_rodela_de_acero`, `_bombacha`, `_churidar` |

**Telas (`T.`)**: `lana` (también lino), `cota`, `placas`, `escamas`, `acolchado`, `cuero`, `correa`, `pelaje` (con manchas), `plumas`, `paja`, `madera`, `acero`, `venda`, `escudo_pintado`. `retazo`, para un remiendo aparte. **Encima de una tela** (`capas=[...]`): `galon`, `guarda`, `franja`, `cordon`, `solapa` (cuello cruzado), `remiendo`, `remaches`, `fleje`. De los zulúes: `tiras` (cada lengua, piel, pluma o cuero de su color), `cuero_de_vaca` (con `tajos`, las lonjas del escudo), `soga`, `cuentas`, `hierro_pardo`, y encima de otra, `orla_de_piel`, `fruncido` y `debajo_de` (pinta un collar sobre lo que tiene abajo). De los chinos y los mayas: `laminas` (la coraza en cuadros), `pano_doblado` (lienzo con pliegues: `"t"` en un rollo, `"s"` en una faja, `"borde"` en un cuello), `bota_de_lienzo`, `zapato_de_pano`, `bordado` (cartuchos con glifos), `guarda_maya`, `plumon`, `oro` y `greba`, `hierro_gris`, `corteza` (madera sin tablas), `pedernal`. De los griegos y los vikingos: `bronce_musculoso`, `bronce` (con `nervio`, una greba), `ceja_de_casco`, `crin` (de uno o varios colores), `pteruges`, `campo_de_escudo` (`"serpiente"`, `"estrella"`, `"lambda"` o una función), `escudo_de_bronce`, `cuerno`, `tablas_pintadas`, `filo_de_hacha`, y encima de otra, `meandro` (la greca) y `tachones` (en un cinto o una vincha, que no tienen borde: ahí `remaches` no se ve). Del caballero normando: `armadura` (acero pulido; `laminas`, para un escarpe; `costado`, la juntura de una greba), `visera`, y encima de una tela `figura_bordada` (el león) y `solo_abajo` (una franja en el ruedo y no en la sisa). Un color es `T.rgb(...)` en sRGB o `"reino"`. `barro=.30`: hasta qué altura sube. `tinte=.9`: la tela cambia de tono de un individuo a otro (cuatro tonos). `arruga=1.5`: los pliegues chicos del cinto, la axila y el codo, para una túnica con mangas (sólo `lana`).

## Los oficios
Constructor, minero, obrero y científico, en `normanda.py`: **el ejemplo a copiar**. Cada uno parte del aldeano de su etnia con otra ropa, y se lo reconoce por la silueta. Las herramientas son las mismas para las diez y están en `herramientas.py` (`import herramientas as Q`), con el color, el tamaño y el pincel como parámetros. Casi todas devuelven una lista: van con `*`.

| Oficio | `maneras` | En las manos | Encima |
|---|---|---|---|
| Constructor | `("tablon", "martillo", "suelto", ...)` | `Q.maza_de_madera()` o `Q.martillo()`, y `Q.tablones()` (o `Q.canas()`, bambúes) | `*Q.cinto_de_herramientas(aro, d, campo=campo)` |
| Minero | `("hombro", "pico", "suelto", ...)` | `Q.pico()` o `Q.pala()` | `*Q.canasto(k, pincel_carga=Q.mineral(), encima_de=[...])`, `Q.mandil(..., grados=0)` (el cuero de sentarse) |
| Obrero | `("tenazas", "martillo", "suelto", ...)` | `Q.mazo()` y `Q.tenazas(pieza=Q.al_rojo())` | `Q.delantal(k, sobre=[t])` |
| Científico | `("rollo", "suelto", ...)` | `Q.rollo()`, `Q.tablilla()` o `Q.libro()`; `Q.baston()`, que sólo se ve al pelear | `*Q.rollos_a_la_espalda(k, ...)`, `*Q.libro_al_cinto(aro, d)`, `Q.astrolabio`, `Q.compas`, `Q.estuche` |

**Dónde dice `...`, el tiro:** `"ballesta_oficio"` los normandos, `"arco_oficio"` los que tiran con arco, `"jabalina_oficio"` los zulúes (y su `_azagaya()` entre las prendas), y nada los demás. No `"ballesta"` ni `"arco"`: ésos ponen en el hueso del escudo un escudo o la flecha, y ahí el oficio lleva los tablones, las tenazas o el rollo. Con `"arco_oficio"`, el arco es `G.arco` y la flecha `Q.flecha(...)`.

- **Qué hace cada manera.** `tablon`: las tablas de plano al hombro izquierdo; en `quieto_2` las para en el suelo. `tenazas`: en la izquierda; en `quieto_2` mira la pieza. `pico`: pelea a dos manos con cabo largo (necesita 20 cm de palo debajo del puño: `abajo=.30`); sirve para la almádena, `Q.mazo(largo_=.86, abajo=.30)`, y la pala. `martillo`: los dos golpes de una mano. Todo lo que no está ahí sale de `suelto`, que va siempre.
- **Lo que va en el hueso del escudo desaparece al pelear, al tirar y al caer:** lo soltó. Por eso la mano derecha tiene que alcanzar para defenderse.
- **Cualquier herramienta de mano se cuelga del cinto** con `Q.colgada(Q.martillo(...), aro, d, 268)`.
- **Otras telas y pinceles:** `Q.polvo(color, cuánto)`, en `capas=[...]`, para el minero; `Q.cuero_de_fragua`, `Q.tabla`, `Q.mimbre`, `Q.mineral`, `Q.hierro_usado` (negro, pulido donde trabaja; para bronce, `tono=` y `filo=`), `Q.cabo_usado`, `Q.escrito` (`sentido="columnas"` para chinos y japoneses; `dibujo="plano"`), `Q.tapa_labrada`.
- **Los colores, dos oficios de azul entero no se distinguen:** el reino va en la caperuza del minero, en la camisa arremangada del obrero (de frente la tapa el delantal; se ve en los hombros y de atrás), en el sayo corto del constructor y en la toga del científico.
- **La túnica debajo del delantal lleva `cruza=.12`,** como el delantal: si se abren distinto al andar, asoma por el medio.
- **Una cofia o una caperuza se corta sobre la cabeza sin pelo:** después de caer se la despega 6 a 8 mm (`normanda._sobre_el_pelo`) y `pelo_hasta=(1.60, -.75)` saca el pelo de adentro y deja el flequillo y la barba. Sin flequillo, el joven parece calvo.
- **Mangas cortas y brazos que se levantan:** la piel del hombro asoma por la tela en los golpes. Se la borra (`borra=("torso", "brazo")`), un cuello de lino tapa el escote y la manga arrollada en el codo (`G.canon` sobre la túnica) tapa donde empieza la piel: el obrero.
- **Mangas cortas anchas, como un quitón:** no hace falta borrar el brazo; alcanza con apartar 9 mm la tela de los hombros ya caída (`griega._hombros`).
- **Los sayos de trabajo son cortos:** las calzas van con `G.con_fondo`, o al caído se le ve la ropa por dentro (`normanda._abajo`). Mirarlo: `--clip=morir --t=1 --inclina=22 --giro=0`, en `--nivel=juego` y `lejos`.
- **`borra=("torso",)`** deja un agujero en el escote si nada tapa el cuello: sólo con caperuza.
- **Para mirar:** `--clips=quieto,quieto_2,quieto_3,caminar,guardia,avanzar`, y los golpes con `--clip=atacar_1 --tiempos=0.03,0.1,0.2,0.28,0.355,0.43`. La lámina: `arte/personas/lamina_oficios.py ETNIA "entre los persas" salida.jpg`.

## Los que mandan
El rey y el general, en `normanda.py` (a la europea) y en `vikinga.py`. **Manda el ícono** (`I_UNITK`, `I_UNITG`), y a 24 casilleros se los reconoce por la silueta y por un color claro en los hombros: corona o cuernos dorados, piel y manto largo el rey; penacho o casco dorado y capa el general.
- **`normanda.corona(k, metal, piedras, ...)`**: aro con florones; sola sobre el pelo (`hueco=.028`) o alrededor de un casco (`.025`, el rey vikingo). `normanda.piedra(color)`, las gemas. `normanda.manto_real(k, pincel, ...)`: capa larga prendida adelante, cortada en trapecio; la de `G.manto`, si es ancha, se cae en la espalda. **No pasar de `ancho=1.14`:** con 1,42 envolvía los costados y el brazo que cuelga se metía adentro (de 5.700 a 535 cm²).
- **`pesa="espalda"`**: la capa suelta de atrás que no se deja atravesar. Va con la espalda y con la falda, y abajo un 30 % con sus huesos. Si tapa los brazos, `con_brazos=True` (el manto del aldeano vikingo). Con `"capa"` cuelga sólo de ellos: al echarse adelante en un golpe la atravesaban la coraza y el cinto (el rey griego, el maya, el general chino). Mirarla siempre de atrás: `--clip=atacar_1 --t=0.53 --giro=165`.
- **`pesa="manto"`**: las hojas de adelante siguen a la falda y la espalda a la capa. Es la de `manto_real`.
- **`_armino`, `_rombos`, `_nudos`**: pinceles de armiño y bordados sembrados. `vikinga._broches`, `vikinga._hacha(..., incrustado=ORO)`.
- **De frente, el manto casi no muestra el color del reino** (5 % y 4 % en los dos reyes): `normanda.banda(z0, z1)` pinta una banda ancha en el bajo de la túnica, entre los galones. `T.franja` no sirve para eso: la distancia al borde llega a 20 cm y más allá pinta todo.
- **Una túnica con mucho vuelo (1,75) bajo el manto lo atraviesa** en un pliegue, y `revisar.py` no lo marca, porque ya nace cruzada: mirarlo de costado (`--giro=95` y `-95`). Con 1,48 no pasa.
- **El orden:** cinto, capa, y encima el cuello de piel o la gola, que tapa dónde nace la capa.
- **Con manto largo, sin vaina:** lo atravesaba en todos los movimientos. El rey lleva la espada en la mano (`"arma"`).
- **Pelo y barba propios: `cabellera={0: dict(peinado=..., barba_forma=..., bigote=...), 1: ..., 2: ...}` en `ASPECTOS`.** Cambia eso de la ficha de cada cara sólo en ese aspecto (la barba larga del rey, la del sabio, el bigote del general bajo el yelmo; `peinado=[]`, sin pelo). Usar el `tipo` de hebra que esa cara ya tiene (`liso`, `ondas`): uno nuevo le achica la textura a todos los demás. No trae adornos: con cabellera, `adornos=False` si la ficha tiene cintas.
- **La lámina de los ocho:** `arte/personas/lamina_todos.py ETNIA "vikingos" salida.jpg`; con `diez salida.jpg`, las diez etnias juntas.

## Reglas
- **De cerca un píxel son 9 milímetros; a la cámara de juego, 29.** Por eso el anillo de la cota mide 17, la hebra 5 y la puntada 11: más chico no se ve. Lo que hace silueta (cinto, vendas, ruedo, hebilla) es malla; lo demás, relieve.
- **El color del reino**, 10 % por lo menos de lo que se ve desde arriba, en tela: hombros, mangas, ruedo. `./sk probar gente` lo controla sin contar lo que lleva en las manos ni qué tapa a qué; `medir_reino.py`, como se ve (el soldado normando, de atrás, 12 %).
- **Hasta qué distancia va** (`niveles=1` sólo de cerca, `2` también a la cámara de juego, `4` siempre, por chica que sea: la banda del gorro): un aro o un cordón no se achica, se rompe en un triángulo dorado. De lejos lo reemplaza `T.debajo_de`, pintado.
- **Texturas:** 1.024 por aspecto, entre 500 y 900 puntos por persona de alto. Un escudo o un manto se llevan mucho lugar: `dens=.7` en lo que casi no se ve (el dorso, las calzas).
- **Triángulos:** `entregar_todo` reparte 6.000 de cerca, 1.700 a la cámara de juego y 460 de lejos según lo que se ve de cada prenda; `importa=2` en una prenda le da más. Con la piel y el pelo de hoy, el total queda justo en el límite de `probar gente` (12.000, 3.200 y 900).
- **`borra=("torso", "brazo")`**: la piel que esa prenda no deja nunca, para que no asome al moverse. `calzas`, `calzado` y las mangas largas de `tunica` ya lo traen. `"torso"` se pide sólo si algo tapa el cuello (capucha, esclavina): si no, por el escote se ve un agujero.
- **Con qué se mueve** (`pesa=`): `"ropa"` copia al cuerpo; `"falda"`, todo lo que cuelga de la cintura; `"faldellin"`, lo mismo si es corto y deja ver el muslo (lo lleva más la pierna, y no lo atraviesa); con `cruza=.17`, un paño angosto que cuelga adelante no se abre como un abanico al dar un paso; `"capa"`; `"capucha"`, lo de los hombros; o un hueso (`"cabeza"`, `"escudo"`).
- **El que tira necesita con qué** (`Gente.TIRAN`; los normandos, la ballesta), y el que pelea, algo en la mano. **Con la cabeza tapada**, `pelo=False` en `ASPECTOS`, y a la ropa le toca más: `entregar_todo(..., c, (7400, 2050, 550))`.
- **Un pincel no mide con `L.t.min()`**: en el margen de la textura hay valores de los paños vecinos, y el dibujo sale estirado. `T._alto(L)` va de 0 a 1 en cada paño.
- **Lo claro se quema al sol**: un lienzo blanco es `rgb(.66, .64, .58)`, no más. Y un gris neutro, a la sombra, se ve celeste: hacerlo apenas cálido.
- Lo que lleva el pelo largo o una vincha: el pelo levanta unos 14 mm del cráneo, y 5 donde la vincha lo aplasta (`cenida`, en `peinados.melena`). `mirar.py` no lo dibuja: se juzga en el juego.
- **Si la piel asoma por una manta o un collar al mover el brazo**, apoyarlos más afuera ya caídos: `p.P += normales(...) * .008` (el collar y el paño de los mayas, la capita zulú). Y lo que queda siempre debajo de otra tela, del color de esa tela: si se cruzan, no se ve (`_debajo_del_gris`).
- **Una faja sobre mangas anchas** las rodea también: se le da la prenda sin lo que cuelga del brazo (`_sin_mangas`, en `japonesa.py`).
- **Lo que va en la cabeza lo llevan las tres caras**: una vincha a la distancia de una peluca flota en un rapado. Un gorro que tape la coronilla sirve para las dos.
- **Un sombrero de ala con pocos triángulos** angosta la copa y de lejos asoma la cabeza: `importa` de 1 para arriba, y mirarlo con `--nivel=lejos --inclina=50`.
- **Un paño partido en tiras no va de lejos** (`niveles=2`): con pocos triángulos se rompe, y como de cerca tapaba lo de abajo, queda un agujero por el que se ve el pasto. Va con `tapa=False` (`entregar_todo(..., tiras=dict(tapa=False))`) y pintado en lo que tiene abajo (`griega._debajo_de_las_tiras`).
- **Con un casco cerrado que deja ver la cara**, `piel_hasta=(z, pendiente)` en `ASPECTOS` saca la nuca y el cráneo, y `pelo_hasta` deja sólo la barba.
- **Con `piel="descubierta"` el muslo se guarda siempre** y puede asomar por una falda larga a la cámara de juego: `muestra=("torso",)` en su lugar, y la braga casi hasta el ruedo (el rey maya).
- Dos prendas no pueden llamarse igual. Lo que se cruza **quieto** se arregla con `encima_de`, no agrandando; **al moverse**, lo arregla `armar.py`: medirlo con `construir.sh ETNIA --revisar`.
- **Nunca una imagen de un cuerpo sin ropa.**

## Agregar una prenda
- **De tela:** `Prenda(nombre, [Pano, ...], costuras)`. Cada `Pano` tiene sus lados (líneas en metros), el orden en que se recorren y una función que lleva el plano a donde arranca, alrededor del cuerpo; no hace falta que sea exacto, la tela se acomoda sola. `falda` es el ejemplo más corto.
- **Dura o ajustada:** una grilla de puntos y `fundas.grilla`; o `cinta`, `tubo`, `secciones`. `unir` hace una sola de varias.
- **Una pintura:** una función que recibe el paño con `s, t` (metros a lo largo de los hilos), `p` (lugar en el cuerpo), `borde`, `costura` (distancias), `hueco` y `ao`, y llena `h` (relieve, en metros), `color`, `rug`, `metal` y `reino`.

## Por qué no el simulador de telas de Blender
Era lo pedido y se probó primero, una sola vez: la túnica del aldeano, cortada cada 1,6 cm, con los paños unidos por resortes de costura. A los 8 minutos no había terminado (con la PC ocupada en otras cosas) y se la cortó; no se probaron otros ajustes. `prendas.tunica` lo usa con otra túnica, sin costuras, y tarda un minuto. La de `tela.c` tarda 6 a 12 segundos por prenda, cierra las costuras en una sola malla, ciñe un cinto a la altura que se le diga y da siempre lo mismo, byte por byte. Es la cuenta que se usa en los juegos («XPBD» en pasos chicos).

## Lo que cambia afuera de esta carpeta
Al cargarla, `entrega.py` reemplaza en memoria `malla.reducir`, `malla.raster` y la oclusión de `piel.py` por las de `tela.c`, también para la piel y el pelo: con las de Python, un aspecto tardaba más del doble. Las mallas que salen no son las mismas triángulo por triángulo, pero llegan a la misma cantidad.
