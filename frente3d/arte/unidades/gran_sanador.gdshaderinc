// El material del Gran Sanador (arte/unidades/gran_sanador.py): el de los otros dioses sabios (sabios.gdshaderinc) y, además, las vetas de la piel y los ojos, que se
// encienden desde las manos hacia el pecho cuando cura; las plumas, que dejan pasar la luz; y el esmalte de los brazales, que se tiñe sin manchar el oro.
// propio: el color; el alfa, en las plumas, lo recortado, y en lo demás, de 1 a 0,5, cuánto se enciende. suyo_orm: oclusión, rugosidad y metal.
// CUSTOM2, por vértice: oclusión, cuánta luz deja pasar (de 0,7 para arriba, pluma), cuánto flamea y qué es (0 común, 0,35 brilla solo, 1 se tiñe del reino).
// El primer hueso (aaa_luz) no mueve nada: su lugar dice cuánto se enciende el poder (x) y cuánto se deshizo (y). GPL-3.0-or-later. Parte de 7k-moderno.
#include "../normandos/huesos.gdshaderinc"
#include "../../sombreadores/dios_contra_la_camara.gdshaderinc"

uniform sampler2D propio : source_color, FILTRO, repeat_disable;
uniform sampler2D suyo_normal : hint_normal, FILTRO, repeat_disable;
uniform sampler2D suyo_orm : hint_default_white, FILTRO, repeat_disable;
uniform float fuerza_normal : hint_range(0.0, 2.0) = 1.0;
uniform float brillo = 3.0;                                     // lo que da luz propia
uniform vec3 luz_propia : source_color = vec3(1.0, 0.72, 0.30); // el color de su poder: con él se enciende y en él se deshace
uniform vec3 debajo : source_color = vec3(0.85, 0.30, 0.18);    // de qué color es la luz que atraviesa la carne
uniform float tibio : hint_range(0.0, 1.5) = 1.0;
uniform vec3 aire : source_color = vec3(0.80, 0.775, 0.75); // a la sombra, la luz que le llega: la del cielo es azul, y la plata y la pluma se iban al celeste
uniform float sube = 0.35;                                      // cuánto se va para arriba lo que se deshace

varying flat vec3 reino;
varying flat vec2 enciende;
varying vec4 suyo;
varying vec3 en_reposo;
varying float de_mano;                                          // 1 en las palmas, 0 lejos
uniform vec3 palma = vec3(1.37, -0.05, 0.86);                   // en la pose de modelado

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
	se_deja_ver = dios_se_deja_ver(MODEL_MATRIX, CAMERA_POSITION_WORLD);
	mat4 m = piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM);
	enciende = hueso_mezclado(0.0, INSTANCE_CUSTOM)[3].xy;
	en_reposo = VERTEX;
	de_mano = length(vec3(abs(VERTEX.x), VERTEX.yz) - palma);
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
	if (contra_la_camara(FRAGCOORD.xy)) { discard; }
	vec4 c = texture(propio, UV, -0.5);
	float quema = 0.0;
	if (enciende.y > 0.001) {
		// de abajo para arriba, y de a hilachas finas: lo último que queda es la cara
		float g = nube3(en_reposo * vec3(9.0, 5.0, 9.0)) * 0.40 + nube3(en_reposo * vec3(60.0, 26.0, 60.0)) * 0.25 + nube3(en_reposo * vec3(170.0, 90.0, 170.0)) * 0.35;
		g = clamp((g - 0.2) / 0.6 * 0.55 + 0.45 * smoothstep(-1.0, 1.9, en_reposo.y), 0.0, 0.999);
		if (g < enciende.y) {
			discard;
		}
		quema = smoothstep(0.09, 0.0, g - enciende.y);
	}
	vec3 orm = texture(suyo_orm, UV).rgb, color = c.rgb;
	float luz = dot(color, vec3(0.3, 0.59, 0.11));
	float pluma = step(0.7, suyo.g), veta = clamp(2.0 - 2.0 * c.a, 0.0, 1.0) * (1.0 - pluma);
	float del_reino = clamp(suyo.a * 2.0 - 1.0, 0.0, 1.0) * (1.0 - smoothstep(0.30, 0.55, orm.b));      // lo bordado y lo engastado en oro queda de oro
	// como en las telas de los edificios: el amarillo, que es muy claro, va más oscuro
	vec3 tinte = mix(mix(reino, vec3(dot(reino, vec3(0.3, 0.59, 0.11))), 0.10), reino * 0.75, smoothstep(0.42, 0.56, dot(reino, vec3(0.3, 0.59, 0.11))));
	color = mix(color, tinte * (0.12 + 2.1 * luz), del_reino);
	float solo = smoothstep(0.15, 0.30, suyo.a) * step(suyo.a, 0.5);
	float es_carne = (1.0 - smoothstep(0.30, 0.45, suyo.g)) * step(0.15, suyo.g) * step(suyo.a, 0.2);
	// los músculos se leen por sus huecos: lo hondo, más oscuro y pardo, también al sol
	float hondo = es_carne * (1.0 - smoothstep(0.35, 0.95, orm.r));
	color *= mix(vec3(1.0), vec3(0.46, 0.40, 0.39), hondo * 0.45);
	ALBEDO = color * mix(vec3(1.0), es_carne > 0.5 ? vec3(0.80, 0.75, 0.69) : vec3(1.0, 0.95, 0.875), max(es_carne, pluma) * tibio);
	float propio_aire = max(es_carne, pluma);
	IRRADIANCE = vec4(aire, 0.72 * propio_aire);
	float oro = smoothstep(0.4, 0.7, orm.b) * (1.0 - propio_aire);       // el oro devolvía un cielo pálido y parecía yeso pintado
	RADIANCE = vec4(mix(aire * 0.9, vec3(0.30, 0.23, 0.15), oro), max(0.55 * propio_aire, 0.55 * oro));
	NORMAL_MAP = texture(suyo_normal, UV).rgb;
	NORMAL_MAP_DEPTH = fuerza_normal;
	ROUGHNESS = orm.g;
	METALLIC = orm.b * (1.0 - 0.35 * es_carne);
	SPECULAR = mix(0.42, 0.25, pluma);
	float hueco = orm.r * mix(0.30, 1.0, suyo.r);
	AO = max(hueco, 0.14);
	AO_LIGHT_AFFECT = 0.5;
	// la luz que atraviesa: en la carne, apenas y rojiza; en la pluma, tibia, y menos donde se enciman
	BACKLIGHT = pluma > 0.5 ? color * vec3(1.0, 0.90, 0.74) * 0.85 * smoothstep(0.1, 0.9, suyo.r) : (suyo.g < 0.5 ? debajo * suyo.g * (0.35 + 0.65 * luz) : color * (suyo.g - 0.5) * 1.4);
	float canto = 1.0 - abs(dot(normalize(NORMAL), VIEW));
	canto *= canto * canto;
	// la luz le corre por las vetas, de las palmas al pecho
	float llega = smoothstep(0.0, 0.5, enciende.x * 2.3 - de_mano) + 0.5 * exp(-de_mano * de_mano * 6.0) * smoothstep(0.0, 0.12, enciende.x);
	float pulso = 0.8 + 0.2 * sin(TIME * 7.0 - de_mano * 9.0);
	float carne = 1.0 - smoothstep(0.45, 0.6, suyo.g) - del_reino;
	EMISSION = color * solo * brillo * (1.0 + 1.5 * enciende.x) + luz_propia * (
			veta * llega * pulso * (0.55 + 0.9 * enciende.x) * step(suyo.a, 0.2)
			+ veta * solo * (0.10 + 0.55 * luz + 2.2 * enciende.x)
			+ max(carne, 0.0) * enciende.x * exp(-de_mano * de_mano * 9.0) * (0.10 + 0.55 * canto)
			+ max(enciende.x - 0.15, 0.0) * canto * mix(0.18, 0.34, pluma) * hueco
			+ quema * 1.8);
#ifdef BORDE_FINO
	ALPHA = mix(1.0, c.a, pluma);
	ALPHA_SCISSOR_THRESHOLD = 0.42;
	ALPHA_ANTIALIASING_EDGE = 0.05;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(propio, 0));
#else
	if (pluma > 0.5 && c.a < 0.42) {
		discard;
	}
#endif
}
