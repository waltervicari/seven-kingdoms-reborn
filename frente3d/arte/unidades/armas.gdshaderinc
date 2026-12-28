// El material de las seis armas de guerra: es unidad.gdshaderinc, más lo que arde. Las franjas «fuego» y «brasa» de atlas_armas.py se reconocen por su lugar en el
// atlas: brillan solas, y las llamas se deshilachan en los bordes, a puntitos, para no necesitar transparencia. En ellas, el rojo de armas_orm es cuánto tapa cada
// punto. El humo es de tiros3d.gd. Todo lo demás tiene que quedar igual que en unidad.gdshaderinc: si se toca allá, se toca acá. GPL-3.0-or-later. Parte de 7k-moderno.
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

const vec4 ARDE = vec4(0.4375, 0.5625, 1.0, 0.875);      // dónde están las tres, en el atlas de las armas: de (u, v) a (u, v)
const float LLAMA = 0.75;                                 // hasta esta v, fuego; después, brasa

// Un punteado parejo que no se repite a la vista, de 0 a 1
float punteado(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }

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
	vec2 lugar = vec2(UV.x, UV.y + 10.0);
	if (UV.y < -4.0 && all(greaterThan(lugar, ARDE.xy)) && all(lessThan(lugar, ARDE.zw))) {
		vec3 color = texture(suyo_color, UV).rgb * del_vertice.rgb * 2.0;
		float tapa = texture(suyo_orm, UV).r;
		float de_frente = abs(dot(normalize(NORMAL), normalize(VIEW)));
		ROUGHNESS = 1.0;
		SPECULAR = 0.0;
		if (lugar.y < LLAMA) {
#ifdef PUDRE
			tapa *= smoothstep(0.10, 0.02, r_va);
#endif
			if (tapa * smoothstep(0.02, 0.62, de_frente) * 1.35 < 0.08 + 0.92 * punteado(FRAGCOORD.xy)) { discard; }
			ALBEDO = vec3(0.0);
			EMISSION = color * sqrt(color) * 1.9;
		} else {
			ALBEDO = color * 0.35;
			EMISSION = color * color * smoothstep(0.10, 0.45, color.r - color.b) * 2.0;
		}
	} else {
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
	}
#ifdef PUDRE
	PUDRIR
	EMISSION *= smoothstep(0.30, 0.02, r_va);      // las brasas se apagan
#endif
}
