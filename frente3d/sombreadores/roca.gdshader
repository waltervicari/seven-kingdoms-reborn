// Piedra: textura proyectada desde tres lados, pasto y musgo en lo que mira al cielo, y el pie se funde con el suelo.
// GPL-3.0-or-later
shader_type spatial;
render_mode specular_schlick_ggx, diffuse_lambert;
stencil_mode write, 2;      // tapa: al que quede detrás se lo ve como silueta (silueta.gdshaderinc)
#include "mundo.gdshaderinc"

uniform sampler2DArray suelo_color : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D risco_color : source_color, filter_linear_mipmap, repeat_enable;       // color y altura
uniform sampler2D risco_normal : filter_linear_mipmap, repeat_enable;                    // normal xy y oclusión
uniform float escala = 0.42;
uniform float verdor = 1.0;
uniform float veta = 1.0;          // cuánto se nota el dibujo de la piedra: en un canto chico, poco
uniform float capas = 0.0;         // bandas de color de la roca de fondo: siguen de largo por todo el acantilado
uniform vec3 matiz = vec3(1.0, 1.0, 1.0);
uniform float limpia = 0.0;        // cuánto menos nieve se le junta: a un mineral hay que poder reconocerlo
uniform float mena = 0.0;          // mineral de hierro: oscuro, con vetas de óxido y caras que brillan como metal

// Los bancos de color de la roca de fondo; cuánto tapa lo que crece encima, que en el nevado es nieve; y cuánto de la tierra de arriba es pasto
#if defined(NEVADO)
const vec3 BANCO_OSCURO = vec3(0.70, 0.72, 0.74), BANCO_CLARO = vec3(1.02, 1.02, 1.02);
const float TAPIZ = 1.12;
const vec2 LABIO = vec2(0.20, 0.42);
#elif defined(ARIDO)
const vec3 BANCO_OSCURO = vec3(0.60, 0.52, 0.45), BANCO_CLARO = vec3(1.0, 0.96, 0.90);
const float TAPIZ = 0.80;
const vec2 LABIO = vec2(0.35, 0.60);
#else
const vec3 BANCO_OSCURO = vec3(0.62, 0.55, 0.46), BANCO_CLARO = vec3(1.0, 0.94, 0.85);
const float TAPIZ = 0.85;
const vec2 LABIO = vec2(0.55, 0.75);
#endif

varying vec3 lugar;
varying vec3 nor;
varying vec4 dato;
varying float cresta;              // la piedra que asoma en el filo de un risco

void vertex() {
	lugar = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	nor = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	dato = vec4(COLOR.r, INSTANCE_CUSTOM.x, INSTANCE_CUSTOM.y, COLOR.g);
	cresta = COLOR.b * capas;
}

void fragment() {
	vec3 n = normalize(nor);
	// de cerca, algo de la cara plana de cada triángulo: cantos vivos en vez de barro alisado
	vec3 plana = normalize((INV_VIEW_MATRIX * vec4(cross(dFdy(VERTEX), dFdx(VERTEX)), 0.0)).xyz);
	n = normalize(mix(n, plana * sign(dot(plana, n)), 0.5 * smoothstep(20.0, 8.0, -VERTEX.z) * veta));
	vec3 p = lugar * escala + dato.y * 3.0;
	vec3 w = pow(abs(n), vec3(5.0)); w /= w.x + w.y + w.z;
	vec3 c = vec3(0.0), g = vec3(0.0); float ao = 0.0;
	if (w.x > 0.06) { vec2 u = vec2(p.z, -p.y); c += texture(risco_color, u).rgb * w.x; vec3 t = texture(risco_normal, u).xyz; vec2 q = t.xy * 2.0 - 1.0; g += vec3(0.0, q.y, q.x) * w.x; ao += t.z * w.x; }
	if (w.z > 0.06) { vec2 u = vec2(p.x, -p.y) + 0.37; c += texture(risco_color, u).rgb * w.z; vec3 t = texture(risco_normal, u).xyz; vec2 q = t.xy * 2.0 - 1.0; g += vec3(q.x, q.y, 0.0) * w.z; ao += t.z * w.z; }
	if (w.y > 0.06) { vec2 u = p.xz + 0.71; c += texture(risco_color, u).rgb * w.y; vec3 t = texture(risco_normal, u).xyz; vec2 q = t.xy * 2.0 - 1.0; g += vec3(q.x, 0.0, -q.y) * w.y; ao += t.z * w.y; }
	float s = max(w.x * step(0.06, w.x) + w.y * step(0.06, w.y) + w.z * step(0.06, w.z), 0.01);
	c /= s; ao /= s;
	vec3 m = normalize(n + g * 0.9 * veta);

	vec4 r = texture(mapa_ruido, lugar.xz * 0.21 + lugar.y * 0.17);
	c = mix(vec3(0.42, 0.38, 0.29), c, veta);
	c *= matiz * mix(0.84, 1.14, dato.y) * mix(0.80, 1.15, r.x);
	c *= mix(vec3(1.0), vec3(0.78, 0.74, 0.62), smoothstep(0.45, 0.85, texture(mapa_ruido, vec2(lugar.x + lugar.z, lugar.y * 0.25) * 0.35).y) * 0.6);   // chorreado
	if (capas > 0.0) {
		float q = lugar.y * 1.9 + (texture(mapa_ruido, lugar.xz * 0.023).x - 0.5) * 2.6 + (r.y - 0.5) * 0.35;
		vec4 banda = texture(mapa_ruido, vec2(q * 0.21, 0.37 + lugar.x * 0.004));
		c *= mix(BANCO_OSCURO, BANCO_CLARO, smoothstep(0.15, 0.75, banda.x)) * mix(1.0, 0.82, smoothstep(0.55, 0.9, banda.y));
	}
	float metal = 0.0, limpio = 0.0;      // de la mena: lo que brilla, y lo que no está oxidado
	if (mena > 0.0) {
		// como el dibujo del original: casi negro, con chispas claras. El óxido chorrea desde las grietas y se junta al pie; pardo y no naranja, que es la arcilla
		float grano = smoothstep(0.20, 0.46, dot(c, vec3(0.35, 0.5, 0.15)));
		float alto = lugar.y - textureLod(mapa_alturas, uv_mundo(adentro(lugar.xz)), 0.0).x;
		vec4 q = texture(mapa_ruido, vec2(lugar.x + lugar.z * 0.7, lugar.y * 0.35) * 1.15 + dato.y);      // estirado para abajo
		vec4 fina = texture(mapa_ruido, lugar.xz * 0.62 + lugar.y * vec2(0.55, -0.47));
		float oxido = smoothstep(0.46, 1.00, q.x * 0.62 + (1.0 - grano) * 0.22 + (fina.z - 0.5) * 0.5 + 0.50 * smoothstep(0.24, 0.0, alto));
		float veta_clara = 1.0 - smoothstep(0.0, 0.085, abs(q.y - 0.5));
		metal = smoothstep(0.55, 0.80, fina.z * 0.75 + veta_clara * 0.42) * (1.0 - oxido);
		vec3 hierro = vec3(0.022, 0.023, 0.028) * mix(0.55, 2.6, grano);
		vec3 rojo = mix(vec3(0.046, 0.020, 0.012), vec3(0.112, 0.045, 0.021), grano * 0.7 + (fina.z - 0.35) * 0.8);
		c = mix(c, mix(mix(hierro, rojo, oxido), vec3(0.42, 0.44, 0.48), metal * 0.8), mena);
		metal *= mena;
		limpio = mena * (1.0 - oxido);
	}
#ifdef ARIDO
	c *= mix(1.0, 0.70, capas * smoothstep(0.65, 0.05, lugar.y - textureLod(mapa_alturas, uv_mundo(adentro(lugar.xz)), 0.0).x + (r.z - 0.5) * 0.30));      // al pie, más cargado: es lo que lo despega del llano
#endif
	c *= mix(0.42, 1.10, dato.x);                                        // rincones oscuros, filos claros

	vec2 um = uv_mundo(adentro(lugar.xz));                              // un filo puede asomar afuera del mapa
	vec4 alt = texture(mapa_alturas, um);
	float alta = texture(mapa_zonas, um).r;
	// el musgo entra por manchas y no llena la cara entera: si la llena, el bloque parece un hueco con pasto adentro
	vec4 mancha = texture(mapa_ruido, lugar.xz * 0.9 + lugar.y * 0.5);
	float arriba = smoothstep(0.80, 1.12, m.y + (r.y - 0.5) * 0.40 + (mancha.y - 0.5) * 0.60) * smoothstep(0.35, 0.75, dato.x) * min(verdor * TAPIZ, 1.0);
	vec3 hierba = prado(texture(mapa_mascaras, um).g, masas(lugar.xz)) * mix(vec3(1.0), texture(suelo_color, vec3(lugar.xz * 0.25, 0.0)).rgb / MEDIO_PASTO, 0.8);   // al tono del pasto de al lado
	hierba *= mix(vec3(1.0), PASTO_ALTO, es_meseta(alta));
	c = mix(c, hierba, arriba);
	float pie = smoothstep(0.24, 0.02, lugar.y - alt.x + (r.z - 0.5) * 0.16 + (mancha.x - 0.5) * 0.16) * step(alt.x, lugar.y + 0.4);
	vec3 tierra = texture(suelo_color, vec3(lugar.xz * 0.25, 2.0)).rgb;
#ifdef NEVADO
	// contra la piedra, el viento amontona: la nieve sube por el pie, más de un lado que del otro
	float monton = smoothstep(0.42, 0.06, lugar.y - alt.x + (r.z - 0.5) * 0.14 + (mancha.x - 0.5) * 0.22 + 0.16 * dot(n.xz, AL_SOL)) * step(alt.x, lugar.y + 0.4) * (1.0 - limpia);
	c = mix(c, hierba * vec3(0.96, 1.0, 1.05), monton * 0.92);
	pie = 0.0;
#endif
	c = mix(c, mix(tierra * 0.62, hierba * 0.75, 0.5 * verdor), pie * (0.85 - 0.60 * mena) * (1.0 - es_meseta(alta)));
	// arriba, la tierra oscura baja sobre la roca y se corta por manchas: no hay una línea entre las dos
	float labio = es_meseta(alta) * smoothstep(0.17, 0.0, abs(lugar.y - alt.x) + (mancha.z - 0.5) * 0.22 + (r.y - 0.5) * 0.10);
	labio = max(labio, capas * smoothstep(0.45, 0.95, dato.w + (mancha.z - 0.5) * 0.6) * smoothstep(0.25, 0.75, n.y + (r.y - 0.5) * 0.4) * 0.85);
	// el último dedo de roca, sucio de tierra que chorrea: si no, el sol lo prende y queda una raya clara en todo el borde
	labio = max(labio, capas * smoothstep(0.88, 0.985, dato.w + (mancha.z - 0.5) * 0.16 + (r.z - 0.5) * 0.08) * 0.80);
	labio *= 1.0 - smoothstep(0.10, 0.45, cresta + (mancha.z - 0.5) * 0.3);      // la que asoma está limpia: es lo que se lee de lejos
#ifdef NEVADO
	labio *= 1.0 - limpia;
#endif
	c = mix(c, mix(tierra * TIERRA_ALTA, hierba, smoothstep(LABIO.x, LABIO.y, mancha.y) * 0.8), labio * 0.92);
	c *= mix(1.0, 0.72, lluvia);
	if (nieve > 0.0) {      // la que se junta mientras nieva: en lo que mira para arriba, de a manchones
		float cae = nieve * se_junta(um) * (1.0 - limpia) * smoothstep(0.35, 0.80, m.y + (r.y - 0.5) * 0.4);
		c = mix(c, NIEVE, smoothstep(-0.10, 0.40, cae * 1.15 - mancha.y * 0.45 - mancha.x * 0.25));
	}

	NORMAL = normalize((VIEW_MATRIX * vec4(m, 0.0)).xyz);
	ALBEDO = c;
	AO = clamp(dato.x * ao, 0.42 * capas, 1.0);           // en la sombra sólo queda la luz del cielo: sin piso, el pie era una raya negra
	AO_LIGHT_AFFECT = 0.30;
	ROUGHNESS = mix(0.88 - 0.22 * limpio, 0.30, metal) * mix(1.0, 0.62, lluvia);
	SPECULAR = 0.3 + 0.1 * limpio - 0.15 * (mena - limpio);
	METALLIC = 0.55 * metal;
}
