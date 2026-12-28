// Lo que queda pintado en el suelo, siguiendo el relieve: se dibuja una caja y se mira qué hay adentro. INSTANCE_CUSTOM: x cuánto hace, de 0 a 1; y el azar; z qué es: 0 la
// quemadura de un rayo, con sus brasas; 1 el fogonazo; 2 el polvo que corre desde el golpe; 3 la onda de luz. COLOR: el suyo y, en alfa, cuánto. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, depth_test_disabled, cull_front, shadows_disabled;

uniform sampler2D fondo : hint_depth_texture, repeat_disable, filter_nearest;
uniform sampler3D ruido_ : hint_default_white, filter_linear, repeat_enable;
varying flat vec4 suyo;
varying flat vec4 tinte;
varying flat mat4 a_la_caja;

void vertex() {
	suyo = INSTANCE_CUSTOM;
	tinte = vec4(COLOR.rgb * COLOR.rgb, COLOR.a);
	a_la_caja = inverse(MODEL_MATRIX);
}

void fragment() {
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(fondo, SCREEN_UV).r, 1.0);
	vec3 p = (a_la_caja * INV_VIEW_MATRIX * vec4(v.xyz / v.w, 1.0)).xyz * 2.0;
	float r = length(p.xz), h = suyo.x, an = atan(p.z, p.x) / 6.2831853;
	if (r > 1.0 || abs(p.y) > 1.0) {
		discard;
	}
	float borde = smoothstep(1.0, 0.7, abs(p.y));
	vec3 c = vec3(0.0);
	float a = 0.0;
	vec2 n = texture(ruido_, vec3(p.xz * 0.62 + suyo.y * 5.0, suyo.y)).rg;
	if (suyo.z < 0.5) {
		// ramas quemadas que salen del medio, como las que deja un rayo en el pasto
		float g = texture(ruido_, vec3(an * 2.0 + suyo.y, r * 0.22, suyo.y * 3.0)).b, g2 = texture(ruido_, vec3(an * 5.0, r * 0.7 + suyo.y, suyo.y * 7.0)).b;
		float veta = smoothstep(0.075, 0.0, abs(g - 0.5) * r + abs(g2 - 0.5) * 0.16 * r) * smoothstep(1.0, 0.35, r);
		float mancha = smoothstep(0.62, 0.05, r + (n.r - 0.5) * 0.7);
		a = clamp(mancha * 0.85 + veta * 0.8, 0.0, 0.88) * smoothstep(1.0, 0.55, h) * tinte.a * borde;
		c = vec3(0.012, 0.010, 0.009) * a;
		float brasa = (veta * 1.2 + mancha * smoothstep(0.45, 0.75, n.g) * 0.9) * exp(-h * 9.0) * borde;
		c += mix(vec3(1.0, 0.22, 0.03), vec3(0.75, 0.88, 1.0), exp(-h * 60.0)) * brasa * 3.2;
	} else if (suyo.z < 1.5) {
		float d = pow(1.0 - r, 2.2);
		c = (tinte.rgb * d + vec3(0.7) * pow(1.0 - r, 7.0)) * tinte.a * borde;
		a = d * tinte.a * 0.15 * borde;
	} else if (suyo.z < 2.5) {
		float en = 1.0 - pow(1.0 - h, 2.6), anillo = smoothstep(0.24, 0.0, abs(r - en * 0.88 + (n.r - 0.5) * 0.18)) * smoothstep(0.30, 0.62, n.g + 0.18);
		a = anillo * smoothstep(1.0, 0.25, h) * tinte.a * borde;
		c = tinte.rgb * a * (0.6 + 0.7 * n.r);
	} else {
		float en = 1.0 - pow(1.0 - h, 2.0), delante = r - en;
		float anillo = exp(-pow(delante * 26.0, 2.0)) + 0.35 * smoothstep(-0.34, 0.0, delante) * step(delante, 0.0) * (0.35 + n.g);
		float k = anillo * pow(1.0 - h, 1.6) * tinte.a * borde;
		c = (tinte.rgb + vec3(0.35) * exp(-pow(delante * 60.0, 2.0))) * k;
		a = k * 0.25;
	}
	ALBEDO = c;
	ALPHA = a;
	PREMUL_ALPHA_FACTOR = 1.0;
}
