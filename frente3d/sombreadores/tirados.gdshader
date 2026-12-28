// El pergamino y el tesoro tirados en el mapa (arte/objetos/tirados.py): sus tres texturas, y la oclusión en el color del vértice. No llevan color de reino.
// GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform sampler2D color : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D normal : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D orm : hint_default_white, filter_linear_mipmap_anisotropic;      // de acá, rugosidad y metal

void fragment() {
	vec4 o = texture(orm, UV);
	float tapado = smoothstep(0.0, 0.55, COLOR.r);
	ALBEDO = texture(color, UV).rgb * mix(0.45, 1.0, tapado);
	AO = tapado;
	ROUGHNESS = o.g;
	METALLIC = o.b * 0.75;
	SPECULAR = 0.5;
	NORMAL_MAP = texture(normal, UV).rgb;
}
