// El material del Dominamentes (arte/unidades/dominamentes.py). Sale de sabios.gdshaderinc: las mismas texturas y los mismos datos por vértice, y además la seda, que ondea con
// ondas que corren a lo largo y con su brillo de raso, el oro bordado, que no se tiñe, la piel, los ojos encendidos, las venas de luz del brazo cuando usa su poder, y la
// despedida en hilos, como las rayas del dibujo de 1997.
// propio: color y recorte. suyo_orm: oclusión, rugosidad y metal. CUSTOM2, por vértice: oclusión, cuánta luz deja pasar (hasta 0,5, carne; de ahí para arriba, seda),
// cuánto flamea y qué es (0 común, 0,35 brilla solo, 1 se tiñe del reino). El hueso aaa_luz dice cuánto se enciende (x) y cuánto se deshizo (y).
// GPL-3.0-or-later. Parte de 7k-moderno.
#include "../normandos/huesos.gdshaderinc"
#include "../../sombreadores/dios_contra_la_camara.gdshaderinc"

uniform sampler2D propio : source_color, FILTRO, repeat_disable;
uniform sampler2D suyo_normal : hint_normal, FILTRO, repeat_disable;
uniform sampler2D suyo_orm : hint_default_white, FILTRO, repeat_disable;
uniform float fuerza_normal : hint_range(0.0, 2.0) = 1.15;
uniform vec3 luz_propia : source_color = vec3(0.62, 0.2, 1.0);
uniform vec3 debajo : source_color = vec3(0.72, 0.30, 0.52);    // la luz que atraviesa la carne
uniform float sube = 0.7;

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

// Las ondas de la seda: dos que corren hacia la punta y una cruzada. x: cuánto se corre; y: cuánto cambia a lo largo
vec2 ondea(vec2 uv, float azar) {
	float t = TIME, l = uv.x * 26.0, a = uv.y * 40.0;
	float f1 = l * 1.55 - t * 5.2 + azar + a * 0.35, f2 = l * 3.7 - t * 8.3 + azar * 2.0 - a * 0.8, f3 = l * 0.7 + a * 1.3 - t * 3.1;
	return vec2(sin(f1) + 0.42 * sin(f2) + 0.5 * sin(f3), 1.55 * cos(f1) + 1.55 * cos(f2) + 0.35 * cos(f3));
}

void vertex() {
	se_deja_ver = dios_se_deja_ver(MODEL_MATRIX, CAMERA_POSITION_WORLD);
	mat4 m = piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM);
	enciende = hueso_mezclado(0.0, INSTANCE_CUSTOM)[3].xy;
	en_reposo = VERTEX;
	suyo = CUSTOM2;
	vec3 n = NORMAL, p = VERTEX;
	if (CUSTOM2.b > 0.004) {
		vec2 o = ondea(UV, COLOR.a * 40.0) * CUSTOM2.b;
		p += n * o.x * 0.042;
		n = normalize(n - TANGENT * o.y * 0.17);
	}
	VERTEX = (m * vec4(p, 1.0)).xyz;
	VERTEX.y += sube * enciende.y * enciende.y;
	NORMAL = normalize(mat3(m) * n);
	TANGENT = normalize(mat3(m) * TANGENT);
	BINORMAL = normalize(mat3(m) * BINORMAL);
	reino = COLOR.rgb;
}

void fragment() {
	if (contra_la_camara(FRAGCOORD.xy)) { discard; }
	vec4 c = texture(propio, UV, -0.6);
	float quema = 0.0;
	if (enciende.y > 0.001) {                                   // se va en hilos parados, de los pies a la cabeza
		float hilo = nube3(vec3(en_reposo.x * 46.0, en_reposo.y * 1.5, en_reposo.z * 46.0)) * 0.55 + nube3(vec3(en_reposo.xz * 11.0, en_reposo.y * 1.1)) * 0.25 + 0.20 * clamp((en_reposo.y + 1.3) / 3.2, 0.0, 1.0);
		hilo = clamp((hilo - 0.16) / 0.68, 0.0, 0.999);
		if (hilo < enciende.y) {
			discard;
		}
		quema = smoothstep(0.11, 0.0, hilo - enciende.y);
	}
	vec3 orm = texture(suyo_orm, UV).rgb, color = c.rgb;
	float luz = dot(color, vec3(0.3, 0.59, 0.11));
	float es_seda = clamp(suyo.a * 2.0 - 1.0, 0.0, 1.0);
	float del_reino = es_seda * smoothstep(0.55, 0.25, orm.b);
	// como en las telas de los edificios: el amarillo, que es muy claro, va más oscuro
	vec3 tinte = mix(mix(reino, vec3(dot(reino, vec3(0.3, 0.59, 0.11))), 0.06), reino * 0.75, smoothstep(0.42, 0.56, dot(reino, vec3(0.3, 0.59, 0.11))));
	color = mix(color, tinte * (0.06 + 2.6 * luz), del_reino);
	float solo = smoothstep(0.15, 0.30, suyo.a) * step(suyo.a, 0.5);
	float carne = step(0.18, suyo.g) * step(suyo.g, 0.5) * step(orm.b, 0.3);
	ALBEDO = color;
	NORMAL_MAP = texture(suyo_normal, UV).rgb;
	NORMAL_MAP_DEPTH = fuerza_normal;
	ROUGHNESS = orm.g;
	METALLIC = orm.b;
	SPECULAR = mix(0.42, 0.36, del_reino);
	AO = max(orm.r * mix(0.35, 1.0, suyo.r), 0.10);
	AO_LIGHT_AFFECT = 0.55;
	BACKLIGHT = suyo.g < 0.5 ? debajo * suyo.g * (0.35 + 0.65 * luz) : color * (suyo.g - 0.5) * 2.8;
	float canto = 1.0 - abs(dot(normalize(NORMAL), VIEW));
	// el raso tiene su propio canto claro, y la piel un filo violeta que la despega del fondo
	vec3 da = tinte * del_reino * pow(canto, 2.5) * 0.16 + luz_propia * carne * pow(canto, 4.0) * 0.10;
	da += c.rgb * c.rgb * solo * (2.6 + 3.0 * enciende.x + 0.5 * sin(TIME * 2.3));
	// lo que junta en la palma alumbra los dedos por delante y por detrás: si no, las uñas quedaban como puntos negros contra la luz. El lugar, metadata/lugares del .tres
	da += mix(luz_propia, vec3(1.0, 0.75, 1.0), 0.45) * (1.0 - es_seda) * smoothstep(0.34, 0.06, distance(en_reposo, vec3(0.712, 1.298, 0.596))) * (0.10 + 0.85 * enciende.x);
	if (enciende.x > 0.01) {                                    // lo que junta en la mano le sube por las venas
		float vena = 1.0 - abs(nube3(en_reposo * 9.0 + vec3(0.0, -TIME * 0.6, 0.0)) * 2.0 - 1.0);
		vena = smoothstep(0.86, 0.99, vena) * smoothstep(0.30, 0.75, en_reposo.x) * carne;
		da += luz_propia * enciende.x * (vena * 2.6 + 0.28 * canto * canto * canto * (1.0 - 0.7 * es_seda));
	}
	EMISSION = da + mix(luz_propia, vec3(1.0, 0.60, 1.0), quema * 0.35) * quema * quema * 1.5;
#ifdef BORDE_FINO
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = 0.42;
	ALPHA_ANTIALIASING_EDGE = 0.05;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(propio, 0));
#endif
}
