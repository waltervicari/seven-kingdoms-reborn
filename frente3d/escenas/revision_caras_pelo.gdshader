// La luz del pelo del juego (arte/personas/persona_pelo.gdshaderinc), sin esqueleto y con el color ya en la textura. 7k-moderno. GPL-3.0-or-later.
shader_type spatial;
render_mode cull_disabled, alpha_to_coverage;

uniform sampler2D tex_color : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float corte = 0.45;

varying vec3 hebra;

void fragment() {
	vec4 t = texture(tex_color, UV);
	ALBEDO = t.rgb;
	NORMAL_MAP = texture(tex_normal, UV).rgb;
	NORMAL_MAP_DEPTH = 0.7;
	if (!FRONT_FACING) {                        // las dos caras de un mechón se iluminan como la de afuera
		NORMAL = -NORMAL;
	}
	hebra = normalize(BINORMAL);
	ROUGHNESS = 0.55;
	SPECULAR = 0.3;
	ALPHA = t.a;
	ALPHA_SCISSOR_THRESHOLD = corte;
	ALPHA_ANTIALIASING_EDGE = 0.05;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(tex_color, 0));
}

float lustre(vec3 t, vec3 h, float fino) {
	float th = dot(t, h);
	return smoothstep(-1.0, 0.0, th) * pow(sqrt(max(1.0 - th * th, 0.0)), fino);
}

void light() {
	float nl = dot(NORMAL, LIGHT);
	DIFFUSE_LIGHT += clamp((nl + 0.35) / 1.82, 0.0, 1.0) * ATTENUATION * LIGHT_COLOR / PI;
	vec3 h = normalize(LIGHT + VIEW);
	vec3 b = lustre(normalize(hebra + NORMAL * 0.10), h, 60.0) * vec3(0.012) + lustre(normalize(hebra - NORMAL * 0.12), h, 14.0) * ALBEDO * 0.45;
	SPECULAR_LIGHT += b * clamp(nl * 1.6 + 0.25, 0.0, 1.0) * ATTENUATION * LIGHT_COLOR / PI * SPECULAR_AMOUNT * 3.0;
}
