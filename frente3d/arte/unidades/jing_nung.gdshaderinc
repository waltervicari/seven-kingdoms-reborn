// El material de Jing Nung (arte/unidades/jing_nung.py): escamas de oro viejo, cuero, laca, marfil, astas y pelo, en un solo mapa propio de 2048.
// Lo mismo que lee sabios.gdshaderinc: propio (color, y en el alfa lo recortado), suyo_normal, suyo_orm; CUSTOM2, por vértice: oclusión, cuánta luz deja pasar, cuánto
// flamea (0 en la raíz de un mechón, 0,7 en la punta) y qué es (0 común, 0,35 brilla solo, 1 pelo del color del reino); y el hueso aaa_luz: cuánto se enciende y cuánto se deshizo.
// Y tres cosas suyas: respira, el fuego le sube por el cuello entre las escamas antes de salir, y el pelo tiene raíz oscura y punta clara.
// GPL-3.0-or-later. Parte de 7k-moderno.
#include "../normandos/huesos.gdshaderinc"
#include "../../sombreadores/dios_contra_la_camara.gdshaderinc"

uniform sampler2D propio : source_color, FILTRO, repeat_disable;
uniform sampler2D suyo_normal : hint_normal, FILTRO, repeat_disable;
uniform sampler2D suyo_orm : hint_default_white, FILTRO, repeat_disable;
uniform float fuerza_normal : hint_range(0.0, 2.0) = 1.15;
uniform float brillo = 2.6;                                     // los ojos
uniform vec3 luz_propia : source_color = vec3(1.0, 0.55, 0.16);
uniform vec3 debajo : source_color = vec3(0.90, 0.42, 0.18);    // la luz que atraviesa las orejas y las llamas de la cara
uniform float sube = 0.35;

varying flat vec3 reino;
varying flat vec2 enciende;
varying vec4 suyo;
varying vec3 en_reposo;

float grano3(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yxz + 33.33);
	return fract((p.x + p.y) * p.z);
}

float nube3(vec3 p) {
	vec3 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(grano3(i), grano3(i + vec3(1, 0, 0)), f.x), mix(grano3(i + vec3(0, 1, 0)), grano3(i + vec3(1, 1, 0)), f.x), f.y),
			mix(mix(grano3(i + vec3(0, 0, 1)), grano3(i + vec3(1, 0, 1)), f.x), mix(grano3(i + vec3(0, 1, 1)), grano3(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

// a cuántos casilleros del cuello está este punto del cuerpo, o -1 si no es del cuerpo de adelante. Las franjas del mapa, las de jing_nung.py
float del_cuello(vec2 uv) {
	return uv.y > 0.1773 && uv.y < 0.3521 ? uv.x * 3.1 : -1.0;
}

void vertex() {
	se_deja_ver = dios_se_deja_ver(MODEL_MATRIX, CAMERA_POSITION_WORLD);
	mat4 m = piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM);
	enciende = hueso_mezclado(0.0, INSTANCE_CUSTOM)[3].xy;
	en_reposo = VERTEX;
	suyo = CUSTOM2;
	// el aire en el pelo: una onda larga que corre hacia la punta, y otra corta que tiembla sólo en ella
	float q = CUSTOM2.b, t = TIME, d = dot(VERTEX, vec3(1.7, 0.9, 2.6)) + COLOR.a * 40.0;
	vec3 flamea = vec3(sin(t * 2.3 - q * 5.0 + d), 0.6 * sin(t * 2.9 - q * 6.0 + d * 1.7 + 1.0), 0.7 * cos(t * 1.9 - q * 4.0 + d * 0.8)) * 0.075 * q * q
			+ vec3(sin(t * 7.1 + d * 5.0), cos(t * 6.3 + d * 7.0), sin(t * 5.7 + d * 3.0)) * 0.016 * q * q;
	float s = del_cuello(UV);
	float respira = s < 0.0 ? 0.0 : 0.0085 * exp(-pow((s - 1.45) / 0.65, 2.0)) * sin(t * 1.571 + COLOR.a * 6.28);
	VERTEX = (m * vec4(VERTEX + NORMAL * respira, 1.0)).xyz + flamea;
	VERTEX.y += sube * enciende.y * enciende.y;
	NORMAL = normalize(mat3(m) * NORMAL);
	TANGENT = normalize(mat3(m) * TANGENT);
	BINORMAL = normalize(mat3(m) * BINORMAL);
	reino = COLOR.rgb;
}

void fragment() {
	if (contra_la_camara(FRAGCOORD.xy)) { discard; }
	vec2 en = UV * vec2(textureSize(propio, 0));
	float chico = max(0.5 * log2(max(dot(dFdx(en), dFdx(en)), dot(dFdy(en), dFdy(en)))), 0.0);      // de lejos, las hebras no se afinan
	vec4 c = texture(propio, UV, -0.5);
	c.a = clamp(c.a * (1.0 + 0.09 * chico), 0.0, 1.0);
	float quema = 0.0;
	if (enciende.y > 0.001) {
		float g = nube3(en_reposo * 8.0) * 0.55 + nube3(en_reposo * 26.0) * 0.45;
		g = clamp((g - 0.2) / 0.6, 0.0, 0.999) * 0.22 + 0.77 * clamp((en_reposo.z + 3.4) / 4.7, 0.0, 1.0);      // primero la cola, y la cabeza al final
		if (g < enciende.y) {
			discard;
		}
		quema = smoothstep(0.13, 0.0, g - enciende.y);
	}
	vec3 orm = texture(suyo_orm, UV).rgb, color = c.rgb;
	float luz = dot(color, vec3(0.3, 0.59, 0.11));
	float pelo = clamp(suyo.a * 2.0 - 1.0, 0.0, 1.0);
	float solo = smoothstep(0.15, 0.30, suyo.a) * (1.0 - pelo) * step(suyo.a, 0.5);
	if (pelo > 0.01) {
		// como en las telas de los edificios: el amarillo, que es muy claro, va más oscuro
		float gris = dot(reino, vec3(0.3, 0.59, 0.11)), punta = clamp(suyo.b / 0.7, 0.0, 1.0);
		vec3 tinte = mix(mix(reino, vec3(gris), 0.08), reino * 0.75, smoothstep(0.42, 0.56, gris));
		vec3 claro = tinte * 1.45 + vec3(0.10, 0.065, 0.028);      // las puntas, tostadas por el sol
		float v = luz * luz * 1.3 + luz * 0.55;
		color = mix(color, mix(tinte * (0.05 + 2.2 * v), claro * (0.06 + 2.2 * v), punta * punta * 0.85) * mix(0.62, 1.32, clamp((suyo.g - 0.80) / 0.20, 0.0, 1.0)), pelo);
	}
	float lomo = step(0.0005, UV.y) * step(UV.y, 0.3521) * (1.0 - pelo);
	ALBEDO = mix(color * 1.10, color, pelo) * mix(vec3(1.0), vec3(0.78, 0.70, 0.55), lomo * clamp(chico * 0.5, 0.0, 1.0));      // de lejos las juntas se pierden: que el oro no se lave
	NORMAL_MAP = texture(suyo_normal, UV).rgb;
	if (pelo > 0.5 && !FRONT_FACING) {                               // un mechón se alumbra igual de los dos lados: la placa lo daba vuelta y la mitad salía negra
		NORMAL = -NORMAL;
	}
	NORMAL_MAP_DEPTH = mix(fuerza_normal, 0.75, pelo);
	ROUGHNESS = orm.g;
	METALLIC = orm.b;
	SPECULAR = mix(0.45, 0.30, pelo);
	AO = max(orm.r * mix(0.35, 1.0, suyo.r), 0.12);
	AO_LIGHT_AFFECT = 0.55;
	BACKLIGHT = suyo.g < 0.5 ? debajo * suyo.g * (0.35 + 0.65 * luz) : color * (suyo.g - 0.5) * 1.6;
	float canto = 1.0 - abs(dot(normalize(NORMAL), VIEW));
	vec3 fuego = vec3(0.0);
	if (enciende.x > 0.01 && enciende.y < 0.001) {
		float s = del_cuello(UV), va = (1.0 - enciende.x) * 2.6;
		if (s >= 0.0) {                                           // por las juntas de las escamas, y corre hacia la boca
			fuego = luz_propia * (1.0 - smoothstep(0.35, 0.80, orm.r)) * exp(-pow((s - va) / 0.55, 2.0)) * smoothstep(0.0, 0.35, enciende.x) * 5.0;
		}
		fuego += luz_propia * enciende.x * (0.02 + 0.20 * canto * canto * canto) * (1.0 - 0.8 * pelo);
	}
	vec3 agua = mix(vec3(0.30, 0.95, 0.72), vec3(1.0, 0.92, 0.62), quema);      // se va en agua y luz, como en 1997
	vec3 aura = vec3(1.0, 0.84, 0.46) * color * (0.02 + 0.22 * canto * canto * canto) * (1.0 - pelo) * (1.0 - solo);      // un resto de luz de oro, sobre todo en el filo
	EMISSION = aura + color * solo * brillo * (1.0 + 1.8 * enciende.x) + fuego + agua * quema * quema * (0.25 + 0.6 * luz) + agua * enciende.y * canto * canto * canto * 0.35;
#ifdef BORDE_FINO
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = 0.40;
	ALPHA_ANTIALIASING_EDGE = 0.10;
	ALPHA_TEXTURE_COORDINATE = en;
#else
	if (c.a < 0.40) {
		discard;
	}
#endif
}
