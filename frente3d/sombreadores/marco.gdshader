// El marco de las hojas: la orilla de piedra que sobresale, una canaleta y el hilo de oro. Sigue los bordes de lo que mida la hoja.
// GPL-3.0-or-later. Parte de 7k-moderno.
shader_type canvas_item;

uniform sampler2D piedra : filter_linear_mipmap, repeat_enable;
uniform sampler2D relieve : filter_linear_mipmap, repeat_enable;
uniform vec2 medida = vec2(100.0);
uniform float punto = 1.8;
uniform float orilla = 5.4;              // cuánto ocupa la piedra
uniform vec4 tono : source_color = vec4(0.62, 0.585, 0.53, 1.0);

const float LADO = 284.444;
const vec3 LUZ = vec3(-0.44, -0.62, 0.65);

float alto(float d, float grano) {
	float h = 1.6 * sqrt(clamp(1.0 - pow(1.0 - clamp(d / 1.6, 0.0, 1.0), 2.0), 0.0, 1.0)) * (1.0 - smoothstep(orilla - 1.3, orilla, d));
	float hilo = (d - orilla - 1.55) / 0.85;
	return h + 1.1 * sqrt(max(1.0 - hilo * hilo, 0.0)) + grano * 0.25 * step(d, orilla);
}

void fragment() {
	vec2 p = UV * medida / punto;
	vec2 t = medida / punto;
	vec3 r = texture(relieve, p / LADO).rgb;
	float mella = (r.b - 0.5) * 0.45;
	vec2 al = min(p, t - p);
	float d = min(al.x, al.y) + mella;
	vec2 g = al.x < al.y ? vec2(p.x < t.x * 0.5 ? 1.0 : -1.0, 0.0) : vec2(0.0, p.y < t.y * 0.5 ? 1.0 : -1.0);
	float baja = (alto(d + 0.2, r.b) - alto(d - 0.2, r.b)) / 0.4;
	vec3 n = normalize(vec3(-g * baja * 0.9 - (r.rg - 0.5) * 1.3, 1.0));
	vec3 l = normalize(LUZ);
	float luz = 0.42 + 0.58 * max(dot(n, l), 0.0) / l.z;
	float hilo = smoothstep(0.95, 0.75, abs(d - orilla - 1.55));
	float metal = pow(max(dot(reflect(-l, n), vec3(0.0, 0.0, 1.0)), 0.0), 9.0);
	vec3 oro = mix(vec3(0.36, 0.20, 0.05), vec3(0.93, 0.68, 0.24), clamp(luz * 0.8, 0.0, 1.0)) + vec3(1.0, 0.86, 0.5) * metal * 0.55;
	vec3 c = texture(piedra, p / LADO).rgb * tono.rgb * luz;
	float canaleta = smoothstep(orilla - 0.7, orilla + 0.1, d) * (1.0 - hilo);
	c = mix(c * (1.0 - canaleta * 0.85), oro, hilo);
	float hasta = orilla + 2.5;
	float a = 1.0 - smoothstep(hasta, hasta + 0.5, d);
	float cae = (1.0 - smoothstep(hasta, hasta + 5.0, d)) * 0.42;      // la sombra del hilo sobre la hoja
	COLOR = vec4(mix(vec3(0.10, 0.08, 0.06), c, a), max(a, cae));
}
