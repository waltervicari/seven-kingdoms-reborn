// La piel de los seres que salen de arte/unidades/criatura.py: su color, su relieve y su brillo, en tres mapas propios, y nada del atlas de los edificios. Sin color de reino.
// La luz se mete un poco del lado de la sombra, más la roja que la azul, como en la piel de las personas. 7k-moderno. GPL-3.0-or-later.
#include "../normandos/huesos.gdshaderinc"
#ifdef PUDRE
#include "../restos/pudrir.gdshaderinc"
#endif

uniform sampler2D propio : source_color, FILTRO, repeat_disable;
uniform sampler2D suyo_normal : hint_normal, FILTRO, repeat_disable;
uniform sampler2D suyo_orm : hint_default_white, FILTRO, repeat_disable;      // oclusión, rugosidad, metal
uniform vec3 mete : source_color = vec3(0.16, 0.09, 0.06);

varying flat float quien;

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
	quien = COLOR.a;
}

void fragment() {
	vec3 o = texture(suyo_orm, UV).rgb;
	// dos de la misma manada no son del mismo color: uno más oscuro, otro más rojizo
	float a = fract(quien * 7.31), b = fract(quien * 31.7);
	ALBEDO = texture(propio, UV, -0.4).rgb * mix(0.84, 1.10, a) * mix(vec3(1.05, 0.98, 0.92), vec3(0.96, 1.02, 1.04), b);
	NORMAL_MAP = texture(suyo_normal, UV).rgb;
	ROUGHNESS = o.g;
	METALLIC = o.b;
	SPECULAR = 0.45;
	AO = o.r;
	AO_LIGHT_AFFECT = 0.45;
	BACKLIGHT = mete;
#ifdef PUDRE
	PUDRIR
	BACKLIGHT *= smoothstep(0.35, 0.05, r_va);
#endif
}
