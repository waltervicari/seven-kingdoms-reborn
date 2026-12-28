// Marcadores de posición: lo que todavía no tiene modelo se ve como una pieza de maqueta, de yeso, con el color de su
// reino en una parte. COLOR del vértice: rgb = luz horneada, alfa = cuánto se tiñe. GPL-3.0-or-later
shader_type spatial;
render_mode diffuse_lambert_wrap, specular_schlick_ggx;

uniform vec3 yeso : source_color = vec3(0.66, 0.61, 0.53);

varying flat vec3 reino;
varying vec2 pintura;      // luz, cuánto se tiñe

void vertex() {
	reino = INSTANCE_CUSTOM.rgb;
	pintura = vec2(COLOR.r, COLOR.a);
}

void fragment() {
	ALBEDO = mix(yeso, reino, pintura.y) * pintura.x;
	ROUGHNESS = 0.85;
	SPECULAR = 0.25;
}
