// El minimapa, dibujado a la resolución de la pantalla: corre una vez por foto y de a tiras (guiones/minimapa3d.gd), y en cada cuadro sólo se muestra lo que
// salió. Los tres modos del 2D (MapMatrix::draw_map): el terreno, con sus fuegos; de quién es cada lugar; y liso.
// Qué hay en cada casillero es lo de la simulación, y lo comprueba ./sk probar partida3d: el medio de un casillero es siempre lo que el 2D pinta ahí. Entre
// uno y otro, los bordes son curvas: cada cosa se pesa con los nueve casilleros de alrededor (una B de segundo grado, que en el medio de un casillero suelto
// pesa 0,56) y se corta en la mitad. La altura, la luz y la orilla son las del mundo 3D. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type canvas_item;
render_mode blend_disabled;

global uniform sampler2D mapa_alturas : filter_linear, repeat_disable;       // altura, normal x, normal z, luz ambiente: ocho por casillero
global uniform sampler2D mapa_mascaras : filter_linear, repeat_disable;     // el rojo, la tierra a la vista: los senderos y los campos arados
global uniform sampler2D mapa_ruido : filter_linear_mipmap, repeat_enable;

uniform sampler2D suelo : filter_nearest;
uniform sampler2D cosas : filter_nearest;
uniform sampler2D vista : filter_nearest;
uniform sampler2D territorio : filter_nearest;
uniform sampler2D fuego : filter_nearest;
uniform sampler2DArray suelo_color : filter_linear_mipmap, repeat_enable;    // el mismo suelo del mundo: pasto, pasto seco, tierra, playa y roca
uniform int modo = 0;
uniform vec3 colores[9] : source_color;      // por reino; 0 de nadie, 8 en disputa
// sin explorar, agua, los dos llanos, la meseta, la colina y los árboles; y los lisos: suelo, agua, colina y árboles. Los pone el guion
uniform vec3 suelos[7];
uniform vec3 lisos[4];
uniform vec2 tamano = vec2(636.0);           // de la imagen entera, en píxeles
uniform float copas = 1.35;                  // cada cuántos casilleros va una copa: las pone el guion, para que midan lo mismo en toda pantalla
uniform float grano = 1.0;                   // cuánto se nota la textura

const int LADO = 200;
const float EN_EL_MEDIO[3] = {0.4457, 0.2468, 0.0303};      // cuánto pesa cada fila de casilleros vista desde el medio de uno: las cuentas de abajo, con f = 0,5. Suman 1 con los dos lados
const float AGUA = -0.35;
const vec3 LUZ = vec3(-0.50, -0.56, 0.66);   // de arriba a la izquierda, como en todo lo demás

vec3 azar(vec2 p) {
	vec3 h = fract(p.xyx * vec3(0.1031, 0.1030, 0.0973));
	h += dot(h, h.yxz + 33.33);
	return fract((h.xxy + h.yzz) * h.zyx);
}

vec4 alto(vec2 p) {
	return textureLod(mapa_alturas, p / float(LADO), 0.0);
}

// Un corte limpio en la mitad, de un píxel de ancho
float corte(float v) {
	return clamp((v - 0.5) / max(fwidth(v), 1e-4) + 0.5, 0.0, 1.0);
}

// La textura del suelo sin su color: sólo el dibujo
vec3 dibujo(vec2 uv, float cual) {
	vec3 t = texture(suelo_color, vec3(uv, cual)).rgb / max(textureLod(suelo_color, vec3(uv, cual), 9.0).rgb, 0.02);
	return mix(vec3(1.0), clamp(t, 0.3, 1.9), grano);
}

void fragment() {
	vec2 p = FRAGCOORD.xy / tamano * float(LADO);
	float px = float(LADO) / tamano.x;
	ivec2 c = ivec2(floor(p));
	vec2 f = p - vec2(c);
	vec3 wx = vec3(0.5 * (1.0 - f.x) * (1.0 - f.x), 0.0, 0.5 * f.x * f.x);
	wx.y = 1.0 - wx.x - wx.z;
	vec3 wy = vec3(0.5 * (1.0 - f.y) * (1.0 - f.y), 0.0, 0.5 * f.y * f.y);
	wy.y = 1.0 - wy.x - wy.z;

	float visto = 0.0, claridad = 0.0, w_agua = 0.0, w_claro = 0.0, w_meseta = 0.0, w_colina = 0.0, w_fuego = 0.0, w_arbol = 0.0, nivel = 0.0;
	float de[9] = {0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0};
	// y lo mismo, mirando dos casilleros a la redonda: qué tan metido en el bosque está, para dónde queda el borde, la sombra que echa, y el pasto, que pasa de
	// uno a otro de a poco. El peso llega a cero justo donde deja de mirar: si no, se nota el salto de un casillero a otro
	float tupido = 0.0, echa = 0.0, llano = 1e-4, pasto_claro = 0.0;
	float es_agua = 0.0, charco = 0.0, centro = 0.0, seco = 0.0, centro_seco = 0.0, bola = 0.0;
	vec2 monte = vec2(0.0), bola_mira = vec2(0.0), suma = vec2(0.0), suma_echa = vec2(0.0);
	vec2 lejos[5], corrido[5];
	for (int i = 0; i < 5; i++) {
		vec2 d = float(i) - 1.5 - f;
		vec2 v = max(1.0 - d * d / 6.25, 0.0);
		vec2 d2 = d + vec2(0.85, 1.0);
		lejos[i] = exp(-d * d / 2.4) * v;
		corrido[i] = exp(-d2 * d2 / 1.1) * v;
		suma += lejos[i];
		suma_echa += corrido[i];
	}
	for (int j = -2; j <= 2; j++) {
		for (int i = -2; i <= 2; i++) {
			ivec2 q = clamp(c + ivec2(i, j), ivec2(0), ivec2(LADO - 1));
			int ve = int(texelFetch(vista, q, 0).r * 255.0 + 0.5);
			if (ve == 0) continue;
			int tipo = int(texelFetch(suelo, q, 0).r * 255.0 + 0.5) & 7;
			int bloque = int(texelFetch(cosas, q, 0).r * 255.0 + 0.5) & 15;
			float w2 = lejos[i + 2].x * lejos[j + 2].y;
			float medio = EN_EL_MEDIO[abs(i)] * EN_EL_MEDIO[abs(j)];
			charco += tipo == 1 ? w2 : 0.0;
			centro += tipo == 1 ? medio : 0.0;
			seco += tipo == 1 ? 0.0 : w2;
			centro_seco += tipo == 1 ? 0.0 : medio;
			if (i == 0 && j == 0) es_agua = tipo == 1 ? 1.0 : 0.0;
			llano += tipo == 2 || tipo == 3 ? w2 : 0.0;
			pasto_claro += tipo == 3 ? w2 : 0.0;
			if (bloque == 2 && modo != 2) {
				tupido += w2;
				echa += corrido[i + 2].x * corrido[j + 2].y;
				monte += w2 * (vec2(ivec2(i, j)) + 0.5 - f);
			}
			if (abs(i) > 1 || abs(j) > 1) continue;
			if (bloque == 2 && modo != 2) {          // cada árbol, corrido un poco y de otro tamaño: una fila de casilleros no queda en fila. Tapa su medio y no llega al de al lado
				vec3 h = azar(vec2(q) + 7.0);
				vec2 d = vec2(ivec2(i, j)) + 0.5 - f + (h.xy - 0.5) * 0.52 * grano;
				float r = 0.46 + 0.17 * h.z - length(d);
				if (r > bola) {
					bola = r;
					bola_mira = -d / 0.6;
				}
			}
			float w = wx[i + 1] * wy[j + 1];
			visto += w;
			claridad += w * clamp((float(ve) - 30.0) / 57.0, 0.0, 1.0);
			nivel += w * float(tipo);
			w_agua += tipo == 1 ? w : 0.0;
			w_claro += tipo == 3 ? w : 0.0;
			w_meseta += tipo == 4 ? w : 0.0;
			w_colina += bloque == 1 ? w : 0.0;
			w_arbol += bloque == 2 && modo != 2 ? w : 0.0;
			if (modo == 0) w_fuego += texelFetch(fuego, q, 0).r > 0.0 ? w : 0.0;
			if (modo == 1) de[clamp(int(texelFetch(territorio, q, 0).r * 255.0 + 0.5), 0, 8)] += w;
		}
	}
	tupido /= suma.x * suma.y;
	echa /= suma_echa.x * suma_echa.y;
	monte /= suma.x * suma.y;
	float bosque = smoothstep(0.29, 0.48, tupido);
	// las copas, en una trama girada y sin orden: la más alta de las que tapan este punto. Miden más que un casillero, así que no dicen dónde hay árboles, sino
	// cómo se ve por arriba la masa que forman
	float copa_brilla = 0.0, copa_tinte = 0.5;
	if (tupido > 0.02) {
		vec2 g = mat2(vec2(0.82, 0.57), vec2(-0.57, 0.82)) * p / copas;
		vec2 gc = floor(g);
		float copa = -1.0, otra = -1.0;
		vec2 mira_copa = vec2(0.0);
		for (int j = -1; j <= 1; j++) {
			for (int i = -1; i <= 1; i++) {
				vec2 id = gc + vec2(ivec2(i, j));
				vec3 h = azar(id);
				float r1 = h.x, r2 = h.y, r3 = h.z;
				vec2 d = g - id - 0.5 - (vec2(r1, r2) - 0.5);
				float radio = 0.52 + 0.46 * r3;
				float z = sqrt(max(radio * radio - dot(d, d), 0.0)) + 0.45 * r3 * r2 - (dot(d, d) > radio * radio ? 1.0 : 0.0);
				if (z <= copa) otra = max(otra, z);
				if (z > copa) {
					otra = copa;
					copa = z;
					mira_copa = d / radio;
					copa_tinte = r2;
				}
			}
		}
		mira_copa = mat2(vec2(0.82, -0.57), vec2(0.57, 0.82)) * mira_copa;
		// un árbol suelto es una bola entera, alrededor de su casillero
		mira_copa = mix(clamp(bola_mira, vec2(-0.7), vec2(0.7)), mira_copa, smoothstep(0.16, 0.32, tupido));
		// el borde de la masa también cae: del lado de la luz brilla, y del otro queda en sombra
		vec2 cae = mira_copa * 0.85 - monte * 1.5;
		vec3 hacia = normalize(vec3(cae, 1.9 * sqrt(max(1.0 - dot(mira_copa, mira_copa), 0.06))));
		// entre copa y copa, la hendidura es oscura de los dos lados: sólo con la luz de costado parecían hileras de escamas
		copa_brilla = clamp(dot(hacia, LUZ) / LUZ.z, 0.0, 1.6) * mix(0.62, 1.08, smoothstep(0.0, 0.30, copa - otra));
	}
	float n = max(visto, 1e-4);
	w_agua /= n; w_claro /= n; w_meseta /= n; w_colina /= n; w_fuego /= n; w_arbol /= n; nivel /= n;

	// el relieve del mundo, exagerado: desde tan lejos no se notaría
	vec4 a = alto(p);
	float orilla = clamp(0.5 + (AGUA - a.x) * 1.1, 0.0, 1.0);
	// la costa: el promedio de dos casilleros a la redonda, que no tiene escalones, con algo de las vueltas que da en el mundo. Donde así un casillero quedaría
	// del otro lado, se lo empuja lo justo para que su medio sea lo que es
	float mar = mix(charco / max(charco + seco, 1e-4), orilla, 0.40);
	float en_medio = mix(centro / max(centro + centro_seco, 1e-4), clamp(0.5 + (AGUA - alto(vec2(c) + 0.5).x) * 1.1, 0.0, 1.0), 0.40);
	mar += (es_agua > 0.5 ? max(0.57 - en_medio, 0.0) : min(0.43 - en_medio, 0.0)) * smoothstep(0.62, 0.12, length(f - 0.5));
	float agua = corte(mar);
	// los surcos de un campo arado, desde tan lejos, son rayitas: donde la tierra está a la vista cuenta la cuesta del lugar y no la de cada surco
	float arado = smoothstep(0.03, 0.20, textureLod(mapa_mascaras, p / float(LADO), 0.0).r);
	if (arado > 0.0) {
		vec3 media = vec3(0.0);
		for (int t = 0; t < 8; t++) {
			float giro = float(t) * 2.4;
			media += alto(p + vec2(cos(giro), sin(giro)) * sqrt((float(t) + 0.5) / 8.0) * 0.95).yzw;
		}
		a.yzw = mix(a.yzw, media / 8.0, arado);
	}
	vec2 cuesta = -a.yz / max(sqrt(max(1.0 - dot(a.yz, a.yz), 0.0)), 0.15);
	float roca = corte(w_colina);
	vec2 uv = p / 30.0;
	float peso = modo == 0 ? 1.0 : 0.50;
	float sombra = 0.0;
	for (int t = 1; t <= 7; t++) {
		float va = float(t) * 0.42;
		sombra = max(sombra, alto(p + normalize(LUZ.xy) * va).x - a.x - va * 0.42);
	}
	sombra = smoothstep(0.02, 0.45, sombra) * (1.0 - agua * 0.6);
	// la piedra de las colinas, con su propio bulto
	vec2 e = vec2(0.55, 0.0);
	vec2 uvr = p / 11.0;
	vec2 bulto = vec2(textureLod(mapa_ruido, uvr + e.xy / 11.0, 0.0).w - textureLod(mapa_ruido, uvr - e.xy / 11.0, 0.0).w, textureLod(mapa_ruido, uvr + e.yx / 11.0, 0.0).w - textureLod(mapa_ruido, uvr - e.yx / 11.0, 0.0).w);
	vec3 mira = normalize(vec3(-(cuesta * -2.0 + bulto * (roca * 3.2 + (modo == 0 ? 0.35 : 0.06)) * grano), 1.0));
	float luz = dot(mira, LUZ) / LUZ.z;
	float relieve = mix(1.0, clamp(luz, 0.52, 1.60), peso) * (1.0 - 0.42 * sombra * peso) * mix(1.0, mix(0.80, 1.0, a.a), peso);

	vec3 color;
	float masa = textureLod(mapa_ruido, p * 0.021 + 0.2, 2.0).x - 0.5;
	if (modo == 0) {
		// los dos pastos son del mismo llano: uno entra en el otro a manchones, y no por la línea recta de los casilleros
		float manchones = textureLod(mapa_ruido, p * 0.045 + 0.7, 0.0).x + textureLod(mapa_ruido, p * 0.13 + 0.3, 0.0).x - 1.0;
		float claro = mix(smoothstep(0.36, 0.64, w_claro / max(1.0 - w_agua - w_meseta, 0.05)), smoothstep(0.12, 0.88, pasto_claro / llano + manchones * 0.7), grano);
		vec3 pasto = mix(suelos[2] * dibujo(uv, 0.0), suelos[3] * dibujo(uv + 0.31, 1.0), claro);
		color = mix(pasto, suelos[4] * dibujo(uv + 0.67, 2.0), smoothstep(0.40, 0.60, w_meseta));
		color *= 1.0 + (0.23 + masa * 0.35) * grano;
		// los desniveles que el 2D marca con una línea: donde del noroeste viene algo más alto
		float baja = -(dFdx(nivel) + dFdy(nivel)) / px;
		color *= 1.0 - 0.50 * smoothstep(0.45, 1.15, baja) * mix(1.0, smoothstep(0.02, 0.25, w_meseta + w_agua), grano) * (1.0 - agua);
		// la playa
		color = mix(color, mix(color, suelos[4] * 1.25, 0.75), smoothstep(0.30, 0.47, mar) * grano * (1.0 - roca));
	} else {
		color = lisos[0] * (1.0 + masa * 0.10 * grano);
	}
	vec3 de_agua = modo == 0 ? suelos[1] : lisos[1];
	vec3 de_colina = modo == 0 ? suelos[5] : lisos[2];
	vec3 de_arbol = modo == 0 ? suelos[6] : lisos[3];

	if (modo == 1) {                         // el reino: su color encima del relieve, y la frontera entera
		int cual = 0;
		for (int k = 1; k < 8; k++)
			if (de[k] > de[cual]) cual = k;
		if (cual > 0) {
			float v = de[cual] / n;
			float adentro = corte(v);
			float ancho = max(1.5 * px, 0.55);
			float raya = 1.0 - smoothstep(0.0, 1.0, (v - 0.5) / max(length(vec2(dFdx(v), dFdy(v))) / px, 0.05) / ancho - 0.35);
			color = mix(color, mix(color * mix(vec3(1.0), colores[cual], 0.6), colores[cual], 0.62), adentro);
			color = mix(color, colores[cual] * 1.12, adentro * raya);
		}
	}
	color *= mix(relieve, 1.0, agua);
	color = mix(color, de_colina * dibujo(uv * 2.3, 4.0) * relieve * (0.92 + 0.35 * bulto.x * grano), roca);
	// el agua: más honda, más oscura, con la espuma pegada a la orilla
	float hondo = smoothstep(0.02, 0.95, (AGUA - a.x) * 0.9);
	vec3 rizo = vec3(textureLod(mapa_ruido, p * vec2(0.035, 0.075), 0.0).y - 0.5) * (modo == 0 ? 0.42 : 0.12) * grano;
	vec3 mojado = mix(de_agua * 1.35 + vec3(0.02, 0.07, 0.06) * grano * peso, de_agua * (modo == 0 ? 0.84 : 0.88), hondo) + rizo * de_agua;
	float espuma = (1.0 - smoothstep(0.0, 1.0, (mar - 0.5) / max(fwidth(mar), 1e-4) / max(0.62 / px, 1.4))) * (0.55 + 0.45 * smoothstep(0.35, 0.65, textureLod(mapa_ruido, p * 0.11, 0.0).z));
	mojado = mix(mojado, vec3(0.86, 0.92, 0.92), espuma * (modo == 0 ? 0.55 : 0.34) * step(0.001, grano));
	mojado *= 1.0 - 0.35 * sombra * peso;
	color = mix(color, mojado, agua);

	// los árboles
	// lo que queda entre un árbol y otro está a la sombra de las copas, y casi no se distingue de ellas: el bosque es una masa. Un árbol suelto se ve más grande
	// que su casillero sin llegar al medio del de al lado
	vec3 hoja = vec3(1.0 + masa * 0.8 * grano) * (0.80 + 0.40 * copa_tinte) * (0.34 + 0.80 * copa_brilla);
	float arbol = max(clamp(bola / px + 0.5, 0.0, 1.0) * step(1e-4, bola), corte(mix(w_arbol, tupido + 0.04, grano)));
	color *= 1.0 - 0.50 * smoothstep(0.12, 0.60, echa) * (1.0 - agua * 0.5);
	color = mix(color, (modo == 0 ? suelos[2] * vec3(0.40, 0.70, 0.55) : lisos[0] * vec3(0.22, 0.52, 0.25)) * hoja, bosque * 0.92 * (1.0 - agua) * (1.0 - roca) * grano);
	color = mix(color, de_arbol * 1.12 * hoja + de_arbol.g * vec3(0.40, 0.50, 0.10) * max(copa_brilla - 0.95, 0.0) * grano, arbol);
	if (w_fuego > 0.0) {                     // un incendio, con su resplandor
		float arde = corte(w_fuego);
		vec3 llama = mix(vec3(1.0, 0.20, 0.03), vec3(1.0, 0.62, 0.12), grano * smoothstep(0.52, 0.80, w_fuego));
		color = mix(color, vec3(1.0, 0.30, 0.05), 0.55 * smoothstep(0.20, 0.50, w_fuego));
		color = mix(color, llama, arde);
	}

	// lo que se vio y ya no se ve, más oscuro y apagado; y lo que nunca, negro. Los dos, con el borde blando
	float ve = clamp(claridad / n, 0.0, 1.0);
	ve = smoothstep(0.0, 1.0, ve);
	if (modo == 0) color = mix(vec3(dot(color, vec3(0.30, 0.55, 0.15))), color, mix(0.80, 1.0, ve));
	color *= mix(modo == 0 ? 0.70 : 0.84, 1.0, ve);
	color *= smoothstep(0.44, 0.58, visto);
	COLOR = vec4(clamp(color, 0.0, 1.0), 1.0);
}
