// Las chispas de un golpe, o las piedritas que levanta: diez rayitas que salen del medio y caen. COLOR: el de ellas. INSTANCE_CUSTOM: x cuánto hace, de 0 a 1;
// y el azar; z 1 si empieza con un destello en cruz; w 1 si no brillan. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

varying flat vec4 suyo;
varying flat vec3 tinte;
varying flat float fina;      // el ancho de la rayita: el mismo en el mundo, sea chico o grande el cartel

float dado(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

void vertex() {
	suyo = INSTANCE_CUSTOM;
	tinte = COLOR.rgb * COLOR.rgb;      // el color, como se ve
	float t = length(MODEL_MATRIX[0].xyz);
	fina = clamp(0.020 / t, 0.012, 0.032);
	VERTEX = vec3(VERTEX.xy * t, 0.0);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
}

void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	float h = suyo.x, k = 0.0;
	for (int i = 0; i < 10; i++) {
		float a = dado(vec2(float(i), suyo.y * 91.0)) * 6.283, v = 0.45 + 0.50 * dado(vec2(suyo.y * 57.0, float(i)));
		vec2 d = vec2(cos(a), sin(a));
		vec2 q = d * v * (1.0 - exp(-3.2 * h)) + vec2(0.0, 0.42 * h * h);      // el final de la rayita
		vec2 r = p - q;
		float largo = 0.16 * (1.0 - h) + 0.03, s = clamp(-dot(r, d), 0.0, largo);
		k = max(k, smoothstep(fina, fina * 0.35, length(r + d * s)) * (1.0 - 0.6 * s / largo) * step(0.12 * float(i % 3), h + 0.13));
	}
	k *= smoothstep(1.0, 0.55, h);
	float cruz = suyo.z * smoothstep(0.45, 0.0, h) * max(smoothstep(0.05, 0.0, abs(p.x)) * smoothstep(0.75, 0.0, abs(p.y)), smoothstep(0.05, 0.0, abs(p.y)) * smoothstep(0.75, 0.0, abs(p.x)));
	k = max(k, cruz);
	vec3 c = mix(mix(tinte * vec3(1.0, 0.55, 0.30), tinte * 1.3 + 0.15, smoothstep(0.75, 0.0, h)) * 1.7, tinte, suyo.w);
	ALBEDO = c * k;
	ALPHA = k;
	PREMUL_ALPHA_FACTOR = 1.0;
}
