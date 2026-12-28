// De qué reino es cada casillero, pintado sobre el terreno, como el 2D al pedir dos veces el mapa de reinos (ZoomMatrix::draw, dispPower): el color del
// dueño, y un filo donde termina. Una pasada sobre la pantalla que lee la profundidad, como la niebla. GPL-3.0-or-later
shader_type spatial;
render_mode unshaded, blend_mix, depth_test_disabled, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform sampler2D profundidad : hint_depth_texture, filter_nearest, repeat_disable;
uniform sampler2D territorio : filter_nearest, repeat_disable;
uniform vec3 colores[9] : source_color;
global uniform float mundo_lado;

int de(vec2 c) {
	int r = int(texture(territorio, (floor(c) + 0.5) / mundo_lado).r * 255.0 + 0.5);
	return r > 7 ? 0 : r;
}

void vertex() {
	POSITION = vec4(VERTEX.xy, 1.0, 1.0);
}

void fragment() {
	float d = texture(profundidad, SCREEN_UV).r;
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, d, 1.0);
	vec2 c = (INV_VIEW_MATRIX * vec4(v.xyz / v.w, 1.0)).xz + mundo_lado * 0.5;
	int este = de(c);
	if (d == 0.0 || este == 0 || any(lessThan(c, vec2(0.0))) || any(greaterThan(c, vec2(mundo_lado)))) discard;
	const float FILO = 0.12;
	bool borde = de(c + vec2(FILO, 0.0)) != este || de(c - vec2(FILO, 0.0)) != este || de(c + vec2(0.0, FILO)) != este || de(c - vec2(0.0, FILO)) != este;
	ALBEDO = colores[este];
	ALPHA = borde ? 0.85 : 0.30;
}
