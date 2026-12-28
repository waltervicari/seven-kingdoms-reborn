// Hasta dónde llega el poder de Kukulcán (poder_kukulcan.gd): la rueda de glifos que su luz dibuja en la tierra. Una malla que sigue el relieve, con las UV en
// casilleros desde el medio. El borde es una elipse que pasa justo entre los casilleros que alcanza UnitGod::cast_power y los que no.
// glifos: ver arte/unidades/kukulcan_poder.py (verde, distancia a la línea; rojo, resplandor; alfa, cuándo se dibuja). Oscurece un poco abajo de cada línea, y así se lee
// también en la nieve y en la arena. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform sampler2D glifos : hint_default_black, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D motas : hint_default_black, filter_linear_mipmap, repeat_disable;
uniform float hace = 0.0;          // segundos desde que salió; negativo, mientras lo junta
uniform float dura = 3.2;
uniform vec2 radios = vec2(4.38, 4.74);
uniform float orilla = 1.08;
uniform vec3 oro : source_color = vec3(1.0, 0.66, 0.20);
uniform vec3 blanco : source_color = vec3(1.0, 0.95, 0.76);
uniform vec3 brasa : source_color = vec3(0.90, 0.24, 0.05);

float azar(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

float ruido(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(azar(i), azar(i + vec2(1, 0)), f.x), mix(azar(i + vec2(0, 1)), azar(i + vec2(1, 1)), f.x), f.y);
}

void fragment() {
	vec2 p = UV / radios;
	float r = length(p);
	vec4 tex = texture(glifos, p / orilla * 0.5 + 0.5);
	vec3 g = r < orilla ? vec3(tex.g, tex.r, tex.a) : vec3(0.0, 0.0, 1.0);
	float fino = fwidth(UV.x) * 1.2 / (0.044 * 4.6);
	float linea = smoothstep(0.5 - max(fino, 0.10), 0.5 + max(fino, 0.10), g.r);
	float n = ruido(UV * 5.0) * 0.6 + ruido(UV * 14.0) * 0.4;
	// se dibuja en 0,95 s; el corazón, ya mientras lo junta
	float reloj = hace < 0.0 ? 0.09 * smoothstep(-0.42, 0.0, hace) : 0.09 + 0.93 * (1.0 - pow(1.0 - clamp(hace / 0.95, 0.0, 1.0), 1.7));
	float va = reloj - g.b - 0.03 * n;
	float ya = smoothstep(0.0, 0.035, va);
	// tallado en la tierra: el lado que da al sol brilla y el otro queda en sombra, y el fondo del surco, más caliente que la orilla
	vec2 hacia = vec2(0.0040, 0.0034);
	float talla = r < orilla ? texture(glifos, (p - hacia) / orilla * 0.5 + 0.5).g - texture(glifos, (p + hacia) / orilla * 0.5 + 0.5).g : 0.0;
	float corre = ruido(UV * 1.7 + vec2(hace * 0.9, -hace * 0.6)) * 0.65 + ruido(UV * 6.0 - hace * 1.3) * 0.35;      // el calor, que va y viene por la línea
	float medio_ = 1.0 - 0.70 * smoothstep(0.8, 1.4, hace) * smoothstep(0.97, 0.90, r);      // ya dibujada, baja: que se vea la partida; el borde sigue
	float punta = ya * exp(-max(va, 0.0) * 13.0) * smoothstep(1.35, 0.9, hace);      // por donde va la luz, blanca
	// el final: se apaga a pedazos, como una brasa
	float muere = smoothstep(dura * 0.56, dura * 0.98, hace);
	float queda = smoothstep(muere * 1.35 - 0.35, muere * 1.35, n + 0.02);
	float frio = smoothstep(muere * 1.35 - 0.02, muere * 1.35 - 0.30, n - 0.32);
	float late_ = 0.86 + 0.14 * sin(hace * 7.0 - r * 9.0);
	vec3 metal = mix(mix(brasa, oro, smoothstep(0.18, 0.52, corre)), blanco, 0.75 * smoothstep(0.55, 0.85, corre) * smoothstep(0.55, 0.95, g.r));
	vec3 c = mix(metal, brasa, frio * muere) * linea * ya * queda * (mix(1.25, 0.80, smoothstep(1.0, 1.8, hace)) * late_ * medio_ * (0.55 + 0.9 * corre)) + blanco * punta * (linea * 1.9 + g.g * 0.9);
	c += mix(brasa, oro, 0.6) * g.g * ya * queda * 0.27 * late_ * medio_ * (0.4 + 1.2 * corre);
	c += oro * max(-talla, 0.0) * ya * queda * 0.30 * medio_;
	// adentro, un velo de oro con vetas, más fuerte contra el borde; y la onda del golpe
	float adentro = smoothstep(1.004, 0.985, r);
	float abre = smoothstep(reloj + 0.02, reloj - 0.10, r) * step(0.0, hace);
	float veta = texture(motas, vec2(0.25, 0.0) + (0.12 + 0.76 * fract(vec2(0.5) + UV * 0.11 + hace * 0.02)) * vec2(0.25, 0.5)).a;
	c += oro * adentro * abre * queda * (0.020 + 0.08 * veta * n + 0.09 * smoothstep(0.70, 1.0, r));
	float frente = 1.12 * (1.0 - pow(1.0 - clamp(hace / 0.50, 0.0, 1.0), 2.4));
	float onda = hace > 0.0 ? exp(-pow((r - frente) / (r > frente ? 0.018 : 0.075), 2.0)) * smoothstep(0.55, 0.25, hace) : 0.0;
	c += mix(oro, blanco, 0.35) * onda * (0.10 + 1.0 * n * n + 0.5 * veta) * adentro;
	c += oro * exp(-r * r * 60.0) * smoothstep(0.42, 0.0, abs(hace)) * 0.8;
	ALBEDO = c;
	float surco = clamp(max(talla, 0.0) * 0.9 + 0.95 * (1.0 - exp(-2.4 * g.g)), 0.0, 0.86) * mix(1.0, medio_, 0.85);      // la tierra quemada alrededor: por ella se lee en la nieve
	ALPHA = clamp(ya * queda * max(linea * 0.96 * mix(1.0, medio_, 0.85), surco) + adentro * abre * queda * 0.10, 0.0, 0.95);
	PREMUL_ALPHA_FACTOR = 1.0;
}
