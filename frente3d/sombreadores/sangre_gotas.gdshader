// La salpicadura de un golpe: una nubecita que se abre y se va enseguida, y gotas que salen para donde empuja, caen y se pierden en el suelo. Una malla de
// cuadraditos por golpe, y cada uno sabe por dónde va: el procesador lo pone una sola vez. La base trae el empuje (z) y cuánto es (su tamaño).
// COLOR: el de la sangre y, en alfa, a qué altura del suelo empieza. INSTANCE_CUSTOM: x cuándo fue; y el azar; z la talla; w cuántas gotas (la calidad).
// Si w viene en negativo no es sangre: son astillas de hueso, cascotes o fibras, opacos, con puntas y dando vueltas, y la nubecita es de polvo.
// GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, skip_vertex_transform;

global uniform sampler2D mapa_ruido : filter_linear_mipmap, repeat_enable;
uniform float ahora = 0.0;
const float NUBES = 4.0;            // las primeras son la nubecita
const float PESA = 6.2;             // casilleros por segundo al cuadrado, algo más que de verdad: a esta escala se lee mejor

varying flat vec4 suyo;             // cuánto tapa, si es nube, dos azares
varying flat vec3 tinte;
varying flat float seco;

float dado(float a, float b) { return fract(sin(a * 127.1 + b * 311.7) * 43758.5453); }

void vertex() {
	float cual = UV2.x, az = INSTANCE_CUSTOM.y * 97.0, t = ahora - INSTANCE_CUSTOM.x, talla = INSTANCE_CUSTOM.z;
	float a = dado(cual, az), b = dado(cual + 31.0, az), c = dado(cual + 57.0, az), d = dado(cual + 83.0, az);
	bool nube = cual < NUBES;
	seco = INSTANCE_CUSTOM.w < 0.0 ? 1.0 : 0.0;
	float fuerza = length(MODEL_MATRIX[2].xyz);
	vec3 va = MODEL_MATRIX[2].xyz / fuerza, lado = MODEL_MATRIX[0].xyz / fuerza, p = MODEL_MATRIX[3].xyz;
	// casi todas cortas, y unas pocas que llegan lejos
	vec3 v = va * mix(0.35, 2.1, b * b) + lado * (a - 0.5) * 1.5 + vec3(0.0, mix(0.2, 1.75, c), 0.0);
	v *= mix(0.6, 1.0, fuerza) * sqrt(talla);
	float queda = 1.0, ancho, largo;
	vec3 eje;
	if (nube) {
		float h = t / 0.24;
		p += (va * 0.24 + lado * (a - 0.5) * 0.18 + vec3(0.0, (c - 0.45) * 0.20, 0.0)) * (1.0 - exp(-4.0 * h)) * fuerza * talla;
		ancho = largo = mix(0.07, 0.21, sqrt(clamp(h, 0.0, 1.0))) * (0.7 + 0.6 * d) * fuerza * talla;
		queda = smoothstep(1.0, 0.15, h) * 0.62;
		float g = d * 6.283;
		eje = normalize(INV_VIEW_MATRIX[0].xyz * cos(g) + INV_VIEW_MATRIX[1].xyz * sin(g));
	} else {
		float nace = (cual - NUBES) * 0.0018;          // no salen todas en el mismo instante
		t = max(t - nace, 0.0);
		p += v * t - vec3(0.0, 0.5 * PESA * t * t, 0.0);
		vec3 w = v - vec3(0.0, PESA * t, 0.0);
		float piso = MODEL_MATRIX[3].y - COLOR.a;
		queda = smoothstep(piso - 0.05, piso + 0.02, p.y);
		ancho = mix(0.0075, 0.0190, d * d * d) * talla;
		largo = ancho + min(length(w) * 0.011, 0.030);
		eje = normalize(w);
		if (seco > 0.5) {
			ancho *= 1.7;
			largo = ancho * mix(1.1, 2.6, a);
			float g = c * 6.283 + t * mix(8.0, 26.0, b);
			eje = normalize(INV_VIEW_MATRIX[0].xyz * cos(g) + INV_VIEW_MATRIX[1].xyz * sin(g));
		}
	}
	if (t < 0.0 || queda <= 0.0 || cual >= NUBES + abs(INSTANCE_CUSTOM.w)) {
		POSITION = vec4(0.0, 0.0, 0.0, 1.0);
	} else {
		vec3 centro = (VIEW_MATRIX * vec4(p, 1.0)).xyz;
		// que la más chica no baje de un píxel y pico: se agranda, y tapa menos
		float pixel = -centro.z * 2.0 / (PROJECTION_MATRIX[1][1] * VIEWPORT_SIZE.y), justo = max(ancho, pixel * 1.7);
		queda *= clamp(ancho / justo * 1.25, 0.0, 1.0);
		vec3 y = mat3(VIEW_MATRIX) * eje;
		y = vec3(y.xy, 0.0);
		float se_ve = length(y);
		y = se_ve > 0.05 ? y / se_ve : vec3(0.0, 1.0, 0.0);
		vec3 x = vec3(y.y, -y.x, 0.0);
		VERTEX = centro + x * VERTEX.x * justo + y * VERTEX.y * max(nube ? largo : mix(ancho, largo, se_ve), justo);
		POSITION = PROJECTION_MATRIX * vec4(VERTEX, 1.0);
	}
	suyo = vec4(queda, nube ? 1.0 : 0.0, a, d);
	tinte = COLOR.rgb * COLOR.rgb;
}

void fragment() {
	vec2 p = UV - 0.5;
	float r = length(p) * 2.0, k = smoothstep(1.0, 0.45, r);
	if (suyo.y > 0.5) {
		vec4 n = texture(mapa_ruido, UV * 0.23 + suyo.zw), f = texture(mapa_ruido, UV * 0.71 + suyo.wz);
		k = smoothstep(0.30, 0.95, (1.0 - r) * 0.95 + (n.x - 0.5) * 0.9 + (f.y - 0.5) * 0.5) * smoothstep(1.0, 0.7, r);
	}
	else if (seco > 0.5)               // una astilla: de cuatro puntas desparejas
		k = smoothstep(0.50, 0.42, abs(p.x) * mix(0.9, 1.5, suyo.z) + abs(p.y) * mix(0.7, 1.1, suyo.w));
	NORMAL = normalize(mat3(VIEW_MATRIX) * vec3(0.0, 1.0, 0.25));      // acá, que si no Godot da vuelta la de los que quedan de espaldas
	ALBEDO = seco > 0.5 ? tinte * mix(0.65 + 0.6 * suyo.w, 0.9, suyo.y) : tinte * vec3(1.0, 0.35, 0.7) * mix(0.62, 0.75, suyo.y);
	ROUGHNESS = mix(0.45, 1.0, seco);
	SPECULAR = 0.3 * (1.0 - suyo.y) * (1.0 - seco);
	ALPHA = k * suyo.x * mix(0.96, 0.80, suyo.y);
}
