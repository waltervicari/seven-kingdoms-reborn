// Pasto en matas. La placa lo apoya y lo colorea leyendo los mapas del mundo: no hay lista de matas en memoria,
// y donde el mapa dice camino, piedra o construcción, no crece. GPL-3.0-or-later
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_disabled, skip_vertex_transform;
#include "mundo.gdshaderinc"

uniform float lejos = 38.0;         // desde acá se va achicando
uniform float con_sombra = 27.0;    // en la alta y la máxima, hasta dónde una mata le hace sombra a las otras
uniform bool suelto = false;        // flores y juncos: ya vienen apoyados y ralos desde mundo.py
uniform float claridad = 1.0;

varying vec3 color;
#if defined(NEVADO)
const float PARECIDA = 0.0;         // cuánto toma el pasto del color del suelo de ahí
const vec3 HOJA_BAJA = vec3(0.090, 0.066, 0.036), HOJA_ALTA = vec3(0.250, 0.190, 0.105);      // hoja ancha, junco: helado, es paja
#elif defined(ARIDO)
const float PARECIDA = 0.55;
const vec3 HOJA_BAJA = vec3(0.050, 0.055, 0.018), HOJA_ALTA = vec3(0.150, 0.150, 0.052);
#else
const vec3 HOJA_BAJA = vec3(0.030, 0.046, 0.012), HOJA_ALTA = vec3(0.074, 0.102, 0.026);
#endif

float azar(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	vec2 um = uv_mundo(o.xz);
	vec4 zon = textureLod(mapa_zonas, um, 0.0);
	float a = azar(o.xz), d = distance(o, MAIN_CAM_INV_VIEW_MATRIX[3].xyz);      // la del jugador, también cuando se dibuja la sombra
#if defined(NEVADO)
	float tupido = 0.09 + 0.16 * smoothstep(0.55, 0.75, textureLod(mapa_ruido, o.xz * 0.037 + 0.6, 0.0).x);      // asoma alguna mata seca, en manchones
#elif defined(ARIDO)
	float tupido = 0.10 + 0.62 * smoothstep(0.42, 0.72, textureLod(mapa_ruido, o.xz * 0.037 + 0.6, 0.0).x);      // ralo, y pelado de a ratos
#else
	const float tupido = 1.05;
#endif
	if (!suelto && (a > hay_pasto(zon.g) * tupido || d > lejos)) {      // acá no crece: ni se leen los otros mapas
		POSITION = vec4(0.0, 0.0, -2.0, 1.0);
	} else {
	vec4 alt = textureLod(mapa_alturas, um, 0.0);
	float claro = textureLod(mapa_mascaras, um, 0.0).g;
	vec4 r = textureLod(mapa_ruido, o.xz * 0.071, 0.0);
	float e = 1.0, junta = smoothstep(6.0, 16.0, d);      // de lejos, la mata se junta con el prado
	if (!suelto) {
		// matorrales y claros: no todo tiene la misma altura
		// hacia lo pisado se ralea y se achica: el borde del camino no es un escalón de pasto
		float hay = hay_pasto(zon.g), largo = crecido(zon.g) * (nivel_grafico == 0 ? 0.15 : 1.0);      // con un cuarto de las matas, las altas eran púas sueltas
		e = mix(0.55, 1.05, smoothstep(0.3, 0.8, r.y)) * mix(0.38, 1.0, smoothstep(0.1, 0.95, hay));
		e *= mix(0.72, 2.10, smoothstep(0.1, 0.9, largo + (a - 0.5) * 0.6));
		e *= 1.0 - smoothstep(lejos * 0.75, lejos, d);
		if (IN_SHADOW_PASS) e *= 0.85 * (1.0 - smoothstep(0.55, 0.95, d / con_sombra));      // se va de a poco: si no, una raya andaba con la cámara
	}
	vec3 v = VERTEX * e;
	float fase = TIME * 1.7 + o.x * 0.9 + o.z * 0.6;
	float racha = textureLod(mapa_ruido, o.xz * 0.035 - viento.xy * TIME * 0.06, 0.0).x;
	racha = smoothstep(0.30, 0.72, racha);                            // la ráfaga corre por el prado: el pasto se acuesta y brilla
	vec2 mueve = viento.xy * viento.z * (racha * 0.105 + 0.020 * sin(fase + COLOR.g * 5.0) * (0.4 + racha)) * COLOR.b * (suelto ? 1.6 : 1.0);
	vec3 w = (MODEL_MATRIX * vec4(v, 1.0)).xyz + vec3(mueve.x, 0.0, mueve.y) * e;
	if (!suelto) w.y = alt.x + (MODEL_MATRIX * vec4(v, 0.0)).y;
	vec3 n = normalize(vec3(alt.y, sqrt(max(1.0 - alt.y * alt.y - alt.z * alt.z, 0.0)), alt.z));
	float suya = suelto ? 0.55 : mix(0.50, 0.12, junta);
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(n + (MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz * vec3(suya, 0.0, suya)), 0.0)).xyz);
	VERTEX = (VIEW_MATRIX * vec4(w, 1.0)).xyz;
	POSITION = PROJECTION_MATRIX * vec4(VERTEX, 1.0);

	vec2 masa = masas(o.xz);
#if defined(NEVADO) || defined(ARIDO)
	a = fract(a * 13.7);                          // cuál crece ya lo gastó
	const vec3 SECA = HIERBA;
	vec3 c = mix(HIERBA, prado(claro, masa), PARECIDA) * mix(0.75, 1.15, a);
#else
	const vec3 SECA = PRADO_PAJA;
	vec3 c = prado(clamp(claro + (a - 0.5) * 0.20, 0.0, 1.0), masa);
#endif
	c = mix(c, SECA * 1.05, smoothstep(0.72, 0.86, COLOR.g) * 0.75 * COLOR.r * (1.0 - 0.75 * junta));      // de cada mata, alguna hoja ya seca desde la punta
	float tono = fract(COLOR.g * 7.3);
	c *= suelto ? mix(0.78, 1.20, tono) : mix(mix(0.80, 1.18, tono), 1.0, 0.65 * junta);
	c *= mix(vec3(1.0), PASTO_ALTO, es_meseta(zon.r));
	c *= mix(mix(0.42, 1.50, COLOR.r), mix(0.80, 1.16, COLOR.r), suelto ? 0.0 : junta) * mix(0.55, 1.0, alt.a) * claridad;
	c *= mix(0.94, 1.16, racha * COLOR.b);
	if (COLOR.a < 0.95) {
		if (COLOR.a > 0.8) c = mix(HOJA_BAJA, HOJA_ALTA, COLOR.r) * mix(0.75, 1.25, COLOR.g) * mix(0.55, 1.0, alt.a);                    // hoja ancha, junco
		else if (COLOR.a > 0.65) c = mix(vec3(0.14, 0.092, 0.030), vec3(0.31, 0.215, 0.070), COLOR.r) * mix(0.75, 1.15, COLOR.g);                                      // espiga
		else if (COLOR.a > 0.5) c = mix(vec3(0.055, 0.028, 0.013), vec3(0.120, 0.062, 0.028), COLOR.r);                                                             // puro
	}
	if (COLOR.a < 0.5 && COLOR.a > 0.15) {   // la cabeza de un cardo
		c = mix(vec3(0.070, 0.022, 0.060), vec3(0.270, 0.095, 0.250), COLOR.r);
	} else if (COLOR.a < 0.5) {   // pétalos
		vec3 p = INSTANCE_CUSTOM.x < 0.30 ? vec3(0.62, 0.60, 0.50) : (INSTANCE_CUSTOM.x < 0.75 ? vec3(0.66, 0.47, 0.05) : vec3(0.30, 0.20, 0.44));
		c = mix(vec3(0.80, 0.55, 0.06), p, COLOR.r);
	}
	c = mix(c, c * vec3(0.66, 0.70, 0.68) + vec3(0.012, 0.014, 0.015) * COLOR.r, lluvia);      // mojado: más oscuro, y la punta brilla
	if (nieve > 0.0) {      // con los mismos manchones que el suelo (terreno.gdshader): ahí se hunde, y lo que asoma queda blanco
		float deja = se_junta(um), donde = donde_nieva(o.xz, alt.z, zon.b), tapada = capa_de_nieve(deja, donde);
		POSITION = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(w.x, w.y - 0.07 * tapada * tapada * e, w.z, 1.0));
		c = invernar(c, min(nieve * 1.7, 1.0));
		c = mix(c, NIEVE * 0.94, escarcha(deja, donde) * smoothstep(0.35, 1.0, COLOR.r + (a - 0.5) * 0.5) * 0.42 * smoothstep(-0.34, -0.20, alt.x));      // en las puntas; en lo que flota en el agua, no
		c = mix(c, NIEVE * mix(0.80, 1.05, COLOR.r), smoothstep(0.35, 0.95, tapada + (a - 0.5) * 0.35) * (suelto ? 0.55 : 0.90));      // en el borde asoman las briznas
	}
	color = c;
	}
}

void fragment() {
	if (!FRONT_FACING) NORMAL = -NORMAL;
	ALBEDO = clamp(color, vec3(0.012), vec3(0.95));   // una brizna más fina que un píxel se lee fuera de rango: punto negro
	ROUGHNESS = 1.0;
}
