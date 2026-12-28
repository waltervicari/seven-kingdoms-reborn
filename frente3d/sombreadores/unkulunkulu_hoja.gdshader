// Las hojas de las raíces de uNkulunkulu, las del casillero y las de la corona (poder_unkulunkulu.gd). COLOR: x, cuánto se secó; y, cuánta luz le queda adentro; z, el azar.
// GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode cull_disabled, alpha_to_coverage;

uniform sampler2D dibujos : source_color, filter_linear_mipmap, repeat_disable;
varying flat vec4 suyo;

void vertex() {
	suyo = COLOR;
	NORMAL = normalize(vec3(VERTEX.x * 0.5, 0.35 * VERTEX.y, 1.0));
}

void fragment() {
	vec4 d = texture(dibujos, (vec2(2.0 + step(0.7, suyo.z), 0.0) + clamp(UV, 0.01, 0.99)) * vec2(0.25, 0.5));
	vec3 seca = vec3(dot(d.rgb, vec3(0.35, 0.5, 0.15))) * vec3(1.05, 0.62, 0.26);
	ALBEDO = mix(d.rgb * mix(vec3(0.34, 0.66, 0.24), vec3(0.66, 0.72, 0.26), suyo.z), seca, smoothstep(0.0, 0.6, suyo.x));
	EMISSION = mix(vec3(0.14, 0.72, 0.03), vec3(0.95, 0.60, 0.06), suyo.z) * suyo.y * (0.20 + 2.2 * d.g * d.g + 0.6 * smoothstep(0.55, 1.0, 1.0 - UV.y));
	BACKLIGHT = vec3(0.30, 0.38, 0.10);
	ROUGHNESS = 0.55;
	SPECULAR = 0.35;
	ALPHA = d.a;
	ALPHA_SCISSOR_THRESHOLD = 0.45;
	ALPHA_ANTIALIASING_EDGE = 0.05;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(256.0);
}
