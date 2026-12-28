// Mancha de contacto bajo cada soldado: oscurece el suelo debajo de cada suela y, más suave, debajo del cuerpo.
// Lee la misma animación que el soldado, así que el pie que se levanta deja de manchar y el caído mancha a lo largo.
// Son 8 triángulos por soldado y ninguna textura de imagen. 7k-moderno. GPL-3.0-or-later.
#include "huesos.gdshaderinc"
#ifdef PUDRE
#define RUIDO_YA
#endif
#include "../../sombreadores/mundo.gdshaderinc"
#ifdef PUDRE
#include "../restos/pudrir.gdshaderinc"
#endif

uniform vec4 cuales;             // columna de: pie derecho, pie izquierdo, cadera, cabeza
uniform vec3 talon_d;            // puntos de la suela y del cuerpo en la pose de modelado
uniform vec3 punta_d;
uniform vec3 talon_i;
uniform vec3 punta_i;
uniform vec3 cadera;
uniform vec3 cabeza;
uniform bool en_terreno = false; // apoyar cada punta en el relieve del mundo; si no, en el plano del soldado
uniform float despegue = 0.016;  // tapa la base del pasto sin tapar la bota
uniform float fuerza = 1.0;
uniform vec3 color = vec3(0.020, 0.017, 0.012);

varying vec2 q;
varying flat float presente;
varying flat vec4 suela_d;
varying flat vec4 suela_i;
varying flat vec4 cuerpo;
varying flat vec3 peso;          // suela derecha, suela izquierda, qué tan acostado está

void vertex() {
	vec4 quien = INSTANCE_CUSTOM;
	mat4 d = hueso_mezclado(cuales.x, quien), i = hueso_mezclado(cuales.y, quien);
	vec3 d0 = (d * vec4(talon_d, 1.0)).xyz, d1 = (d * vec4(punta_d, 1.0)).xyz;
	vec3 i0 = (i * vec4(talon_i, 1.0)).xyz, i1 = (i * vec4(punta_i, 1.0)).xyz;
	vec3 c0 = (hueso_mezclado(cuales.z, quien) * vec4(cadera, 1.0)).xyz;
	vec3 c1 = (hueso_mezclado(cuales.w, quien) * vec4(cabeza, 1.0)).xyz;
	presente = 1.0;
#ifdef PUDRE
	float p = por_donde_va(INSTANCE_CUSTOM), queda = (1.0 - 0.55 * smoothstep(0.25, 0.65, p)) * smoothstep(0.80, 0.64, p);
#endif
	suela_d = vec4(d0.xz, d1.xz);
	suela_i = vec4(i0.xz, i1.xz);
	cuerpo = vec4(c0.xz, c1.xz);
	peso = vec3(1.0 - smoothstep(0.0, 0.10, min(d0.y, d1.y)), 1.0 - smoothstep(0.0, 0.10, min(i0.y, i1.y)), smoothstep(0.42, 0.12, c0.y));
	vec2 bajo = min(min(min(d0.xz, d1.xz), min(i0.xz, i1.xz)), min(c0.xz, c1.xz)) - 0.17;
	vec2 alto = max(max(max(d0.xz, d1.xz), max(i0.xz, i1.xz)), max(c0.xz, c1.xz)) + 0.17;
	q = mix(bajo, alto, VERTEX.xz + 0.5);
	vec3 w = (MODEL_MATRIX * vec4(q.x, 0.0, q.y, 1.0)).xyz;
	if (en_terreno) {
		w.y = textureLod(mapa_alturas, uv_mundo(w.xz), 0.0).x;
		presente = smoothstep(0.22, 0.04, textureLod(mapa_alturas, uv_mundo(MODEL_MATRIX[3].xz), 0.0).x - MODEL_MATRIX[3].y);     // al caído que se hunde se le va la mancha
	}
#ifdef PUDRE
	presente *= queda;
#endif
	w.y += despegue;
	VERTEX = (VIEW_MATRIX * vec4(w, 1.0)).xyz;
	NORMAL = vec3(0.0, 1.0, 0.0);
	POSITION = PROJECTION_MATRIX * vec4(VERTEX, 1.0);
}

float lejos_de(vec2 p, vec4 tramo) {
	vec2 e = tramo.zw - tramo.xy;
	return length(p - tramo.xy - e * clamp(dot(p - tramo.xy, e) / max(dot(e, e), 1e-5), 0.0, 1.0));
}

float mancha(float d, float radio) {
	float k = clamp(1.0 - d / radio, 0.0, 1.0);
	return k * k * (3.0 - 2.0 * k);
}

void fragment() {
	float a = 1.0 - mancha(lejos_de(q, cuerpo), mix(0.24, 0.22, peso.z)) * mix(0.50, 0.74, peso.z);
	a *= 1.0 - mancha(lejos_de(q, suela_d), 0.105) * 0.84 * peso.x;
	a *= 1.0 - mancha(lejos_de(q, suela_i), 0.105) * 0.84 * peso.y;
	ALBEDO = color;
	ALPHA = (1.0 - a) * fuerza * presente;
}
