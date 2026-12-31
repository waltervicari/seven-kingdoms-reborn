// El suelo donde arde o ardió algo: chamuscado, con ceniza y rescoldos, y el resplandor de las llamas en lo que tienen al lado. Una caja por cada 4x4 casilleros con algo quemado; pinta
// lo que ya se dibujó adentro de ella (suelo, pasto, el pie de los troncos) leyendo la profundidad, así que las cajas no se enciman. Qué hay en cada casillero: guiones/quemado3d.gd.
// GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, depth_test_disabled, cull_front, shadows_disabled, fog_disabled;

#include "mundo.gdshaderinc"
#include "ruido_fuego.gdshaderinc"

uniform sampler2D quemado : filter_linear, repeat_disable;      // rojo, cuánto se quemó; verde, cuánto calor hay; azul, hasta qué altura arde, de a 4 casilleros
uniform sampler2D hondo : hint_depth_texture, filter_nearest, repeat_disable;
uniform float agua = -0.35;
varying flat vec4 caja;                                         // el medio, y la mitad del lado

void vertex() {
	caja = vec4(MODEL_MATRIX[3].x, MODEL_MATRIX[3].z, 0.5 * length(MODEL_MATRIX[0].xyz), 0.0);
}

void fragment() {
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, textureLod(hondo, SCREEN_UV, 0.0).r, 1.0);
	vec3 w = (INV_VIEW_MATRIX * vec4(v.xyz / v.w, 1.0)).xyz;
	vec2 lejos = abs(w.xz - caja.xy);
	if (max(lejos.x, lejos.y) > caja.z) {
		discard;
	}
	vec2 um = uv_mundo(w.xz);
	vec3 q = textureLod(quemado, um, 0.0).rgb;
	if (q.r + q.g < 0.004) {
		discard;
	}
	float suelo = textureLod(mapa_alturas, um, 0.0).x, h = w.y - suelo;
	// giradas, cada una para su lado, y torcidas la una por la otra: el ruido está hecho de cuadraditos, y derecho se le notaban en el borde
	vec4 n = texture(mapa_ruido, mat2(vec2(0.21, 0.14), vec2(-0.14, 0.21)) * w.xz + w.y * vec2(0.17, 0.26));      // y con la altura: si no, en una pared eran rayas
	vec4 f = texture(mapa_ruido, mat2(vec2(0.50, -0.67), vec2(0.67, 0.50)) * w.xz + w.y * vec2(0.61, 0.47) + n.xw * 0.16 + 0.4);
	float seco = smoothstep(agua, agua + 0.10, suelo);
	// se deshilacha por el borde, y al irse se abre en manchones: vuelve primero lo que menos se quemó
	float roto = (n.x - 0.5) * 0.60 + (n.y - 0.5) * 0.30 + (f.x - 0.5) * 0.45;
	float moja = q.r + roto * smoothstep(0.0, 0.10, q.r);
	float negro = smoothstep(0.18, 0.72, moja) * seco, tostado = smoothstep(0.02, 0.46, moja) * seco;
	// en lo que se levanta del suelo (el pasto, un tronco, una pared, uno que cayó encima) sube sólo un poco, y con la mitad de la fuerza; en el árbol que arde, hasta la copa, a manchones
	float sube = smoothstep(0.40, 0.10, h + (f.y - 0.5) * 0.12) * mix(1.0, 0.55, smoothstep(0.03, 0.12, h)), copa = smoothstep(0.35, 0.60, h) * smoothstep(q.b * 4.0 + 0.4, q.b * 4.0 - 0.2, h) * smoothstep(0.02, 0.15, q.b);
	float hojas = 0.0;
	if (copa > 0.0) {
		hojas = copa * smoothstep(0.30, 0.62, texture(mapa_ruido, w.xz * 0.43 + w.y * vec2(0.31, 0.27)).x + 0.55 * q.r - 0.25);
	}
	vec3 c = mix(vec3(0.052, 0.034, 0.018), vec3(0.0130, 0.0105, 0.0088) * (0.6 + 2.6 * f.y * f.y), max(negro, hojas));
	c = mix(c, vec3(0.105, 0.098, 0.090), negro * sube * smoothstep(0.50, 0.85, n.y * 0.6 + f.z * 0.4) * 0.40);      // ceniza
	float tapa = max(max(negro * 0.93, tostado * 0.62) * sube, hojas * 0.88);
	vec3 luz = vec3(0.0);
	if (q.g > 0.01) {
		// los rescoldos: brasas sueltas entre la ceniza, que laten, y duran más que la llama
		float late = 0.60 + 0.40 * sin(TIME * 2.3 + n.x * 23.0), calor = clamp(q.g * 1.8, 0.0, 1.0);
		float punto = smoothstep(0.62, 1.05, ruido(w.xz * 34.0) * 0.80 + 0.45 * (f.x - 0.5) + 0.10) * smoothstep(0.40, 0.62, n.w);
		luz = mix(vec3(0.55, 0.020, 0.0), vec3(2.6, 0.62, 0.030), punto * punto) * punto * late * calor * negro * negro * negro * smoothstep(0.24, 0.08, h);
		// y el resplandor, que titila: también en la gente, en los troncos y en las hojas de al lado
		float titila = 0.80 + 0.20 * sin(TIME * 9.0 + w.x * 2.1) * sin(TIME * 6.3 + w.z * 1.7);
		luz += vec3(0.105, 0.026, 0.0022) * q.g * q.g * titila * max(smoothstep(0.95, 0.10, h), hojas * 1.5) * smoothstep(0.15, 0.85, n.y + 0.3 * (f.x - 0.5));
	}
	ALBEDO = c * tapa + luz;
	ALPHA = tapa;
	PREMUL_ALPHA_FACTOR = 1.0;
}
