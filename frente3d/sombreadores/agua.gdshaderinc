// El agua, para agua.gdshader y agua_reflejos.gdshader: qué hace está arriba de la primera. GPL-3.0-or-later
#include "mundo.gdshaderinc"

uniform sampler2D olas : filter_linear_mipmap_anisotropic, repeat_enable;     // normal xy, burbujas, altura
uniform vec3 color_bajo : source_color = vec3(0.36, 0.42, 0.33);          // mar y lagos grandes
uniform vec3 color_medio : source_color = vec3(0.13, 0.26, 0.27);
uniform vec3 color_hondo : source_color = vec3(0.055, 0.150, 0.185);
uniform vec3 charca_bajo : source_color = vec3(0.24, 0.215, 0.135);         // agua dulce, turbia de barro y de hojas
uniform vec3 charca_hondo : source_color = vec3(0.075, 0.105, 0.085);
uniform vec3 color_cielo : source_color = vec3(0.42, 0.55, 0.68);         // estos dos los pone luz3d.gd, con cada luz
uniform vec3 color_nube : source_color = vec3(0.86, 0.88, 0.90);

// Lo que el agua quieta devuelve de la orilla de enfrente
#if defined(NEVADO)
const vec3 BARRANCA = vec3(0.20, 0.23, 0.27);
#elif defined(ARIDO)
const vec3 BARRANCA = vec3(0.085, 0.066, 0.034);
#else
const vec3 BARRANCA = vec3(0.040, 0.052, 0.022);
#endif
#ifdef NEVADO
uniform sampler2D hielo : filter_linear_mipmap, repeat_enable;            // cuánto falta para el borde de la placa, un número por placa, y su escarcha
#endif

const vec3 EN_SOMBRA = vec3(0.34, 0.60, 0.72);   // cuánto le queda del sol al agua a la sombra, por color
uniform mat4 casco = mat4(0.0);     // del mundo al bote a flote (vida.gd, cada cuadro): adentro no hay agua, y alrededor hay espuma

varying vec3 lugar;
varying vec3 filosa;            // la normal con las pendientes exageradas: la usan los destellos
varying float brillo;

void vertex() {
	lugar = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

vec4 ola_girada(vec2 p, float c, float s, float escala, vec2 corre) {      // la misma ola en otro rumbo y tamaño
	vec4 o = texture(olas, mat2(vec2(c, s), vec2(-s, c)) * p * escala + corre);
	vec2 g = o.xy * 2.0 - 1.0;
	return vec4(g.x * c - g.y * s, g.x * s + g.y * c, o.z, o.w);
}

#ifdef REFLEJOS
uniform sampler2D pantalla : hint_screen_texture, filter_linear, repeat_disable;
uniform sampler2D hondura : hint_depth_texture, filter_nearest, repeat_disable;

// Lo que se ve reflejado: sigue el rayo de a pasos, cada vez más largos, hasta que pasa por atrás de algo que está en la pantalla. a: cuánto vale, 0 si no
// encontró nada
vec4 en_la_orilla(vec3 de, vec3 rumbo, mat4 a_pantalla, mat4 de_pantalla) {
	vec3 q = de;
	float paso = 0.05, anda = 0.0;
	for (int k = 0; k < 28; k++) {
		q += rumbo * paso;
		anda += paso;
		vec4 c = a_pantalla * vec4(q, 1.0);
		vec2 uv = c.xy / c.w * 0.5 + 0.5;
		if (c.w <= 0.0 || uv != clamp(uv, 0.0, 1.0))
			break;
		vec4 v = de_pantalla * vec4(uv * 2.0 - 1.0, textureLod(hondura, uv, 0.0).r, 1.0);
		float adelante = v.z / v.w - q.z;                 // cuánto más cerca de la cámara que el rayo está lo que hay ahí
		if (adelante > 0.0 && adelante < 0.35 + paso * 2.0) {
			for (int j = 0; j < 4; j++) {                    // a mitad de camino y de vuelta, hasta el borde justo: si no, terminaba mordido
				paso *= 0.5;
				vec3 r = q - rumbo * paso;
				vec4 e = a_pantalla * vec4(r, 1.0);
				vec2 w = e.xy / e.w * 0.5 + 0.5;
				vec4 h = de_pantalla * vec4(w * 2.0 - 1.0, textureLod(hondura, w, 0.0).r, 1.0);
				if (h.z / h.w > r.z) {
					q = r;
					uv = w;
					anda -= paso;
				}
			}
			vec2 orilla = min(uv, 1.0 - uv);
			// lo que está más alto se refleja más lejos y se pierde entre las olas
			return vec4(textureLod(pantalla, uv, 0.0).rgb, smoothstep(0.0, 0.06, min(orilla.x, orilla.y)) * smoothstep(1.1, 0.0, anda));
		}
		paso *= 1.10;
	}
	return vec4(0.0);
}
#endif

void fragment() {
	vec2 p = lugar.xz;
	vec2 um = uv_mundo(adentro(p));                                 // afuera del mapa sigue lo de adentro, como en un espejo
	float fondo = lugar.y - textureLod(mapa_alturas, um, 0.0).x;    // profundidad en vertical
	float mar = textureLod(mapa_zonas, um, 0.0).a;                  // 1 mar abierto, 0 charca
	float t = TIME;
	float calma = texture(mapa_ruido, p * 0.011 + t * vec2(0.0012, 0.0008)).x;      // manchones de viento sobre el agua
	float racha = smoothstep(0.30, 0.80, calma);
	vec4 mayor = ola_girada(p, 0.96, 0.28, 0.061, t * vec2(-0.0065, 0.001));     // mar de fondo: crestas cada 3 a 4 celdas
	vec4 media = ola_girada(p, 0.80, -0.60, 0.170, t * vec2(-0.017, 0.003));     // oleaje: cada celda, más o menos
	bool simple = nivel_grafico == 0;                            // la calidad baja: sin rizo ni reflejo de la orilla de enfrente, y con la espuma más gruesa, que sale de lo que ya se leyó
	vec4 menor = simple ? vec4(0.0, 0.0, 0.5, 0.5) : ola_girada(p, 0.99, 0.10, 0.47, t * vec2(-0.036, -0.012));      // rizo
	float hondo = smoothstep(0.02, 0.9, fondo);
	float mueve = mix(0.22, 1.0, mar);
	vec2 chica = mueve * (media.xy * mix(0.60, 1.0, racha) * (0.35 + 0.65 * hondo) + menor.xy * mix(0.30, 0.80, racha));
	vec2 g = mayor.xy * 0.45 * hondo * mar + chica;
	vec3 n = normalize(vec3(g.x * 0.50, 1.0, -g.y * 0.50));
	float alto = mayor.w * 0.5 + media.w * 0.35 + menor.w * 0.15;       // 0 valle, 1 cresta

	float turbio = 1.0 - exp(-max(fondo, 0.0) * mix(8.5, 3.6, mar));
	float h = max(fondo, 0.0) + (calma - 0.5) * 0.35 * hondo;
	vec3 col = mix(mix(color_bajo, color_medio, smoothstep(0.05, 0.55, h)), color_hondo, smoothstep(0.35, 1.5, h));
	col = mix(mix(charca_bajo, charca_hondo, smoothstep(0.0, 0.24, h)), col, mar);
	col *= mix(1.0, mix(0.72, 1.18, smoothstep(0.15, 0.85, alto)) * mix(0.88, 1.10, racha), mar);
	// luz que atraviesa la cresta: verde claro del lado que mira a la cámara
	vec3 mira = (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz;
	float cara = clamp(dot(normalize(mira.xz + 1e-4), n.xz) * 2.2 + 0.25, 0.0, 1.0);
	col = mix(col, mix(vec3(0.05, 0.30, 0.32), color_bajo, 0.25), smoothstep(0.55, 0.95, alto) * cara * mix(0.16, 0.36, racha) * hondo * mar);
	// el cielo: en las caras que se tienden al otro lado, y en el agua quieta, con sus nubes, que las olitas deshacen
	float tendida = 1.0 - clamp(dot(normalize(vec3(n.x * 2.2, n.y, n.z * 2.2)), mira), 0.0, 1.0);
	float r1 = simple ? 0.5 : texture(mapa_ruido, p * vec2(0.13, 0.19) + n.xz * 0.2 - t * vec2(0.0016, 0.0009)).y;      // bordes deshilachados
	float nube = smoothstep(0.30, 0.84, texture(mapa_ruido, p * vec2(0.021, 0.034) + n.xz * 0.30 + t * vec2(0.0011, 0.0004)).x * 0.75 + (r1 - 0.5) * 0.35 + 0.12);
	vec3 cielo = mix(color_cielo, color_nube, nube * mix(0.70, 0.55, mar));
	// contra la orilla de enfrente el agua quieta no devuelve cielo sino la barranca y el pasto
	float enfrente = mar > 0.98 || simple ? 0.0 : (1.0 - mar) * smoothstep(-0.42, -0.10, textureLod(mapa_alturas, uv_mundo(adentro(p + vec2(n.x * 0.5, -0.42 + n.z * 0.5))), 0.0).x);
	cielo = mix(cielo, BARRANCA, enfrente);
#ifdef REFLEJOS
	// lo tuercen las olas grandes; el rizo lo rompería en puntos
	vec2 lomo = (mayor.xy * 0.45 * hondo * mar + mueve * media.xy * 0.7) * 0.40;
	vec3 lisa = (VIEW_MATRIX * vec4(normalize(vec3(lomo.x, 1.0, -lomo.y)), 0.0)).xyz;
	vec4 orilla = en_la_orilla(VERTEX, reflect(-VIEW, lisa), PROJECTION_MATRIX, INV_PROJECTION_MATRIX);
	cielo = mix(cielo, orilla.rgb, orilla.a);
#endif
	float devuelve = mix(0.20 + 0.22 * nube, clamp(pow(tendida, 2.2) * 0.80, 0.0, 0.36), mar) * mix(0.75, 1.0, hondo) * smoothstep(0.0, 0.05, fondo);
#ifdef REFLEJOS
	devuelve = mix(devuelve, 0.34 * smoothstep(0.0, 0.05, fondo), orilla.a);
#endif

	// el bote: distancia a su línea de flotación, con las mismas curvas de arte/terreno/vida.py (bote())
	vec3 b = (casco * vec4(lugar, 1.0)).xyz;
	float seco = 0.0, borda = 9.0;
	if (casco[3][3] > 0.5 && abs(b.x) < 1.7 && abs(b.z) < 1.1) {
		float eslora = pow(clamp(b.y - 0.015, 0.001, 1.0) / 0.16, 0.2);                       // hasta dónde llega el casco a esta altura
		float manga = 0.37 * pow(sin(pow(clamp((b.y - 0.015) / 0.255, 0.0, 1.0), 0.8) * 1.5708), 0.75);
		vec2 u = max(abs(b.xz) / vec2(eslora, manga), vec2(0.02));
		float f = pow(u.x, 2.6) + pow(u.y, 1.333) - 1.0;
		borda = f / length(vec2(2.6 * pow(u.x, 1.6) / eslora, 1.333 * pow(u.y, 0.333) / manga));
		seco = step(borda, -0.004);
		col *= mix(0.42, 1.0, smoothstep(-0.02, 0.17, borda));                                   // el casco se refleja oscuro contra la madera
	}

	// espuma: el filo del agua, que sube y baja, y dos rompientes que llegan paralelas a la costa y se deshacen
	float r = texture(mapa_ruido, p * 0.09).y;
	float r2 = simple ? r : texture(mapa_ruido, p * 0.31 + 0.5 - t * vec2(0.008, 0.005)).x;
	float burbuja = simple ? media.z * 0.6 + mayor.z * 0.4 : texture(olas, p * 0.55 + g * 0.05 + t * vec2(0.006, 0.004)).b * 0.6 + texture(olas, p * 1.27 - t * 0.009).b * 0.4;
	float fase = fondo * 4.2 + t * 0.16 + r * 1.1;
	float cresta = fract(fase);                                   // 1 = frente de la ola, que cae hacia la orilla
	float ola = pow(cresta, 5.0) * smoothstep(1.0, 0.94, cresta) * smoothstep(0.55, 0.12, fondo) * smoothstep(0.30, 0.62, r2);
	float filo = smoothstep(0.065, 0.0, fondo - 0.018 * sin(t * 0.6 + r * 9.0) - 0.02 * r2) * smoothstep(0.34, 0.66, r2 * 0.6 + r * 0.4);      // de a tramos: entera, dibujaba un hilo blanco
	// palomas: mar adentro rompe sólo la cresta más alta, y sólo donde sopla
	float paloma = smoothstep(0.80, 0.97, mayor.w * 0.55 + media.w * 0.45) * smoothstep(0.55, 0.85, calma + (r - 0.5) * 0.5) * hondo;
	float cuanta = clamp(ola * 1.05 + filo * 0.72 + paloma * (simple ? 0.0 : 0.62), 0.0, 1.0) * smoothstep(0.35, 0.85, mar);
	// la simple no tiene burbujas que la corten en el borde: es un velo blando, que de lejos se va
	float espuma = simple ? cuanta * mix(0.15, 0.55, burbuja) * smoothstep(55.0, 20.0, -VERTEX.z)
			: smoothstep(mix(0.96, 1.0, hondo) - cuanta, mix(1.72, 1.46, hondo) - cuanta, burbuja) * smoothstep(0.0, 0.30, cuanta) * mix(0.60, 0.95, menor.z);      // de a poco, y mar adentro algo más justo: con el corte de antes, en la orilla eran papeles recortados
	if (!simple)      // y alrededor, lo que queda de la ola: un velo que deja ver la arena
		espuma = max(espuma, smoothstep(0.0, 0.75, cuanta) * (1.0 - hondo) * mix(0.10, 0.36, burbuja));
	// contra el casco, un hilo blando que se afina y se corta, y algo de burbuja donde pega la ola
	if (borda < 0.4) {
		float n1 = texture(mapa_ruido, p * 0.47 + t * vec2(0.010, -0.007)).x, n2 = texture(mapa_ruido, p * 1.9 - t * 0.02).y;
		float hilo = smoothstep(0.022 + 0.050 * smoothstep(0.35, 0.70, n1), 0.0, borda) * smoothstep(0.22, 0.62, n1 * 0.6 + n2 * 0.4);
		float ruedo = smoothstep(0.06 + 0.12 * n1, 0.02, borda) * smoothstep(0.42, 0.66, burbuja) * smoothstep(0.35, 0.65, n1);
		espuma = max(espuma, max(hilo * 0.75, ruedo * 0.55));
	}

#ifdef NEVADO
	// contra la orilla el agua se heló y el oleaje partió el hielo: placas pegadas en lo playo y sueltas, más chicas y más ralas, a medida que se hace hondo
	vec3 q = texture(hielo, p * 0.27 + mayor.xy * 0.004).rgb;
	float helada = smoothstep(mix(0.52, 0.34, mar), 0.03, fondo + (r - 0.5) * 0.36);      // cuánto hielo hay acá; en una charca llega más adentro
	float falta = mix(0.95, 0.10, helada);
	float hay = step(q.g, helada * 1.5) * smoothstep(0.02, 0.10, helada);
	float placa = smoothstep(falta - 0.10, falta, q.r) * hay;
	float canto = placa * smoothstep(falta + 0.30, falta - 0.02, q.r);                    // hacia el filo se afina: se le ve el azul de adentro
	float bajo_agua = smoothstep(falta - 0.42, falta - 0.04, q.r) * hay * (1.0 - placa);  // y sigue un poco más, hundido
	espuma *= 1.0 - placa;
#endif

	float vista = clamp(dot(n, mira), 0.0, 1.0);
	float fresnel = 0.02 + 0.98 * pow(1.0 - vista, 5.0);
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	vec2 pico = chica * 0.75 + menor.xy * 1.5;
	filosa = normalize((VIEW_MATRIX * vec4(normalize(vec3(pico.x, 0.95, -pico.y)), 0.0)).xyz);
	brillo = (1.0 - espuma) * mix(0.25, 1.0, mar) * smoothstep(48.0, 20.0, -VERTEX.z) * mix(0.08, 1.0, racha) * (0.25 + 0.75 * hondo)
			* smoothstep(0.42, 0.78, texture(mapa_ruido, p * 0.37 - t * vec2(0.011, 0.006)).y * 0.6 + media.w * 0.4);      // a manojos sobre las crestas, no un punteado parejo
	ALBEDO = mix(col * (1.0 - devuelve), vec3(0.74, 0.78, 0.76), espuma);
	EMISSION = cielo * devuelve * (1.0 - espuma);
	ROUGHNESS = mix(0.16, 0.8, espuma);
	SPECULAR = 0.5;
	float borde = (1.0 - mar) * smoothstep(0.0, 0.012, fondo) * 0.62;       // el agua quieta empieza de una, sin desvanecerse
	float tapa = mix(0.96, 1.0, smoothstep(0.45, 0.80, fondo));        // en lo hondo no se ve el fondo: si no, un bote hacía dos sombras
	ALPHA = (1.0 - seco) * clamp(max(max(max(turbio * tapa, borde), fresnel + 0.10), espuma * 0.92) * smoothstep(-0.005, 0.02, fondo), 0.0, 1.0);
#ifdef NEVADO
	if (placa > 0.0) {
		vec3 helado = mix(vec3(0.30, 0.40, 0.48), vec3(0.58, 0.635, 0.69), smoothstep(0.30, 0.72, q.b));
		helado = mix(helado, vec3(0.105, 0.285, 0.375), canto * 0.88);
		ALBEDO = mix(ALBEDO, helado, placa);
		EMISSION *= 1.0 - placa;
		NORMAL = normalize(mix(NORMAL, normalize((VIEW_MATRIX * vec4((q.b - 0.5) * 0.25, 1.0, (0.5 - q.b) * 0.25, 0.0)).xyz), placa));
		ROUGHNESS = mix(ROUGHNESS, 0.72, placa);
		brillo *= 1.0 - placa;
		ALPHA = max(ALPHA, placa * mix(0.97, 0.80, canto) * smoothstep(-0.005, 0.02, fondo) * (1.0 - seco));
	}
	ALBEDO = mix(ALBEDO, vec3(0.13, 0.31, 0.38), bajo_agua * 0.55);
	ALPHA = max(ALPHA, bajo_agua * 0.55 * smoothstep(-0.005, 0.02, fondo) * (1.0 - seco));
#endif
}

// El sol de las dos luces está bajo y detrás de la cámara: para devolverlo, el agua tendría que inclinarse 35 a 45 grados.
// Los destellos salen entonces de la normal exagerada, que es lo que hacen las olitas que esta malla no tiene.
void light() {
	float luz = clamp(dot(NORMAL, LIGHT) * 0.85 + 0.15, 0.0, 1.0);
	// el fondo ya trae su sombra: si además se le saca todo el sol al agua, lo playo queda color barro. Lo que está a la
	// sombra sigue lleno de luz del cielo y de alrededor: baja menos y tira al azul
	vec3 paso = LIGHT_IS_DIRECTIONAL ? mix(EN_SOMBRA, vec3(1.0), ATTENUATION) : vec3(ATTENUATION);
	DIFFUSE_LIGHT += luz * paso * LIGHT_COLOR / PI;
	vec3 medio = normalize(LIGHT + VIEW);
	// mirando hacia el sol alcanza con la ola tal cual es: exagerarla ahí llenaría el mar de blanco
	float contra = smoothstep(0.80, 0.96, dot(medio, (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz));
	vec3 arriba = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
	float d = clamp(dot(normalize(mix(filosa, arriba, contra * 0.66)), medio), 0.0, 1.0);
	SPECULAR_LIGHT += (pow(d, mix(420.0, 1100.0, contra)) * mix(1.7, 1.0, contra) + pow(d, 24.0) * 0.025) * brillo * ATTENUATION * LIGHT_COLOR * SPECULAR_AMOUNT;
}
