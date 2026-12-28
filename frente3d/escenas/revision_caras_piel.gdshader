// La luz de la piel del juego (arte/personas/persona_piel.gdshaderinc), sin esqueleto: para que las caras se elijan como se van a ver en la partida.
// 7k-moderno. GPL-3.0-or-later.
shader_type spatial;
render_mode cull_back;

uniform sampler2D tex_color : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D tex_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D tex_rugosa : hint_default_white, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float aspero = 0.58;

void fragment() {
	ALBEDO = texture(tex_color, UV).rgb;
	NORMAL_MAP = texture(tex_normal, UV).rgb;
	ROUGHNESS = texture(tex_rugosa, UV).g * aspero;
	SPECULAR = 0.35;
}

void light() {
	float nl = dot(NORMAL, LIGHT);
	vec3 mete = vec3(0.17, 0.10, 0.08);
	vec3 dif = clamp((vec3(nl) + mete) / (1.0 + mete), 0.0, 1.0);
	DIFFUSE_LIGHT += dif * ATTENUATION * LIGHT_COLOR / PI;
	if (nl > 0.0) {
		vec3 h = normalize(VIEW + LIGHT);
		float nh = clamp(dot(NORMAL, h), 0.0, 1.0), nv = max(dot(NORMAL, VIEW), 0.05), lh = clamp(dot(LIGHT, h), 0.0, 1.0);
		float a = ROUGHNESS * ROUGHNESS, a2 = a * a;
		float d = nh * nh * (a2 - 1.0) + 1.0;
		float v = 0.25 / mix(nl * nv, 0.5 * (nl + nv), a);
		float f = 0.028 + 0.972 * pow(1.0 - lh, 5.0);
		SPECULAR_LIGHT += a2 / (PI * d * d) * v * f * nl * ATTENUATION * LIGHT_COLOR * SPECULAR_AMOUNT;
	}
}
