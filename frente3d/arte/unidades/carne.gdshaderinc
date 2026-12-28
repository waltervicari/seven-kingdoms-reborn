// El genio y uNkulunkulu: piel, tela, pelo, cuero y metal en un solo mapa propio, en multitud y con esqueleto. Los hace arte/unidades/encarnado.py.
// CUSTOM0 y CUSTOM1 = huesos y pesos; COLOR = el reino. atlas_color: el alfa es 0,5 en lo común; de ahí a 1 se tiñe del reino, y de ahí a 0 brilla solo.
// atlas_orm: oclusión, rugosidad, y en el azul de 0 a 0,5 cuánto tiene de piel y de 0,5 a 1 cuánto de metal. El primer hueso (aaa_luz) no mueve nada: lo que se
// corre dice cuánto le brillan los ojos y las manos (x) y cuánto se deshizo en luz (y). GPL-3.0-or-later. Parte de 7k-moderno.
#include "../normandos/huesos.gdshaderinc"

uniform sampler2D atlas_color : source_color, FILTRO, repeat_disable;
uniform sampler2D atlas_normal : hint_normal, FILTRO, repeat_disable;
uniform sampler2D atlas_orm : hint_default_white, FILTRO, repeat_disable;
uniform sampler2D propio : source_color, filter_linear_mipmap, repeat_disable;      // el mismo que atlas_color: lo pide ./sk probar unidades
uniform vec3 mete = vec3(0.17, 0.10, 0.08);         // la luz que se mete por debajo de la piel y ablanda el borde de la sombra
uniform vec3 brillo = vec3(1.4);                    // cuánto brilla, de su color, lo que brilla solo
uniform vec3 se_va : source_color = vec3(1.0, 1.0, 0.8);        // y en qué luz se deshace

const vec3 PESO_LUZ = vec3(0.3, 0.59, 0.11);
varying flat vec3 reino;
varying flat vec2 luz;
varying float de_piel;

void vertex() {
	mat4 m = piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM);
	VERTEX = (m * vec4(VERTEX, 1.0)).xyz;
	NORMAL = normalize(mat3(m) * NORMAL);
	TANGENT = normalize(mat3(m) * TANGENT);
	BINORMAL = normalize(mat3(m) * BINORMAL);
	reino = COLOR.rgb;
	luz = hueso_mezclado(0.0, INSTANCE_CUSTOM)[3].xy;
}

void fragment() {
	vec4 c = texture(atlas_color, UV, -0.5);
	vec3 orm = texture(atlas_orm, UV).rgb;
	float claro = dot(c.rgb, PESO_LUZ);
	// como en tintes.gdshaderinc: el amarillo es el difícil, y va más oscuro
	vec3 de_tela = mix(mix(reino, vec3(dot(reino, PESO_LUZ)), 0.10), reino * 0.72, smoothstep(0.42, 0.56, dot(reino, PESO_LUZ)));
	vec3 base = mix(c.rgb, de_tela * (0.10 + 1.30 * claro), clamp(2.0 * c.a - 1.0, 0.0, 1.0));
	de_piel = clamp(orm.b * 2.0, 0.0, 1.0) * step(orm.b, 0.56);
	METALLIC = smoothstep(0.56, 0.95, orm.b);
	ALBEDO = mix(base, se_va, luz.y) * mix(mix(vec3(1.0), vec3(0.74, 0.66, 0.58), de_piel), vec3(1.0), smoothstep(0.0, 0.9, orm.r));
	EMISSION = c.rgb * brillo * clamp(1.0 - 2.0 * c.a, 0.0, 1.0) * (0.9 + 5.0 * luz.x) + se_va * luz.y * 0.9;
	NORMAL_MAP = texture(atlas_normal, UV).rgb;
	ROUGHNESS = orm.g;
	AO = orm.r;
	AO_LIGHT_AFFECT = 0.35;
}

void light() {
	float nl = dot(NORMAL, LIGHT);
	vec3 w = mete * de_piel;
	DIFFUSE_LIGHT += clamp((vec3(nl) + w) / (1.0 + w), 0.0, 1.0) * ATTENUATION * LIGHT_COLOR / PI;
	if (nl > 0.0) {
		vec3 h = normalize(VIEW + LIGHT);
		float nh = clamp(dot(NORMAL, h), 0.0, 1.0), nv = max(dot(NORMAL, VIEW), 0.05), lh = clamp(dot(LIGHT, h), 0.0, 1.0);
		float a = max(ROUGHNESS * ROUGHNESS, 0.01), a2 = a * a, d = nh * nh * (a2 - 1.0) + 1.0;
		vec3 f0 = mix(vec3(0.032), ALBEDO, METALLIC);
		SPECULAR_LIGHT += a2 / (PI * d * d) * (0.25 / mix(nl * nv, 0.5 * (nl + nv), a)) * (f0 + (1.0 - f0) * pow(1.0 - lh, 5.0)) * nl * ATTENUATION * LIGHT_COLOR * SPECULAR_AMOUNT;
	}
}
