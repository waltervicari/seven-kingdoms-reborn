// Soldado con esqueleto normal. Color de reino y tono, por instancia. 7k-moderno. GPL-3.0-or-later.
shader_type spatial;
render_mode cull_disabled;

#include "soldado.gdshaderinc"

instance uniform vec3 reino : source_color = vec3(0.17, 0.31, 0.74);
instance uniform float tono = 0.5;

void vertex() {
	PREPARAR(UV2.x, tono, reino)
	if (sobra(parte, tono)) { VERTEX = vec3(0.0); }
}

void fragment() {
	vec3 o = texture(tex_orm, UV).rgb;
	float cuanto = relieve;
	ALBEDO = vestir(texture(tex_color, UV).rgb, texture(tex_mascara, UV).rgb, o, cuanto, reino);
	NORMAL_MAP = texture(tex_normal, UV).rgb;
	NORMAL_MAP_DEPTH = cuanto;
	AO = o.r;
	AO_LIGHT_AFFECT = 0.35;
	ROUGHNESS = o.g;
	METALLIC = o.b;
	SPECULAR = 0.4;
}
