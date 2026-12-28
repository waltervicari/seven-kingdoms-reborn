// El material de los dioses sabios (arte/unidades/taller_sabios.py): escamas, piel, plumas, crin, seda y oro en un solo mapa propio.
// propio: el color y, en el alfa, lo que está recortado (la punta de una pluma, el borde de la crin). suyo_orm: oclusión, rugosidad y metal.
// CUSTOM2, por vértice: oclusión, cuánta luz deja pasar (hasta 0,5, carne; de ahí para arriba, pluma, pelo o seda, de su color), cuánto flamea y qué es (0 común, 0,35 brilla solo, 1 se tiñe del reino).
// El primer hueso (aaa_luz) no mueve nada: su lugar dice cuánto se enciende el poder (x) y cuánto se deshizo el dios (y). GPL-3.0-or-later. Parte de 7k-moderno.
#include "../normandos/huesos.gdshaderinc"

uniform sampler2D propio : source_color, FILTRO, repeat_disable;
uniform sampler2D suyo_normal : hint_normal, FILTRO, repeat_disable;
uniform sampler2D suyo_orm : hint_default_white, FILTRO, repeat_disable;
uniform float fuerza_normal : hint_range(0.0, 2.0) = 1.0;
uniform float brillo = 3.0;                                     // lo que da luz propia
uniform vec3 luz_propia : source_color = vec3(1.0, 0.72, 0.30); // el color de su poder: con él se enciende y en él se deshace
uniform vec3 debajo : source_color = vec3(0.85, 0.30, 0.18);    // de qué color es la luz que atraviesa la carne
uniform float sube = 0.35;                                      // cuánto se va para arriba lo que se deshace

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

void vertex() {
	mat4 m = piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM);
	enciende = hueso_mezclado(0.0, INSTANCE_CUSTOM)[3].xy;
	en_reposo = VERTEX;
	suyo = CUSTOM2;
	float viento = TIME * 2.6 + COLOR.a * 40.0 - dot(VERTEX, vec3(1.7, 0.9, 2.6));
	vec3 flamea = vec3(sin(viento), sin(viento * 1.31 + 1.0), cos(viento * 0.83)) * 0.075 * CUSTOM2.b * CUSTOM2.b;
	VERTEX = (m * vec4(VERTEX, 1.0)).xyz + flamea;
	VERTEX.y += sube * enciende.y * enciende.y;
	NORMAL = normalize(mat3(m) * NORMAL);
	TANGENT = normalize(mat3(m) * TANGENT);
	BINORMAL = normalize(mat3(m) * BINORMAL);
	reino = COLOR.rgb;
}

void fragment() {
	vec4 c = texture(propio, UV, -0.5);
	float quema = 0.0;
	if (enciende.y > 0.001) {
		float g = nube3(en_reposo * 9.0) * 0.6 + nube3(en_reposo * 31.0) * 0.4;
		g = clamp((g - 0.2) / 0.6, 0.0, 0.999);
		if (g < enciende.y) {
			discard;
		}
		quema = smoothstep(0.20, 0.0, g - enciende.y);
	}
	vec3 orm = texture(suyo_orm, UV).rgb, color = c.rgb;
	float luz = dot(color, vec3(0.3, 0.59, 0.11));
	float del_reino = clamp(suyo.a * 2.0 - 1.0, 0.0, 1.0);
	// como en las telas de los edificios: el amarillo, que es muy claro, va más oscuro
	vec3 tinte = mix(mix(reino, vec3(dot(reino, vec3(0.3, 0.59, 0.11))), 0.10), reino * 0.75, smoothstep(0.42, 0.56, dot(reino, vec3(0.3, 0.59, 0.11))));
	color = mix(color, tinte * (0.12 + 2.1 * luz), del_reino);
	float solo = smoothstep(0.15, 0.30, suyo.a) * (1.0 - del_reino) * step(suyo.a, 0.5);
	ALBEDO = color;
	NORMAL_MAP = texture(suyo_normal, UV).rgb;
	NORMAL_MAP_DEPTH = fuerza_normal;
	ROUGHNESS = orm.g;
	METALLIC = orm.b;
	SPECULAR = 0.38;
	AO = max(orm.r * mix(0.35, 1.0, suyo.r), 0.16);
	AO_LIGHT_AFFECT = 0.45;
	BACKLIGHT = suyo.g < 0.5 ? debajo * suyo.g * (0.35 + 0.65 * luz) : color * (suyo.g - 0.5) * 1.4;
	float canto = 1.0 - abs(dot(normalize(NORMAL), VIEW));
	EMISSION = color * solo * brillo * (1.0 + 1.5 * enciende.x) + luz_propia * (enciende.x * (0.04 + 0.38 * canto * canto * canto) * (1.0 - 0.8 * del_reino) + quema * 1.8);
#ifdef BORDE_FINO
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = 0.42;
	ALPHA_ANTIALIASING_EDGE = 0.05;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(propio, 0));
#else
	if (c.a < 0.42) {
		discard;
	}
#endif
}
