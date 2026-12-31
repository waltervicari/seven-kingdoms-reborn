// Lo que comparten terreno, pasto y agua: leer el mapa del mundo y teñir por zonas grandes.
// Un solo mapa de alturas (arte/terreno/mundo.py) manda sobre todo lo que se apoya. GPL-3.0-or-later
global uniform sampler2D mapa_alturas : filter_linear, repeat_disable;   // altura, normal x, normal z, luz ambiente
global uniform sampler2D mapa_mascaras : filter_linear, repeat_disable;  // tierra, pasto claro, piedra, playa
global uniform sampler2D mapa_zonas : filter_linear, repeat_disable;     // meseta, pasto (ver abajo), hojarasca, mojado (0 seco, 0,08 común; en el agua, si es mar abierto)
global uniform sampler2D mapa_ruido : filter_linear_mipmap, repeat_enable;
global uniform float mundo_lado;
global uniform int nivel_grafico;                                        // la calidad: 0 baja, 1 media, 2 alta, 3 máxima. Lo pone guiones/nivel3d.gd
global uniform vec4 viento;                                              // dirección xz, fuerza, tiempo libre
global uniform float nieve;                                              // la que se juntó en el suelo, de 0 a 1: la sigue guiones/nieve3d.gd
global uniform sampler2D mapa_nieve : filter_linear, repeat_disable;     // la capa SUELO de la simulación, un punto por casillero: ver se_junta()
global uniform float lluvia;                                             // cuán mojado está todo, de 0 a 1: la sigue guiones/lluvia3d.gd

// Hay tres terrenos, y cada partida es de uno. NEVADO o ARIDO los define guiones/mundos3d.gd al armar el sombreador; sin ninguno de los dos, es el normal.
// Lo que es de cada uno está en estas tablas; los materiales del suelo son otras texturas, en el mismo orden

vec2 uv_mundo(vec2 p) { return p / mundo_lado + 0.5; }

// a cuántas celdas de la orilla del mundo; adentro, 0
float afuera(vec2 p) { return length(max(abs(p) - mundo_lado * 0.5, 0.0)); }
// y en qué punto de la orilla: lo que ondula con esto cambia a lo largo de ella, y no yendo derecho hacia afuera
vec2 orilla_de(vec2 p) { return clamp(p, vec2(-0.5 * mundo_lado), vec2(0.5 * mundo_lado)); }

// Afuera sigue lo que hay adentro, como en un espejo que además se tuerce, para que no se note que es lo mismo: la costa dobla y se cierra igual que en
// cualquier parte del mapa. Repitiendo la última celda, en cambio, seguía derecha hasta el fondo, y una celda suelta era una isla cuadrada. Dice de qué
// punto de adentro se copia. La usa todo lo que se ve afuera, también la niebla de guerra: así no muestra nada que no se haya explorado
vec2 adentro(vec2 p) {
	vec2 sale = max(abs(p) - mundo_lado * 0.5, 0.0);
	float cuanto = sale.x + sale.y;
	if (cuanto <= 0.0)
		return p;
	vec2 tuerce = vec2(textureLod(mapa_ruido, p * 0.021, 0.0).w, textureLod(mapa_ruido, p * 0.021 + 0.43, 0.0).w) - 0.5;
	p += tuerce * min(cuanto, 9.0) - 2.0 * sign(p) * sale;
	return p - 2.0 * sign(p) * max(abs(p) - mundo_lado * 0.5, 0.0);      // lo que al torcerse volvió a salir
}

// el suelo de arriba de una meseta es otro: tierra oscura con pasto ralo y más apagado. m = canal "meseta" del mapa
// (0 en el llano; hasta 0,3 sólo cambia de tinte; de ahí a 1, cuánta tierra queda a la vista)
#if defined(NEVADO)
const vec3 TIERRA_ALTA = vec3(0.92, 0.95, 1.00);
const vec3 PASTO_ALTO = vec3(1.05, 1.05, 1.05);          // arriba, la nieve es más blanca que en el llano
#elif defined(ARIDO)
const vec3 TIERRA_ALTA = vec3(0.66, 0.62, 0.58);
const vec3 PASTO_ALTO = vec3(1.02, 0.97, 0.90);
#else
const vec3 TIERRA_ALTA = vec3(0.70, 0.68, 0.68);
const vec3 PASTO_ALTO = vec3(0.70, 0.74, 0.74);
#endif
float es_meseta(float m) { return smoothstep(0.03, 0.30, m); }

// el canal "pasto": hasta la mitad, cuánto hay; de la mitad para arriba, además, cuánto creció
float hay_pasto(float g) { return min(g * 2.0, 1.0); }
float crecido(float g) { return max(g * 2.0 - 1.0, 0.0); }

// El color del prado, en un solo lugar: lo usan el suelo, las matas y lo que crece sobre la roca. Los dos pastos son el mismo prado, más verde o más
// maduro; de cada textura se toma sólo el dibujo, así donde se tocan no hay un borde de color. "claro" es el canal del mapa, de 0 a 1
#if defined(NEVADO)
const vec3 PRADO_HONDO = vec3(0.360, 0.430, 0.530);      // nieve: azul donde hay sombra, y blanca, nunca del todo, que si no no se ven las lomas
const vec3 PRADO_VERDE = vec3(0.465, 0.522, 0.602);
const vec3 PRADO_OLIVA = vec3(0.540, 0.583, 0.642);
const vec3 PRADO_PAJA = vec3(0.600, 0.624, 0.662);
const vec3 MEDIO_PASTO = vec3(0.7852, 0.8279, 0.8864);
const vec3 MEDIO_SECO = vec3(0.7059, 0.7468, 0.8005);
const vec2 LUZ_DE_MASA = vec2(0.80, 1.10);
const vec3 HIERBA = vec3(0.235, 0.180, 0.092);           // y el pasto que asoma, seco
#elif defined(ARIDO)
const vec3 PRADO_HONDO = vec3(0.090, 0.083, 0.031);      // junto al agua todavía verdea
const vec3 PRADO_VERDE = vec3(0.134, 0.111, 0.046);
const vec3 PRADO_OLIVA = vec3(0.188, 0.146, 0.067);
const vec3 PRADO_PAJA = vec3(0.240, 0.183, 0.090);
const vec3 MEDIO_PASTO = vec3(0.2203, 0.1724, 0.0638);
const vec3 MEDIO_SECO = vec3(0.3703, 0.2741, 0.1164);
const vec2 LUZ_DE_MASA = vec2(0.80, 1.22);
const vec3 HIERBA = vec3(0.235, 0.188, 0.078);
#else
const vec3 PRADO_HONDO = vec3(0.036, 0.062, 0.020);      // junto al agua y a los árboles
const vec3 PRADO_VERDE = vec3(0.063, 0.092, 0.027);
const vec3 PRADO_OLIVA = vec3(0.099, 0.111, 0.034);
const vec3 PRADO_PAJA = vec3(0.150, 0.137, 0.049);
const vec3 MEDIO_PASTO = vec3(0.0598, 0.0989, 0.0169);   // color medio de las dos texturas: lo dice arte/terreno/suelo.py al hornearlas
const vec3 MEDIO_SECO = vec3(0.1558, 0.1304, 0.0404);
const vec2 LUZ_DE_MASA = vec2(0.78, 1.36);
#endif

// Las masas grandes de claro y oscuro, de 8 a 15 casilleros, como las de las láminas. x: cuánta luz; y: más verde o más maduro. Se lee ya borroneada:
// da lo mismo en un vértice, en una mata o en un píxel
vec2 masas(vec2 p) {
	vec4 r = textureLod(mapa_ruido, p * vec2(0.0155, 0.0205), 3.0);       // más anchas que hondas: lomas que cruzan la vista
	float s = textureLod(mapa_ruido, p * 0.047 + 0.37, 3.0).x;
	return vec2(smoothstep(0.12, 0.88, r.w * 0.62 + r.x * 0.38) * 0.78 + s * 0.22, r.y * 0.45 + s * 0.55);
}

vec3 prado(float claro, vec2 masa) {
	float d = clamp(claro + (masa.y - 0.5) * 0.34, 0.0, 1.0);
	vec3 c = mix(PRADO_HONDO, PRADO_VERDE, smoothstep(0.0, 0.40, d));
	c = mix(c, PRADO_OLIVA, smoothstep(0.34, 0.70, d));
	c = mix(c, PRADO_PAJA, smoothstep(0.62, 1.0, d));
	return c * mix(LUZ_DE_MASA.x, LUZ_DE_MASA.y, masa.x);
}

// Lo que se ve desde lejos es la masa y no la hoja: cuánto le queda de su dibujo a una textura que se lee en el nivel "nivel". Sin esto, a la distancia
// de juego el pasto era un hormigueo donde se perdía un soldado
float dibujo(float nivel) { return mix(0.92, 0.46, smoothstep(0.2, 1.7, nivel)); }

// La nieve que se junta mientras nieva, en los tres terrenos. Aparece de a manchones que crecen: primero un polvillo en lo hondo de cada textura, después la
// capa. Y se va igual. TAPA: en el normal ni la nevada más grande tapa todo, y sigue siendo verde: el nevado es otro terreno
#ifdef NEVADO
const float TAPA = 1.22;
const vec2 ORILLA = vec2(-0.12, 0.24);
#else
const float TAPA = 0.56;
const vec2 ORILLA = vec2(-0.33, 0.42);      // ancha: una capa que se va afinando, y no un papel recortado
#endif
const vec3 NIEVE = vec3(0.56, 0.60, 0.655);
// De lo primero que se tapa, 0, a lo último, 1: a la vuelta de las lomas antes que donde da el sol. "sur": la normal del suelo hacia el sur
// "reparo": al pie de un risco o de un monte (el canal de la hojarasca), donde se amontona
float donde_nieva(vec2 p, float sur, float reparo) {
	vec2 q = vec2(p.x * 0.82 + p.y * 0.57, p.y * 0.82 - p.x * 0.57);
	return textureLod(mapa_ruido, q * 0.023, 0.5).x * 0.60 + textureLod(mapa_ruido, q.yx * 0.083 + 0.3, 0.0).y * 0.40 + sur * 0.8 - 0.30 * reparo;
}
// Si ahí se junta, de 0 a 1: es el bit 7 de la capa. Los otros no llegan a 40, así que entre dos casilleros se puede promediar y separar después: en el
// borde vale 0, y el paso queda todo del lado donde sí
float se_junta(vec2 um) { return smoothstep(0.31, 0.49, textureLod(mapa_nieve, um, 0.0).r); }
// Todo el campo se enfría cuando hay nieve, se junte ahí o no: el pasto queda pajizo y apagado, y no verde de verano hasta el filo de lo blanco. "frio", de 0 a 1
vec3 invernar(vec3 c, float frio) { return mix(c, mix(dot(c, vec3(0.3, 0.6, 0.1)) * vec3(1.15, 1.02, 0.70), NIEVE, 0.08), 0.66 * frio); }
// Y antes de la capa, una escarcha fina, que llega bastante más lejos que ella y se pierde de a poco. También donde no se junta: en la costa hay menos
float escarcha(float deja, float donde) { return smoothstep(0.62, -0.06, donde - nieve * max(deja, 0.40) * TAPA) * min(nieve * 3.0, 1.0); }
// Para dónde está el sol, en el suelo: las dos luces lo tienen del mismo lado (guiones/luz3d.gd). Con eso, lo que sube y lo que baja se sombrea de una lectura
const vec2 AL_SOL = vec2(-0.883, 0.469);
// La nieve como la dejó el viento: lomos largos, cruzados a él, y encima otros más chicos. Quietos: cambian con el lugar y con nada más. x: cuánto mira al sol,
// de -1 a 1; y: 0 en lo hondo, 1 arriba. "masa": la de masas(), que los tuerce y los borra de a ratos: parejos eran un campo arado
vec2 ondas(vec2 p, vec2 masa) {
	const mat2 GIRO = mat2(vec2(0.80, -0.60), vec2(0.60, 0.80));
	const vec2 GRANDE = vec2(0.030, 0.105), CHICA = vec2(0.095, 0.330);
	vec2 q = GIRO * p + vec2(0.0, masa.x * 5.0), e = GIRO * AL_SOL * 0.24;
	float a = textureLod(mapa_ruido, q * GRANDE, 0.0).w, b = textureLod(mapa_ruido, (q + e) * GRANDE, 0.0).w;
	float c = textureLod(mapa_ruido, q * CHICA + 0.41, 0.0).w, d = textureLod(mapa_ruido, (q + e) * CHICA + 0.41, 0.0).w;
	return vec2(clamp((a - b) * 10.0 + (c - d) * 4.3 * smoothstep(0.15, 0.65, masa.y), -1.0, 1.0), a * 0.65 + c * 0.35);
}
// Cuánta hay, 0 a 1. "deja": lo de se_junta()
float capa_de_nieve(float deja, float donde) { return smoothstep(ORILLA.x, ORILLA.y, nieve * deja * TAPA - donde) * min(nieve * 6.0, 1.0) * deja; }
#include "suelo_ciudad.gdshaderinc"      // acá y no en terreno.gdshader: mundos3d.gd define el terreno delante de cada #include de un sombreador, y dos veces no compila
