// Igual que edificio.gdshader, pero la tela ondea: el modelo nace en el asta y crece hacia +X. No lee el mapa propio.
// GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;
#include "tintes.gdshaderinc"

uniform sampler2D atlas_color : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D atlas_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D atlas_orm : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float fuerza_normal : hint_range(0.0, 2.0) = 1.0;
instance uniform vec3 reino : source_color = vec3(0.64, 0.02, 0.02);

uniform float velocidad = 5.0;
uniform float amplitud = 0.075;
instance uniform vec2 reloj_propio = vec2(0.0);      // al caerse su edificio lleva su reloj, que se para en pausa: la hora, y cuánto manda (0, el de siempre)

void vertex() {
	float fase = MODEL_MATRIX[3].x * 1.7 + MODEL_MATRIX[3].z * 2.3;
	float k = smoothstep(0.0, 0.5, VERTEX.x);
	float a = VERTEX.x * 11.0 + fase + VERTEX.y * 2.0;
	float b = VERTEX.x * 5.0 + fase;
	vec4 onda = vec4(sin(a - TIME * velocidad), cos(a - TIME * velocidad), sin(b - TIME * velocidad * 0.6), cos(b - TIME * velocidad * 0.6));
	if (reloj_propio.y > 0.0) {
		float t = reloj_propio.x * velocidad;
		onda = mix(onda, vec4(sin(a - t), cos(a - t), sin(b - t * 0.6), cos(b - t * 0.6)), reloj_propio.y);
	}
	VERTEX.z += k * (onda.x * amplitud * 0.55 + onda.z * amplitud);
	VERTEX.y += k * (onda.w * amplitud * 0.35 - VERTEX.x * 0.10);
	float pend = k * (onda.y * amplitud * 0.55 * 11.0 + onda.w * amplitud * 5.0);
	NORMAL = normalize(vec3(-pend * sign(NORMAL.z), NORMAL.y, NORMAL.z));
	NORMAL.x *= 1.0;
}

void fragment() {
	vec4 c = texture(atlas_color, UV);
	vec3 orm = texture(atlas_orm, UV).rgb;
	ALBEDO = pintar(c, COLOR, reino);
	NORMAL_MAP = texture(atlas_normal, UV).rgb;
	NORMAL_MAP_DEPTH = fuerza_normal;
	ROUGHNESS = orm.g;
	METALLIC = orm.b;
	SPECULAR = 0.35;
	AO = orm.r * oclusion_del_vertice(COLOR);
	AO_LIGHT_AFFECT = 0.5;
}
