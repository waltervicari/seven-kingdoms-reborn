// El material de los dioses con textura propia (arte/unidades/dios_piezas.py): escamas, plumas, mosaico y oro. Lo mismo que unidad.gdshaderinc, con un solo juego de
// texturas y tres cosas más: plumas recortadas que dejan pasar luz, lo que brilla solo, y la luz en que se deshace el dios cuando se va.
// atlas_color: el alfa dice qué se tiñe, como en los edificios (tintes.gdshaderinc). propio: oclusión, rugosidad, metal, y en el alfa 0 si no hay nada, 0,5 macizo y
// de ahí a 1 cuánto brilla. El primer hueso (aaa_luz) no mueve nada: su lugar dice cuánto se enciende (x) y cuánto se deshizo (y). GPL-3.0-or-later. Parte de 7k-moderno.
#include "../normandos/huesos.gdshaderinc"
#include "../normandos/tintes.gdshaderinc"

uniform sampler2D atlas_color : source_color, FILTRO, repeat_disable;
uniform sampler2D atlas_normal : hint_normal, FILTRO, repeat_disable;
uniform sampler2D propio : hint_default_white, FILTRO, repeat_disable;
uniform vec3 luz_propia : source_color = vec3(1.0, 0.72, 0.30);      // del color de esto se enciende
uniform float irisa : hint_range(0.0, 1.0) = 0.0;                    // cuánto cambian las plumas verdes según de dónde se las mire, como las del quetzal
uniform float fuerza_normal : hint_range(0.0, 2.0) = 1.0;

varying flat vec3 reino;
varying vec4 del_vertice;
varying flat vec2 enciende;
varying vec3 en_reposo;

float dado(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yxz + 33.33);
	return fract((p.x + p.y) * p.z);
}

void vertex() {
	mat4 m = piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM);
	enciende = hueso_mezclado(0.0, INSTANCE_CUSTOM)[3].xy;
	en_reposo = VERTEX;
	VERTEX = (m * vec4(VERTEX, 1.0)).xyz;
	NORMAL = normalize(mat3(m) * NORMAL);
	TANGENT = normalize(mat3(m) * TANGENT);
	BINORMAL = normalize(mat3(m) * BINORMAL);
	reino = COLOR.rgb;
	del_vertice = CUSTOM2;
}

void fragment() {
	vec4 p = texture(propio, UV);
	float grano = dado(floor(en_reposo * 34.0)) * 0.75 + 0.25 * dado(floor(en_reposo * 90.0));
	if (p.a < 0.25 || grano < enciende.y) {
		discard;
	}
	vec4 c = texture(atlas_color, UV, -0.6);
	vec3 color;
	if (del_vertice.a > 0.5) {      // una pluma del color del reino: el dibujo es claro, así que no va la pintura de los techos (pintar)
		color = mix(reino, reino * 0.80, smoothstep(0.42, 0.56, dot(reino, PESO_LUZ))) * (0.10 + 1.15 * dot(c.rgb, PESO_LUZ)) * del_vertice.rgb * 2.0;
	} else {
		color = pintar(c, del_vertice, reino);
	}
	float verde = clamp((c.g - max(c.r, c.b)) * 6.0, 0.0, 1.0) * irisa * (1.0 - p.b);
	float canto = 1.0 - abs(dot(normalize(NORMAL), VIEW));
	color = mix(color, color.g * mix(vec3(0.09, 0.66, 0.18), vec3(0.02, 0.42, 0.46), smoothstep(0.30, 0.90, canto)), verde * 0.85);
	ALBEDO = color;
	NORMAL_MAP = texture(atlas_normal, UV).rgb;
	NORMAL_MAP_DEPTH = fuerza_normal;
	float o = oclusion_del_vertice(del_vertice);
	AO = max(p.r * o, 0.20);
	AO_LIGHT_AFFECT = 0.45;
	bool pluma = c.a > 0.75;              // las plumas sueltas llevan alfa 1 en el color
	ROUGHNESS = pluma ? max(p.g, 0.68) : p.g;
	METALLIC = p.b;
	SPECULAR = pluma || verde > 0.0 ? 0.12 : 0.40;       // con el brillo de lo demás, al sol quedaban lavadas
	BACKLIGHT = pluma ? color * 0.22 : vec3(0.0);
	float brilla = max(p.a - 0.52, 0.0) * 2.1;
	float quema = enciende.y > 0.0 ? smoothstep(0.22, 0.0, grano - enciende.y) : 0.0;
	EMISSION = color * brilla * (1.2 + 2.0 * enciende.x) + luz_propia * (enciende.x * (0.03 + 0.42 * canto * canto * canto) * (0.3 + color.g) + quema * 2.2);
}
