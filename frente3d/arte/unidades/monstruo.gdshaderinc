// Los esculpidos (arte/unidades/escultura.py): un solo mapa, propio, con todo el detalle: color (y en el alfa, lo que NO brilla), relieve, y oclusión, rugosidad
// y metal. En multitud y con esqueleto, como unidad.gdshaderinc: CUSTOM0 y CUSTOM1 = huesos y pesos. GPL-3.0-or-later. Parte de 7k-moderno.
#include "../normandos/huesos.gdshaderinc"
#ifdef PUDRE
#include "../restos/pudrir.gdshaderinc"
#endif

uniform sampler2D propio : source_color, FILTRO, repeat_disable;
uniform sampler2D suyo_normal : hint_normal, FILTRO, repeat_disable;
uniform sampler2D suyo_orm : hint_default_white, FILTRO, repeat_disable;
uniform float brillo = 5.0;                                     // cuánta luz dan los ojos
uniform float fuerza_normal : hint_range(0.0, 2.0) = 1.0;
uniform float piso_oclusion : hint_range(0.0, 1.0) = 0.15;
uniform vec3 carne = vec3(0.0);                                 // cuánta luz se mete por debajo de la piel: hueso y piedra, nada

void vertex() {
#ifdef PUDRE
	vec3 antes = VERTEX;
#endif
	mat4 m = piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM);
	VERTEX = (m * vec4(VERTEX, 1.0)).xyz;
	NORMAL = normalize(mat3(m) * NORMAL);
	TANGENT = normalize(mat3(m) * TANGENT);
	BINORMAL = normalize(mat3(m) * BINORMAL);
#ifdef PUDRE
	PUDRIR_VERTICE(antes, COLOR.a)
#endif
	COLOR.rgb = vec3(mix(0.90, 1.08, fract(COLOR.a * 5.0)));    // no hay dos iguales
}

void fragment() {
	vec4 c = texture(propio, UV, -0.5);
	vec3 orm = texture(suyo_orm, UV).rgb;
	ALBEDO = c.rgb * COLOR.rgb;
	NORMAL_MAP = texture(suyo_normal, UV).rgb;
	NORMAL_MAP_DEPTH = fuerza_normal;
	ROUGHNESS = orm.g;
	METALLIC = orm.b;
	SPECULAR = 0.35;
	AO = max(orm.r, piso_oclusion);
	AO_LIGHT_AFFECT = 0.55;
	BACKLIGHT = carne;
	EMISSION = c.rgb * (1.0 - c.a) * brillo;
#ifdef PUDRE
	PUDRIR
	EMISSION *= smoothstep(0.10, 0.0, r_va);
	BACKLIGHT *= smoothstep(0.25, 0.05, r_va);
#endif
}
