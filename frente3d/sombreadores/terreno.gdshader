// Terreno: 5 materiales mezclados por máscara, pendiente y altura de cada textura; giro al azar por zona para
// que no se note el mosaico; barro con charcos, orilla mojada y luz del agua en el fondo. GPL-3.0-or-later
shader_type spatial;
render_mode specular_schlick_ggx, diffuse_lambert;
#include "mundo.gdshaderinc"

uniform sampler2DArray suelo_color : source_color, filter_linear_mipmap, repeat_enable;   // color y altura
uniform sampler2DArray suelo_normal : filter_linear_mipmap, repeat_enable;                // normal xy y oclusión
uniform sampler2D agua : filter_linear_mipmap, repeat_enable;
uniform float celdas_por_textura = 4.0;
uniform float nivel_agua = -0.35;
uniform vec3 color_cielo : source_color = vec3(0.55, 0.62, 0.70);      // lo que devuelve un charco; lo pone luz3d.gd

const float SIN_ARBOLES = 1.6;      // en cuántas celdas afuera del mundo se termina el suelo de un bosque, que ahí ya no lo tapan los árboles
varying vec3 lugar;
varying vec2 masa;              // lo que cambia despacio se calcula por vértice: por píxel eran tres lecturas más
varying float giro_de_zona;
varying float deja;             // si acá se junta nieve

// Una meseta que llega a la orilla del mundo baja al llano, y un camino se termina: 0 adentro, 1 cuando ya no queda nada. En 3 celdas o en 7, según por dónde
float se_termina(vec2 p) {
	float lejos = afuera(p);
	return lejos > 0.0 ? smoothstep(0.0, 3.0 + 4.0 * textureLod(mapa_ruido, orilla_de(p) * 0.057, 0.0).w, lejos) : 0.0;
}

void vertex() {
	vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec4 a = textureLod(mapa_alturas, uv_mundo(adentro(p.xz)), 0.0);
	a.x = mix(a.x, min(a.x, 0.1), se_termina(p.xz));
	VERTEX.y += a.x;               // la malla es plana, menos las faldas de mapa3d.gd
	lugar = vec3(p.x, a.x, p.z);
	masa = masas(p.xz);
	giro_de_zona = textureLod(mapa_ruido, p.xz * 0.043 + 0.11, 0.0).w * 7.0;      // el canal parejo: en el segundo, comprimido de a cuadraditos, las zonas eran tiras derechas
	deja = nieve > 0.0 ? se_junta(uv_mundo(adentro(p.xz))) : 0.0;
	NORMAL = vec3(a.y, sqrt(max(1.0 - a.y * a.y - a.z * a.z, 0.0)), a.z);
}

const vec3 FONDO = vec3(0.05, 0.07, 0.07);         // el lecho donde ya no se lo ve

// De cada terreno: la piedra, al tono del acantilado que está al lado; la tierra; la orilla del agua quieta, y la de la playa abierta; y cuánto más clara
// es la tierra seca de una rampa. PELADA: desde cuánto y hasta cuánto del mapa queda la tierra a la vista arriba de una meseta. RELIEVE: cuánto resalta el suelo
#if defined(NEVADO)
const vec3 PIEDRA = vec3(0.80, 0.82, 0.84), BARRO = vec3(1.00, 0.98, 0.96), COSTA_QUIETA = vec3(0.90, 0.92, 0.95), COSTA_ABIERTA = vec3(1.05, 1.05, 1.05), RAMPA = vec3(1.30, 1.32, 1.36);
const vec2 PELADA = vec2(0.50, 0.95);
const float HOJARASCA = 0.62;
const float RELIEVE = 1.7;
#elif defined(ARIDO)
const vec3 PIEDRA = vec3(0.72, 0.70, 0.68), BARRO = vec3(0.56, 0.57, 0.58), COSTA_QUIETA = vec3(0.56, 0.56, 0.52), COSTA_ABIERTA = vec3(0.70, 0.70, 0.69), RAMPA = vec3(1.18, 1.18, 1.18);
const vec2 PELADA = vec2(0.50, 0.86);
const float HOJARASCA = 0.86;
const float RELIEVE = 1.2;
#else
const vec3 PIEDRA = vec3(0.60, 0.56, 0.50), BARRO = vec3(0.86, 0.90, 0.94), COSTA_QUIETA = vec3(0.46, 0.47, 0.46), COSTA_ABIERTA = vec3(1.12, 1.06, 0.98), RAMPA = vec3(1.62, 1.60, 1.58);
const vec2 PELADA = vec2(0.50, 0.86);
const float HOJARASCA = 0.86;
const float RELIEVE = 1.0;
#endif

const float PASTO = 0.0, SECO = 1.0, TIERRA = 2.0, PLAYA = 3.0, ROCA = 4.0;

void fragment() {
	vec2 p = lugar.xz;
	if (lugar.y < nivel_agua - 1.05) {      // el agua honda no deja ver el fondo: no se lo pinta. Hasta acá se fue apagando de a poco (abajo)
		ALBEDO = FONDO;
		ROUGHNESS = 1.0;
		SPECULAR = 0.0;
	} else {
	vec2 um = uv_mundo(p);
	vec4 alt = texture(mapa_alturas, um);
	vec4 mas = texture(mapa_mascaras, um);
	vec4 zon = texture(mapa_zonas, um);
	float lejos = afuera(p);
	if (lejos > 0.0) {
		um = uv_mundo(adentro(p));
		alt = textureLod(mapa_alturas, um, 0.0);
		mas = textureLod(mapa_mascaras, um, 0.0);
		zon = textureLod(mapa_zonas, um, 0.0);
		float queda = 1.0 - se_termina(p);
		mas *= vec4(queda, 1.0, queda, 1.0);
		zon.rb *= vec2(queda, 1.0 - smoothstep(0.0, SIN_ARBOLES, lejos));      // no el cuarto: en la orilla dice si es mar abierto, y sin tierra no moja nada
		alt.yz *= (1.0 - 2.0 * step(mundo_lado * 0.5, abs(p))) * max(queda, smoothstep(0.14, 0.06, alt.x));      // en el espejo, lo que subía baja; y lo alto queda llano
		alt.a = mix(1.0, alt.a, queda);
	}
	vec4 fino = texture(mapa_ruido, p * 0.43);
	float grano = fino.z - 0.5;
	vec3 nm = vec3(alt.y, sqrt(max(1.0 - alt.y * alt.y - alt.z * alt.z, 0.0)), alt.z);

	float mota = fino.y - 0.5;
	float roca = clamp(mas.b + grano * 0.35, 0.0, 1.0);
	float tierra = clamp(mas.r + (grano * 0.22 + mota * 0.34) * mas.r * (1.0 - mas.r) * 4.0, 0.0, 1.0);
	float claro = clamp((mas.g - 0.5) * 1.35 + 0.5 + grano * 0.25 + mota * 0.35, 0.0, 1.0);
	float playa = smoothstep(0.10, 0.90, mas.a + (mota * 0.30 + grano * 0.16) * (1.0 - mas.a) * mas.a * 4.0);
	float alto_pasto = crecido(zon.g);
	// pesos en cascada: lo de más arriba tapa a lo de abajo
	float w_roca = roca;
	float w_playa = playa * (1.0 - w_roca);
	float alta = es_meseta(zon.r) * (1.0 - tierra);                                          // suelo de meseta
	float pelada = smoothstep(PELADA.x, PELADA.y, zon.r + grano * 0.45);
#ifdef NEVADO
	float barrida = pelada;       // arriba, el viento deja la nieve gris y dura, como en el dibujo original (DD). Nunca tierra: el pardo es de las rampas y los caminos
	pelada = 0.0;
#endif
	float w_tierra = max(max(tierra, smoothstep(0.16, 0.62, zon.b + (mota * 0.5 + grano * 0.3) * (1.0 - zon.b)) * HOJARASCA), pelada) * (1.0 - w_roca - w_playa);      // al pie de los árboles, hojarasca
	float w_resto = 1.0 - w_roca - w_playa - w_tierra;
	// sólo se leen los dos materiales que más pesan: con cinco, la placa integrada no llega
	vec2 a1 = vec2(w_resto * (1.0 - claro), PASTO), a2 = vec2(w_resto * claro, SECO), t;
	if (a2.x > a1.x) { t = a1; a1 = a2; a2 = t; }
	t = vec2(w_tierra, TIERRA); if (t.x > a1.x) { a2 = a1; a1 = t; } else if (t.x > a2.x) { a2 = t; }
	t = vec2(w_playa, PLAYA); if (t.x > a1.x) { a2 = a1; a1 = t; } else if (t.x > a2.x) { a2 = t; }
	t = vec2(w_roca, ROCA); if (t.x > a1.x) { a2 = a1; a1 = t; } else if (t.x > a2.x) { a2 = t; }

	// giro y corrimiento al azar por zona; entre dos zonas vecinas hay una franja angosta donde se mezclan
	vec2 uv = p / celdas_por_textura;
	float hundido = clamp((nivel_agua - lugar.y) * 1.6, 0.0, 1.0);
	if (hundido > 0.0)   // el fondo se mece con las olas: refracción sin copiar la pantalla
		uv += (texture(agua, p * 0.27 + TIME * vec2(-0.017, 0.013) + 0.3).xy - 0.5) * 0.045 * sqrt(hundido);
	vec2 dx = dFdx(uv) * 1024.0, dy = dFdy(uv) * 1024.0;
	float nivel = 0.25 * log2(dot(dx, dx) * dot(dy, dy)) - 0.15;   // promedio de los dos ejes: nítido sin pagar anisotropía
	float k = giro_de_zona;
	if (nivel_grafico == 0)      // en la calidad baja no se mezclan dos zonas: el borde va y viene con el grano, y no se nota
		k += (fino.z + fino.y - 1.0) * 0.16;
	float zona = floor(k), f = nivel_grafico == 0 ? step(0.5, k - zona) : smoothstep(0.45, 0.55, k - zona);
	if (f > 0.5) { zona += 1.0; f = 1.0 - f; }     // la zona principal es la que más pesa; f, lo que pesa la otra
	float otra = k - floor(k) > 0.5 ? zona - 1.0 : zona + 1.0;
	float g1 = zona * 2.4, g2 = otra * 2.4;
	mat2 m1 = mat2(vec2(cos(g1), sin(g1)), vec2(-sin(g1), cos(g1)));
	vec2 u1 = m1 * uv + zona * vec2(0.37, 0.71);
	vec4 c1 = textureLod(suelo_color, vec3(u1, a1.y), nivel);
	vec3 n1 = textureLod(suelo_normal, vec3(u1, a1.y), nivel).xyz;
	n1.xy = (n1.xy * 2.0 - 1.0) * vec2(1.0, -1.0) * m1;
	vec4 c2 = c1;
	vec3 n2 = n1;
	bool dos = a2.x > 0.15;       // con menos, la mezcla por altura de abajo nunca la deja asomar
	if (dos)
		c2 = textureLod(suelo_color, vec3(u1, a2.y), nivel);
	if (dos && nivel_grafico > 0) {
		n2 = textureLod(suelo_normal, vec3(u1, a2.y), nivel).xyz;
		n2.xy = (n2.xy * 2.0 - 1.0) * vec2(1.0, -1.0) * m1;
	}
	if (f > 0.02) {
		mat2 m2 = mat2(vec2(cos(g2), sin(g2)), vec2(-sin(g2), cos(g2)));
		vec2 u2 = m2 * uv + otra * vec2(0.37, 0.71);
		vec3 q = textureLod(suelo_normal, vec3(u2, a1.y), nivel).xyz;
		c1 = mix(c1, textureLod(suelo_color, vec3(u2, a1.y), nivel), f);
		n1 = mix(n1, vec3((q.xy * 2.0 - 1.0) * vec2(1.0, -1.0) * m2, q.z), f);
		if (dos) c2 = mix(c2, textureLod(suelo_color, vec3(u2, a2.y), nivel), f);
	}

	// mezcla por altura: las matas se van cortando y raleando hacia la tierra, en vez de terminar en un borde de papel
	// entre los dos pastos, en cambio, el paso es largo
	float corta = float(max(a1.y, a2.y) > 1.5);
	float realce = mix(0.34, 0.62, corta);
	float h1 = a1.x + c1.a * realce, h2 = dos ? a2.x + c2.a * realce : 0.0;
	float tope = max(h1, h2) - mix(0.42, 0.17, corta);
	float b2 = max(h2 - tope, 0.0);
	b2 /= b2 + max(h1 - tope, 0.0);
	b2 = dos ? fundida(b2, a1, a2, c1.a, c2.a) : b2;
	vec4 es = vec4(float(a1.y < 1.5), float(a2.y < 1.5), float(a1.y == TIERRA), float(a2.y == TIERRA));   // ¿pasto? ¿tierra?
	vec3 monte = mix(vec3(1.0), mix(vec3(0.47, 0.53, 0.53), vec3(0.76, 0.80, 0.70), smoothstep(0.42, 0.74, fino.z * 0.6 + fino.y * 0.4)), smoothstep(0.1, 0.5, zon.b) * (1.0 - tierra)) * mix(0.90, 1.10, fino.x);      // hojas caídas, claras y oscuras
#ifdef NEVADO
	monte = mix(vec3(1.0), mix(vec3(1.30, 1.55, 1.95), vec3(2.0, 2.35, 2.85), fino.x), smoothstep(0.1, 0.5, zon.b) * (1.0 - tierra));      // nieve sucia de agujas, a la sombra
#endif
	monte *= mix(vec3(1.0), TIERRA_ALTA * mix(0.80, 1.25, fino.y), alta);
	vec3 hierba = prado(clamp(mas.g + mota * 0.16, 0.0, 1.0), masa) * mix(vec3(1.0), PASTO_ALTO, alta);
	hierba *= mix(1.0, 0.84, smoothstep(0.25, 0.9, alto_pasto)) * mix(1.0, 0.72, smoothstep(0.02, 0.55, tierra) * (1.0 - tierra));      // al pie del pasto largo, y donde ralea, sombra
	hierba = pisoteada(hierba, tierra);
#ifdef NEVADO
	hierba *= mix(vec3(1.0), vec3(0.70, 0.73, 0.77), barrida * smoothstep(0.25, 0.75, fino.x * 0.6 + fino.y * 0.4));
#endif
	float queda_dibujo = dibujo(nivel);
	vec3 costa = mix(COSTA_QUIETA, COSTA_ABIERTA, zon.a);      // a la orilla del agua quieta, barro; en la playa abierta, arena
	c1.rgb *= a1.y == ROCA ? PIEDRA : a1.y == TIERRA ? BARRO : a1.y == PLAYA ? costa : vec3(1.0);
	c2.rgb *= a2.y == ROCA ? PIEDRA : a2.y == TIERRA ? BARRO : a2.y == PLAYA ? costa : vec3(1.0);
	vec3 d1 = c1.rgb / (a1.y == SECO ? MEDIO_SECO : MEDIO_PASTO), d2 = c2.rgb / (a2.y == SECO ? MEDIO_SECO : MEDIO_PASTO);      // más por claro y oscuro que por color
	if (es.x > 0.5) c1.rgb = hierba * mix(vec3(1.0), mix(vec3(dot(d1, vec3(0.3, 0.6, 0.1))), d1, 0.5), queda_dibujo);
	if (es.y > 0.5) c2.rgb = hierba * mix(vec3(1.0), mix(vec3(dot(d2, vec3(0.3, 0.6, 0.1))), d2, 0.5), queda_dibujo);
	vec3 col = mix(c1.rgb * mix(vec3(1.0), monte, es.z), c2.rgb * mix(vec3(1.0), monte, es.w), b2);
	vec3 det = mix(n1, n2, b2);
	det.xy *= mix(1.0, queda_dibujo * RELIEVE, mix(es.x, es.y, b2));
	float llano = smoothstep(0.55, 0.82, nm.y);
	if (llano < 0.99) {   // la pared detrás de las piezas: la misma caliza, proyectada de costado y algo en sombra
		vec2 v = vec2(p.x - p.y, -lugar.y) * 0.42;
		vec4 pared = textureLod(suelo_color, vec3(v, ROCA), nivel);
		col = mix(mix(pared.rgb * PIEDRA, col, alta) * mix(0.42, 0.80, pared.a), col, llano);
		det = mix(vec3(0.0, 0.0, 0.8), det, llano);
	}

	// el barro: húmedo es más oscuro y brilla; donde el mapa dice que se junta, queda agua quieta. Primero moja el barro de alrededor y después lo tapa
	float altura_fina = mix(c1.a, c2.a, b2);
	float hay_tierra = mix(es.z, es.w, b2);
	float barro = zon.a * hay_tierra * (1.0 - smoothstep(0.0, 0.3, mas.a));
	float nivel_barro = barro + ((0.5 - altura_fina) * 0.44 + mota * 0.16) * smoothstep(0.2, 0.5, barro);
#ifdef NEVADO
	const vec3 MOJADO = vec3(0.74, 0.78, 0.84);
#else
	const vec3 MOJADO = vec3(0.66, 0.70, 0.68);
#endif
	if (lluvia > 0.0) {      // lloviendo, la tierra se empapa y en lo hondo se hacen charcos; el pasto se oscurece y devuelve algo del sol
		float bajo = fino.x * 0.62 + (1.0 - altura_fina) * 0.38;
		nivel_barro += lluvia * hay_tierra * llano * (0.20 + smoothstep(0.50, 0.95, bajo) * 0.50);
		col *= mix(vec3(1.0), MOJADO, lluvia);
#ifdef NEVADO
		// la nieve se hace aguanieve: a manchones, gris azulada. Con poca lluvia ya se nota, que lo blanco disimula las gotas
		col *= mix(vec3(1.0), vec3(0.56, 0.62, 0.69), min(lluvia * 2.4, 1.0) * mix(es.x, es.y, b2) * (0.30 + 0.70 * smoothstep(0.30, 0.86, bajo * 1.12)));
#endif
	}
	float charco = smoothstep(0.48, 0.76, nivel_barro);
	float empapado = smoothstep(0.18, 0.58, nivel_barro);
	col *= mix(1.0, 0.70, smoothstep(0.10, 0.35, barro)) * mix(1.0, 0.62, empapado);
	col *= mix(vec3(1.0), RAMPA, hay_tierra * tierra * (1.0 - smoothstep(0.0, 0.07, zon.a)) * (1.0 - smoothstep(0.0, 0.2, mas.a)));      // el paso de una rampa: tierra seca y clara
	col *= calles(tierra, zon.a, mas.a);
	// Agua barrosa, más oscura que la tierra de alrededor; en lo más hondo devuelve el cielo, azul apagado y claro sólo donde hay una nube. Va en el color
	// y no como luz propia, y con poca luz de relleno (AO): a la sombra queda barro oscuro. De lejos el cielo se va, y queda un tramo mojado del camino
	if (charco > 0.0) {
		float nube = smoothstep(0.36, 0.92, textureLod(mapa_ruido, p * vec2(0.30, 0.45) + 0.19, 0.0).x * 0.90 + mota * 0.16 + 0.05);
		vec3 cielo = color_cielo * mix(vec3(0.040, 0.062, 0.086), vec3(0.23, 0.235, 0.235), nube);
		float de_lejos = smoothstep(1.9, 2.8, nivel);
		col = mix(col, col * mix(0.60, 0.85, de_lejos) + cielo * smoothstep(0.60, 0.92, nivel_barro) * (1.0 - 0.6 * de_lejos), charco);
	}
	det.xy *= (1.0 - 0.94 * charco) * (1.0 - 0.35 * empapado);
	float tapada = 0.0;
	if (nieve > 0.0) {      // la que se juntó. En un camino, donde se pisa, más tarde y nunca toda
		float donde = donde_nieva(p, nm.z, zon.b) + 0.58 * tierra * hay_tierra;
		float capa = capa_de_nieve(deja, donde) * smoothstep(0.55, 0.85, nm.y);
		float hueco = altura_fina * 0.62 + fino.x * 0.22;
		tapada = smoothstep(hueco, hueco + 0.42, capa * 1.12);
#ifdef NEVADO
		tapada *= 1.0 - 0.72 * smoothstep(0.35, 0.75, tierra) * hay_tierra;      // una rampa o un camino se tienen que ver con toda la nieve: es por donde se pasa
		col = mix(col, mix(hierba * 1.04, NIEVE, 0.25), tapada * mix(1.0, 0.7, mix(es.x, es.y, b2)));      // sobre la del terreno, lo que cambia es que tapa el pasto
		det.xy *= 1.0 - 0.45 * tapada;
#else
		// primero se enfría todo el pasto; después, una escarcha en las puntas; y al final la capa, azul en lo hondo y en el borde, que es más fina
		float en_seco = smoothstep(0.02, 0.16, lugar.y - nivel_agua);
		col = invernar(col, min(nieve * 1.7, 1.0) * smoothstep(-0.04, 0.02, lugar.y - nivel_agua) * (1.0 - 0.6 * tierra));
		col = mix(col, NIEVE * 0.94, escarcha(deja, donde) * en_seco * smoothstep(0.30, 0.80, altura_fina * 0.55 + fino.y * 0.30 + fino.z * 0.25) * (1.0 - 0.7 * tierra * hay_tierra) * 0.46);
		tapada = smoothstep(hueco, hueco + 0.56, capa * 1.24);
		vec3 blanca = NIEVE * mix(vec3(0.74, 0.82, 0.95), vec3(1.06), smoothstep(0.1, 0.9, masa.x * 0.45 + fino.x * 0.30 + capa * 0.35));
		// el borde tiene su grueso: del lado del sol, claro, y del otro, azul. Con el relieve del suelo que ya se leyó: calcular para dónde baja la capa costaba 0,35 ms
		// en la placa integrada, también en verano
		blanca *= 1.0 + vec3(0.34, 0.26, 0.12) * clamp(dot(det.xy, AL_SOL) * 2.5, -1.0, 0.5) * (1.0 - tapada);
		col = mix(col, blanca, tapada);
		det = mix(det, vec3(det.xy * 0.45 + (fino.zw - 0.5) * 0.34, 0.96), tapada);
#endif
		charco *= 1.0 - tapada;
		empapado *= 1.0 - tapada;
	}
#ifndef ARIDO
	// lo blanco no es una sábana: lomos de viento, con el sol de un lado y azul del otro, y algún cristal que brilla. Los cristales están clavados al suelo y no
	// dependen de desde dónde se mira: así no titilan al mover la cámara
	float blanco = tapada;
#ifdef NEVADO
	blanco = max(tapada, mix(es.x, es.y, b2)) * llano;
#endif
	if (blanco > 0.05 && nivel_grafico > 0) {
		vec2 onda = ondas(p, masa);
		float cara = onda.x * 0.5 + 0.5;
		col *= mix(vec3(1.0), mix(vec3(0.745, 0.835, 0.98), vec3(1.07, 1.055, 1.03), cara) * mix(0.96, 1.03, onda.y), blanco);
		nm = normalize(nm + vec3(AL_SOL.x, 0.0, AL_SOL.y) * onda.x * 0.13 * blanco);
		float cristal = nivel_grafico > 1 ? texture(mapa_ruido, p * 0.90 + 0.23).z : fino.z;
		col += vec3(0.24, 0.25, 0.27) * smoothstep(0.68, 0.84, cristal) * smoothstep(0.35, 0.9, cara) * blanco;
	}
#endif

	// orilla: lo que moja el agua es más oscuro, y se seca de a poco para arriba
	float ola = 0.026 * sin(TIME * 0.7 + fino.x * 6.0) * zon.a;
	float sobre = lugar.y - nivel_agua;
	float mojado = smoothstep(mix(0.22, 0.13, zon.a), 0.02, sobre + ola + grano * 0.05 + mota * 0.06) * smoothstep(0.02, 0.3, mas.a);
	// en la playa, más arriba de donde llega la ola ahora, la arena que mojaron las de antes: oscura todavía, y ya sin brillo
	float humeda = smoothstep(0.28, 0.14, sobre + mota * 0.10) * min(mas.a * 4.0, 1.0) * zon.a * (1.0 - tapada);
	col *= mix(1.0, 0.58, humeda * (1.0 - mojado));
	col *= mix(1.0, mix(0.44, 0.54, zon.a), max(mojado, step(0.001, hundido)));
	if (hundido > 0.0) {
		vec4 q = texture(agua, p * 0.33 + TIME * vec2(0.017, 0.011));
		vec4 r = texture(agua, p * 0.29 - TIME * vec2(0.013, 0.019));
		col *= 1.0 + 1.6 * zon.a * pow(min(q.a, r.a), 6.0) * (1.0 - hundido);
	}
	// el lecho se apaga antes de dejar de pintarse. Empieza temprano porque se mira inclinado, y lo que está a 1,05 se ve a través de bastante menos agua
	float honda = smoothstep(0.30, 1.05, nivel_agua - lugar.y);
	col = mix(col, FONDO, honda);
	det.xy *= 1.0 - honda;

	vec3 n = normalize(nm + vec3(det.x, 0.0, det.y));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	ALBEDO = col;
	ROUGHNESS = mix(mix(0.95, 0.50, max(smoothstep(0.10, 0.35, barro) * 0.5, empapado)), mix(0.45, 0.10, charco), max(mojado * 0.8, charco));
	ROUGHNESS = min(ROUGHNESS, 1.0 - 0.32 * lluvia);      // lo que ya brillaba, igual: con más, la arena mojada era blanca
	ROUGHNESS = mix(ROUGHNESS, 1.0, honda);
	SPECULAR = mix(mix(0.22, 0.5, max(mojado, empapado * 0.8)), 0.15, charco) * (1.0 - honda);      // el charco ya trae su cielo: con más, a la sombra era humo celeste
	AO = mix(max(det.z * mix(0.5, 1.0, alt.a) * alt.a, 0.36 * mix(0.7, 1.0, det.z)) * mix(1.0, 0.8, charco), 1.0, honda);      // con piso: al pie de la roca, a la sombra, quedaba negro
	AO_LIGHT_AFFECT = 0.25;
	}
}
