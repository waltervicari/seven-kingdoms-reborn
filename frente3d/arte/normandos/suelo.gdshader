// Suelo pisado del pueblo y del fuerte: tierra que se mezcla con el terreno de abajo según una máscara.
// mascara: R = tierra, G = oclusión de los edificios, B = paja caída.
// GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back, diffuse_burley, specular_schlick_ggx, shadows_disabled;

uniform sampler2D mascara : hint_default_white, filter_linear_mipmap, repeat_disable;
uniform sampler2D tierra_color : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tierra_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float repite = 2.4;
uniform vec3 tono = vec3(1.04, 1.24, 1.62);   // para igualar la tierra del terreno donde se apoya
instance uniform vec2 asentado = vec2(1.0);      // en obra: cuánto edificio hay (su sombra en el piso crece con él) y cuánto se pisó

void fragment() {
	vec3 m = texture(mascara, UV).rgb;
	m = vec3(m.r * asentado.y, mix(1.0, m.g, asentado.x), m.b * asentado.y);
	vec2 uv = UV * repite;
	vec4 c = texture(tierra_color, uv);
	float grande = texture(tierra_color, uv * 0.21 + 0.37).a;
	// el pasto asoma primero en los huecos altos: el borde nunca es una línea
	float t = smoothstep(0.24, 0.80, m.r + (c.a - 0.5) * 0.55 + (grande - 0.5) * 0.5) * smoothstep(0.0, 0.25, asentado.y);      // el ruido solo ya deja ver tierra: que llegue a nada
	vec3 base = c.rgb * tono * (0.72 + 0.56 * grande);
	base = mix(base, vec3(0.46, 0.33, 0.14) * (0.5 + c.a), m.b * 0.55 * smoothstep(0.35, 0.7, c.a * 0.6 + grande * 0.5));
	float oscuro = clamp((1.0 - m.g) * 0.75, 0.0, 0.8);
	ALBEDO = mix(vec3(0.07, 0.06, 0.03), base * mix(0.45, 1.0, m.g), t);
	ALPHA = 1.0 - (1.0 - t) * (1.0 - oscuro);
	NORMAL_MAP = texture(tierra_normal, uv).rgb;
	ROUGHNESS = 0.95;
	SPECULAR = 0.25;
	AO = m.g;
	AO_LIGHT_AFFECT = 0.3;
}
