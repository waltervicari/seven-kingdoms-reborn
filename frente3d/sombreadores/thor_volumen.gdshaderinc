// Una cosa de humo con volumen: la nube de Thor y su tornado. Se dibuja una caja; por cada píxel se camina adentro, sumando lo que hay y cuánta luz del sol le llega.
// El que lo incluye dice qué hay en cada lugar, y después incluye thor_caminar.gdshaderinc: vec2 hay(vec3 p) devuelve cuánto humo y cuánta tierra, con p en casilleros desde el medio de la caja; y vec3 propia(p), la
// luz que tiene adentro. Se corta contra lo que haya en la pantalla, así las piernas se hunden de verdad. thor3d.gd pone pasos (según el nivel gráfico), sol y luz.
// GPL-3.0-or-later. Parte de 7k-moderno.
uniform sampler3D ruido_ : hint_default_white, filter_linear, repeat_enable;
uniform sampler2D fondo : hint_depth_texture, repeat_disable, filter_nearest;
uniform int pasos = 20;
uniform vec3 sol = vec3(0.4, 0.8, 0.3);            // hacia dónde está
uniform vec3 luz = vec3(1.0, 0.94, 0.84);
uniform vec3 cielo = vec3(0.42, 0.50, 0.62);

varying flat vec4 suyo;
varying flat vec4 tinte;
varying flat vec3 ojo;                             // la cámara, en casilleros desde el medio de la caja
varying flat vec3 mitad;                           // media caja, en casilleros
varying vec3 lugar;
varying flat mat3 a_local;

void vertex() {
	suyo = INSTANCE_CUSTOM;
	tinte = COLOR;
	vec3 t = vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz));
	a_local = transpose(mat3(MODEL_MATRIX[0].xyz / t.x, MODEL_MATRIX[1].xyz / t.y, MODEL_MATRIX[2].xyz / t.z));
	mitad = t * 0.5;
	ojo = a_local * (INV_VIEW_MATRIX[3].xyz - MODEL_MATRIX[3].xyz);
	lugar = VERTEX * t;
}
