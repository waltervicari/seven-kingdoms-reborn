// Una placa de piedra pulida, con el canto comido y la luz de arriba a la izquierda, como todo lo de los menús (arte/menus/taller.py). Se calcula al tamaño
// justo: es nítida en cualquier pantalla. Son una o dos cajas que se funden en una: el tablero con su solapa. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type canvas_item;

uniform sampler2D piedra : filter_linear_mipmap, repeat_enable;
uniform sampler2D relieve : filter_linear_mipmap, repeat_enable;      // la normal en rojo y verde, lo alto en azul
uniform vec2 medida = vec2(100.0);       // de este Control, en sus puntos
uniform float punto = 1.8;               // cuántos de ésos es uno de 800 x 600
uniform vec4 caja_a = vec4(0.0);         // x1, y1, x2, y2, en puntos de 800 x 600
uniform vec4 caja_b = vec4(0.0);         // la solapa; toda en cero, no hay
uniform vec2 radios = vec2(4.0);
uniform float canto = 2.6;               // cuánto ocupa el bisel
uniform float alto = 1.0;                // cuánto sube
uniform float hundida : hint_range(0.0, 1.0) = 0.0;
uniform float brillo : hint_range(0.0, 1.0) = 0.0;                     // con el mouse encima
uniform float filete = 0.0;              // el grosor de la línea negra que la separa de las demás
uniform float hilo = 0.0;                // a qué distancia del borde va el hilo de oro; 0, no lleva
uniform float sombra = 3.0;
uniform vec4 tono : source_color = vec4(1.0);
uniform vec2 corrida = vec2(0.0);        // que dos placas no tengan la misma mancha

const float LADO = 284.444;              // cada cuánto se repite la piedra
const vec3 LUZ = vec3(-0.44, -0.62, 0.65);

float caja(vec2 p, vec4 c, float r) {
	vec2 q = abs(p - (c.xy + c.zw) * 0.5) - (c.zw - c.xy) * 0.5 + r;
	return r - length(max(q, 0.0)) - min(max(q.x, q.y), 0.0);
}

// El rincón entre un costado de la solapa y el tablero, redondeado hacia adentro. lado: 1 a la derecha, -1 a la izquierda
float rincon(vec2 p, float x, float lado) {
	const float R = 6.0;
	vec2 q = vec2((p.x - x) * lado, p.y - caja_a.y);
	return min(length(q - vec2(R, -R)) - R, min(min(q.x + 8.0, R - q.x), min(q.y + R, 8.0 - q.y)));
}

// Positiva adentro
float forma(vec2 p) {
	float a = caja(p, caja_a, radios.x);
	if (caja_b.z <= caja_b.x) {
		return a;
	}
	float d = max(a, caja(p, caja_b, radios.y));
	if (caja_b.x > caja_a.x + 1.0) {
		d = max(d, rincon(p, caja_b.x, -1.0));
	}
	return max(d, rincon(p, caja_b.z, 1.0));
}

void fragment() {
	vec2 p = UV * medida / punto;
	vec2 uv = (p + corrida) / LADO;
	vec3 r = texture(relieve, uv).rgb;
	float comido = (r.b - 0.5) * 1.5;
	float d = forma(p) + comido * 0.7;
	float px = 0.7 / punto;
	// hacia dónde baja el canto
	vec2 e = vec2(0.6, 0.0);
	vec2 g = vec2(forma(p + e.xy) - forma(p - e.xy), forma(p + e.yx) - forma(p - e.yx)) / 1.2;
	float t = clamp((d - filete) / canto, 0.0, 1.0);
	float cae = cos(t * PI * 0.5) * step(filete, d);
	float sube = mix(alto, -alto * 0.75, hundida);
	vec3 n = normalize(vec3(-g * cae * sube * 1.5 + (r.rg - 0.5) * vec2(-1.0, -1.0) * 1.15, 1.0));
	float directa = max(dot(n, normalize(LUZ)), 0.0);
	float plana = normalize(LUZ).z;
	float luz = 0.50 + 0.50 * directa / plana;
	luz += pow(max(dot(reflect(-normalize(LUZ), n), vec3(0.0, 0.0, 1.0)), 0.0), 18.0) * 0.10;
	// en una hundida, el borde de arriba echa sombra adentro
	float adentro = min(forma(p - vec2(2.2, 3.0)), d);
	luz *= mix(1.0, 0.40 + 0.52 * smoothstep(0.0, 6.0, adentro), hundida);
	luz *= mix(1.0, 0.86 + 0.14 * smoothstep(0.0, 1.0, t), 1.0 - hundida);
	luz *= 1.0 + 0.13 * brillo;
	vec3 c = texture(piedra, uv).rgb * tono.rgb * luz;
	c = mix(c, c * vec3(0.90, 0.84, 0.80), hundida);
	c += vec3(0.10, 0.075, 0.03) * brillo * (1.0 - t) * step(filete, d);
	c = mix(vec3(0.075, 0.065, 0.055), c, smoothstep(filete - px, filete + px, d + step(filete, 0.0)));
	if (hilo > 0.0) {
		float q = (forma(p) + comido * 0.25 - hilo) / 0.9;
		float lomo = sqrt(max(1.0 - q * q, 0.0));
		vec3 m = normalize(vec3(g * q * 1.6, 1.0));
		float s = max(dot(m, normalize(LUZ)), 0.0) / plana;
		vec3 oro = mix(vec3(0.34, 0.19, 0.05), vec3(0.95, 0.70, 0.26), clamp(s * 0.8, 0.0, 1.0)) + vec3(1.0, 0.86, 0.5) * pow(max(dot(reflect(-normalize(LUZ), m), vec3(0.0, 0.0, 1.0)), 0.0), 9.0) * 0.4;
		c *= 1.0 - 0.55 * (1.0 - smoothstep(0.9, 1.9, abs(q)));
		c = mix(c, oro, smoothstep(0.0, 0.45, lomo));
	}
	float tapa = smoothstep(-px, px, d);
	float cayo = (1.0 - smoothstep(-sombra, sombra * 0.4, -forma(p - vec2(0.45, 0.75) * sombra))) * 0.0
			+ smoothstep(-sombra, sombra * 0.35, forma(p - vec2(0.40, 0.70) * sombra)) * 0.62 * step(0.01, sombra);
	float a = tapa * tono.a;
	COLOR = vec4(mix(vec3(0.06, 0.05, 0.04), c, clamp(a / max(max(a, cayo), 0.001), 0.0, 1.0)), max(a, cayo * (1.0 - a) + a));
}
