// El fogonazo y el humo de un cañonazo: un cartel que mira a la cámara, crece y se deshace. Uno por boca (guiones/estelas3d.gd).
// GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

uniform sampler2D humo : source_color, filter_linear_mipmap, repeat_disable;
varying flat float hace;       // de 0 a 1
varying flat float azar;

void vertex() {
	hace = INSTANCE_CUSTOM.x;
	azar = INSTANCE_CUSTOM.y;
	float g = azar * 6.28 + hace * (azar - 0.5) * 1.6, t = length(MODEL_MATRIX[0].xyz);
	vec2 v = mat2(vec2(cos(g), sin(g)), vec2(-sin(g), cos(g))) * VERTEX.xy * t;
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
	VERTEX = vec3(v, 0.0);
}

void fragment() {
	vec4 h = texture(humo, UV);
	float fuego = smoothstep(0.10, 0.03, hace);
	float queda = smoothstep(1.0, 0.25, hace) * smoothstep(0.0, 0.03, hace);
	ALBEDO = mix(h.rgb * mix(0.62, 0.86, hace), vec3(1.0, 0.62, 0.22) * 1.6, fuego * smoothstep(0.55, 0.15, length(UV - 0.5)));
	ALPHA = clamp(h.a * 1.5 * mix(queda, 1.0, fuego), 0.0, 0.92);
}
