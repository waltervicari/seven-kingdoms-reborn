// La sangre en el suelo: las gotas de un golpe, tiradas para donde empujó, o el charco que crece bajo el que cayó. Un paño chico por mancha, que se apoya en el
// relieve del mundo. Recién hecha brilla; después se seca, oscura y mate, y se va. Donde hay agua, nada.
// COLOR: el de la sangre y, en alfa, si es un charco; en negativo, astillas o cascotes. INSTANCE_CUSTOM: x cuándo tocó el suelo; y el azar; z cuánto dura; w cuándo le construyeron encima, o 0. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, skip_vertex_transform;

#include "mundo.gdshaderinc"

uniform float ahora = 0.0;
uniform float agua = -0.35;
const float DESPEGUE = 0.014;

varying vec2 p;                     // de -0,5 a 0,5: y, para donde empuja
varying flat vec4 suyo;             // segundos que hace, azar, cuánto dura, si es charco
varying flat vec3 tinte;
varying flat float mide;
varying flat float tapada;           // 1, y baja a 0 en un segundo y medio desde que le construyen encima
varying float seco;                 // cuánto está por encima del agua

float dado(float a, float b) { return fract(sin(a * 127.1 + b * 311.7) * 43758.5453); }

void vertex() {
	p = VERTEX.xz;
	suyo = vec4(ahora - INSTANCE_CUSTOM.x, INSTANCE_CUSTOM.yz, COLOR.a);
	tinte = COLOR.rgb * COLOR.rgb;
	mide = length(MODEL_MATRIX[0].xyz);
	tapada = INSTANCE_CUSTOM.w > 0.0 ? smoothstep(1.5, 0.0, ahora - INSTANCE_CUSTOM.w) : 1.0;
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec4 m = textureLod(mapa_alturas, uv_mundo(w.xz), 0.0);
	seco = m.x - agua;
	w.y = m.x + DESPEGUE;
	VERTEX = (VIEW_MATRIX * vec4(w, 1.0)).xyz;
	NORMAL = normalize(mat3(VIEW_MATRIX) * normalize(vec3(m.y, 1.0, m.z)));
	POSITION = suyo.x < 0.0 ? vec4(0.0, 0.0, 0.0, 1.0) : PROJECTION_MATRIX * vec4(VERTEX, 1.0);
}

void fragment() {
	float t = suyo.x, az = suyo.y * 71.0, hondo = 0.0;
	vec2 q = p * mide;                 // en casilleros
	vec4 n = texture(mapa_ruido, q * 0.55 + suyo.y * 5.0), f = texture(mapa_ruido, q * 2.3 + suyo.y * 3.0), e = texture(mapa_ruido, q * 7.0 + suyo.y);
	float roto = 1.0 + 1.5 * (e.x - 0.5) + 1.1 * (f.z - 0.5);      // el borde no es un óvalo: la gota se rompe al caer, y cada brizna la corta
	if (suyo.w > 0.5) {
		float crece = 1.0 - exp(-t / 2.6), l = length(p * vec2(1.25, 1.0));
		float r = 0.47 * crece * (0.45 + 0.70 * n.x + 0.28 * (f.y - 0.5));
		hondo = smoothstep(r, r - 0.05 - 0.10 * crece, l);
		for (int i = 0; i < 5; i++) {      // y alguna gota suelta alrededor
			float a = dado(float(i), az) * 6.283, d = 0.24 + 0.18 * dado(float(i) + 9.0, az);
			float g = (0.012 + 0.016 * dado(float(i) + 5.0, az)) / mide;
			hondo = max(hondo, smoothstep(g, g * 0.55, length(p - vec2(cos(a), sin(a)) * d) * roto) * 0.7);
		}
	} else {
		int van = 6 + int(5.0 * dado(az, 3.0));
		for (int i = 0; i < van; i++) {     // más chicas y más estiradas cuanto más lejos llegaron
			float a = dado(float(i), az), b = dado(float(i) + 17.0, az), c = dado(float(i) + 41.0, az);
			vec2 donde = vec2((a - 0.5) * (0.34 + 0.40 * b), mix(-0.40, 0.42, b)), va = normalize(vec2((a - 0.5) * 0.6, 1.0));
			vec2 d = p - donde;
			float s = dot(d, va);
			d = vec2(length(d - va * s), s / (1.25 + 1.4 * b));
			float g = mix(0.040, 0.009, sqrt(b)) * (0.45 + 1.1 * c * c) / mide * (0.75 + 0.5 * f.x);
			hondo = max(hondo, smoothstep(g, g * 0.50, length(d) * roto) * smoothstep(0.0, 0.10, t - 0.16 * b));
		}
	}
	hondo *= smoothstep(0.24, 0.50, e.y + 0.35 * hondo);      // y entre las briznas no llega
	float vieja = smoothstep(2.0, min(suyo.z * 0.62, 17.0), t), se_va = smoothstep(suyo.z, suyo.z * 0.62, t) * tapada;
	float tapa = smoothstep(0.02, 0.45, hondo) * mix(0.80, 0.96, hondo) * se_va * smoothstep(0.004, 0.03, seco);
	if (tapa < 0.004) { discard; }
	// la que se va se corta de a poco, por donde la tierra la chupó
	tapa *= mix(1.0, smoothstep(0.0, 0.35, se_va * 1.35 - f.z), step(se_va, 0.999));
	ALBEDO = tinte * mix(vec3(0.80, 0.90, 0.90), mix(vec3(0.41, 0.42, 0.30), vec3(0.30, 0.70, 0.45), vieja), max(vieja, smoothstep(0.1, 0.9, hondo))) * (0.75 + 0.5 * f.y);
	if (suyo.w < -0.5) { ALBEDO = tinte * (0.7 + 0.6 * f.y); }
	ROUGHNESS = suyo.w < -0.5 ? 1.0 : mix(mix(0.42, 0.16, hondo), 0.92, vieja);
	SPECULAR = suyo.w < -0.5 ? 0.1 : mix(0.38, 0.12, vieja);
	ALPHA = tapa;
}
