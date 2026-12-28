// Lo que flota alrededor de uNkulunkulu y de su poder (poder_unkulunkulu.gd): un cartel que mira a la cámara, con uno de los ocho dibujos de unkulunkulu_luces_color.webp.
// COLOR: el suyo, y en el alfa cuánta fuerza. INSTANCE_CUSTOM: x el giro, y cuál es. Las luces suman, y tapan un poco para que se lean también sobre la nieve; las hojas y
// la tierra tapan, y toman la luz del día. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform sampler2D dibujos : source_color, filter_linear_mipmap, repeat_disable;
varying flat vec4 suyo;
varying flat vec4 tinte;

void vertex() {
	suyo = INSTANCE_CUSTOM;
	tinte = vec4(COLOR.rgb * COLOR.rgb, COLOR.a);
	float c = cos(suyo.x), s = sin(suyo.x), t = length(MODEL_MATRIX[0].xyz);
	VERTEX = vec3(mat2(vec2(c, s), vec2(-s, c)) * VERTEX.xy * t, 0.0);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
}

void fragment() {
	float cual = floor(suyo.y + 0.5);
	vec4 d = texture(dibujos, (vec2(mod(cual, 4.0), floor(cual / 4.0)) + clamp(UV, 0.01, 0.99)) * vec2(0.25, 0.5));
	float k = d.a * tinte.a;
	bool solida = cual == 2.0 || cual == 3.0 || cual == 7.0;
	vec3 c = solida ? d.rgb * tinte.rgb * 0.62 : mix(tinte.rgb, vec3(1.0, 0.99, 0.94), smoothstep(0.70, 1.0, d.a) * 0.85) * d.rgb * (cual == 0.0 ? 1.7 : 1.15);
	float tapa = solida ? 1.0 : cual == 1.0 ? 0.35 : 0.16 * smoothstep(0.25, 0.9, d.a);
	ALBEDO = c * k;
	ALPHA = k * tapa;
	PREMUL_ALPHA_FACTOR = 1.0;
}
