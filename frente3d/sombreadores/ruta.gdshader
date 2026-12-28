// Por dónde va lo elegido: una cinta de rayas que corren para el lado de la marcha, apoyada en el relieve. Mide lo mismo en la pantalla de cerca y de lejos, y lleva
// un filo oscuro: así se sigue sobre el pasto, la arena y la nieve. Atrás de un edificio o de un monte se ve apenas, para no perderla. Cada pieza es un tramo recto de hasta unos casilleros. Qué se dibuja: interfaz/suelo.gd.
// INSTANCE_CUSTOM: x lo que falta para llegar, al empezar la pieza; y su largo; z si es de los puntos de paso. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, depth_test_disabled, skip_vertex_transform, fog_disabled;

#include "mundo.gdshaderinc"

uniform sampler2D profundidad : hint_depth_texture, filter_nearest, repeat_disable;
uniform vec4 tapado;                 // donde un informe deja ver el mundo, y no las marcas
uniform vec3 color : source_color = vec3(0.45, 0.95, 0.35);
uniform float fuerza = 1.0;          // con muchos elegidos, menos
uniform float agua = -0.35;
const float TAPADA = 0.30;
const float ANCHO = 0.0078;          // de punta a punta, en altos de pantalla
const float FINA = 0.06;             // en casilleros: de muy cerca no se afina más
const float DESPEGUE = 0.07;

varying float falta;
varying float lado;
varying float mide;                  // el ancho, en casilleros
varying flat float de_paso;

void vertex() {
	vec3 a = MODEL_MATRIX[3].xyz, va = MODEL_MATRIX[0].xyz;
	vec2 p = a.xz + va.xz * VERTEX.x;
	float alto = max(textureLod(mapa_alturas, uv_mundo(p), 0.0).x, agua) + DESPEGUE;
	vec3 v = (VIEW_MATRIX * vec4(p.x, alto, p.y, 1.0)).xyz;
	mide = max(ANCHO * -v.z * 2.0 / abs(PROJECTION_MATRIX[1][1]), FINA);
	vec2 al_costado = normalize(vec2(-va.z, va.x) + vec2(1e-6, 0.0)) * mide * 0.5;
	p += al_costado * VERTEX.z;
	alto = max(textureLod(mapa_alturas, uv_mundo(p), 0.0).x, agua) + DESPEGUE;
	VERTEX = (VIEW_MATRIX * vec4(p.x, alto, p.y, 1.0)).xyz;
	NORMAL = vec3(0.0, 0.0, 1.0);
	lado = UV.y * 2.0 - 1.0;
	falta = INSTANCE_CUSTOM.x - INSTANCE_CUSTOM.y * UV.x;
	de_paso = INSTANCE_CUSTOM.z;
}

void fragment() {
	if (all(greaterThan(SCREEN_UV, tapado.xy)) && all(lessThan(SCREEN_UV, tapado.zw))) { discard; }
	float raya = mide * (de_paso > 0.5 ? 2.4 : 4.6);      // de los puntos de paso, más cortas: todavía no es por donde va
	float s = fract(falta / raya + TIME * 0.9);
	float llena = smoothstep(0.0, 0.06, s) * smoothstep(0.66, 0.60, s);
	float medio = smoothstep(0.62, 0.46, abs(lado)), borde = smoothstep(1.0, 0.72, abs(lado));
	ALBEDO = mix(vec3(0.012, 0.018, 0.008), color, medio * llena);
	vec4 atras = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(profundidad, SCREEN_UV).r, 1.0);
	float asoma = VERTEX.z - atras.z / atras.w;      // cuánto más cerca está que lo que hay dibujado ahí; de lejos la profundidad es menos fina
	ALPHA = borde * mix(0.34, 0.95, llena) * fuerza * mix(TAPADA, 1.0, smoothstep(-0.30, -0.12, asoma));
}
