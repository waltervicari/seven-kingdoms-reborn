// El material de armas, barcos, caravana, monstruos y dioses: el de los edificios (atlas PBR, mapa propio y datos por vértice; ver edificio.gdshader), en
// multitud y con esqueleto. CUSTOM0 y CUSTOM1 = huesos y pesos; CUSTOM2 = tono, oclusión y pintura del vértice; COLOR = el reino y el tono de cada uno.
// Lo que en el modelo lleva una franja suya (taller_unidad.py, franjas=) viene con la V corrida: ésa se lee del segundo atlas. GPL-3.0-or-later. Parte de 7k-moderno.
#include "../normandos/huesos.gdshaderinc"
#ifdef PUDRE
#include "../restos/pudrir.gdshaderinc"
#endif
#include "../normandos/tintes.gdshaderinc"

uniform sampler2D atlas_color : source_color, FILTRO, repeat_enable;
uniform sampler2D atlas_normal : hint_normal, FILTRO, repeat_enable;
uniform sampler2D atlas_orm : hint_default_white, FILTRO, repeat_enable;
uniform sampler2D suyo_color : source_color, FILTRO, repeat_enable;
uniform sampler2D suyo_normal : hint_normal, FILTRO, repeat_enable;
uniform sampler2D suyo_orm : hint_default_white, FILTRO, repeat_enable;
uniform sampler2D propio : source_color, filter_linear_mipmap, repeat_disable;
uniform float grano : hint_range(0.0, 1.0) = 0.65;              // cuánto se mete la mugre del mapa propio en los huecos del relieve
uniform float fuerza_normal : hint_range(0.0, 2.0) = 1.0;
uniform float piso_oclusion : hint_range(0.0, 1.0) = 0.22;

varying flat vec3 reino;
varying vec4 del_vertice;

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
	reino = COLOR.rgb;
	del_vertice = CUSTOM2;
}

void fragment() {
	vec4 c;
	vec3 orm, n;
	if (UV.y < -4.0) {
		c = texture(suyo_color, UV, -0.5);
		orm = texture(suyo_orm, UV).rgb;
		n = texture(suyo_normal, UV).rgb;
	} else {
		c = texture(atlas_color, UV, -0.5);
		orm = texture(atlas_orm, UV).rgb;
		n = texture(atlas_normal, UV).rgb;
	}
	vec4 p = texture(propio, UV2);
	vec3 mugre = p.rgb * 2.0;
	mugre *= mix(vec3(1.0), min(mugre, vec3(1.0)), grano * clamp((1.0 - orm.r) * 2.2, 0.0, 1.0));
	ALBEDO = pintar(c, del_vertice, reino) * mugre;
	NORMAL_MAP = n;
	NORMAL_MAP_DEPTH = fuerza_normal;
	ROUGHNESS = orm.g;
	METALLIC = orm.b;
	SPECULAR = 0.35;
	AO = max(orm.r * oclusion_del_vertice(del_vertice) * p.a, piso_oclusion);
	AO_LIGHT_AFFECT = 0.5;
#ifdef PUDRE
	PUDRIR
#endif
}
