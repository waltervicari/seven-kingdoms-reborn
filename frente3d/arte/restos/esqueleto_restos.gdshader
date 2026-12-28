// Los huesos que asoman por abajo: arte/restos/esqueletos.py. Un solo esqueleto por cada esqueleto de animación, en la misma pose en que quedó el cuerpo. Salen
// cubiertos de carne, se limpian, blanquean, y se los traga el pasto: primero las manos y las piernas, y al final el costillar y la calavera, como en el dibujo de
// 1997. UV: cuánta luz le llega y su turno. El calendario: pudrir.gdshaderinc. 7k-moderno. GPL-3.0-or-later.
shader_type spatial;
render_mode cull_back;

#define PUDRE
#include "../normandos/huesos.gdshaderinc"
#include "pudrir.gdshaderinc"

varying float luz;
varying float arriba;

void vertex() {
	r_va = por_donde_va(INSTANCE_CUSTOM);
	r_cual = COLOR.a;
	r_pegado = VERTEX / porte;
	mat4 m = piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM);
	vec3 n = normalize(mat3(m) * NORMAL), p = (m * vec4(VERTEX, 1.0)).xyz;
	float turno = UV.y, alto = max(p.y, 0.0);
	p += n * 0.0055 * porte * (1.0 - smoothstep(0.36, 0.66, r_va)) * (1.0 - restos.z);      // con la carne pegada
	p.y -= min(alto * 0.30, 0.012 * porte) * (1.0 - smoothstep(0.25, 0.36, r_va));      // hasta que el cuerpo no cede, apenas más adentro: con más, al brazo o al cuello que quedó alto se le salía por abajo
	p.y -= alto * mix(0.55, 0.22, turno) * smoothstep(0.52, 0.84, r_va);            // y se asienta
	float desde = 0.70 + 0.18 * turno;
	p.y = tragado(p.y, r_va, desde, desde + 0.12);
	if (r_va < 0.25 || r_va >= 1.0) { p = vec3(0.0, -0.5, 0.0); }
	VERTEX = p;
	NORMAL = n;
	luz = UV.x;
}

void fragment() {
	vec2 q = vec2(r_pegado.x + r_pegado.z * 0.8, r_pegado.y + r_pegado.z * 0.3);
	vec4 n = texture(mapa_ruido, q * 2.6 + r_cual * 5.0), f = texture(mapa_ruido, q * 9.0 + r_cual);
	float k = smoothstep(0.24, 0.76, n.y * 0.55 + f.x * 0.45), limpio = smoothstep(0.34, 0.74, r_va) * 1.15;
	vec3 hueso = mix(vec3(0.235, 0.165, 0.085), vec3(0.290, 0.246, 0.172), smoothstep(0.50, 0.80, r_va)) * (0.55 + 0.75 * f.y);
	hueso = mix(hueso, vec3(0.085, 0.072, 0.040), smoothstep(0.70, 1.0, r_va) * smoothstep(0.35, 0.65, n.z) * 0.8);
	vec3 carne = restos.z > 0.5 ? vec3(0.105, 0.080, 0.050) : mix(vec3(0.075, 0.0095, 0.0060), vec3(0.034, 0.0110, 0.0065), smoothstep(0.40, 0.66, r_va));
	float cubre = smoothstep(limpio - 0.12, limpio + 0.12, k);
	ALBEDO = mix(hueso, carne * (0.3 + 1.4 * f.z), cubre) * mix(0.06, 1.0, luz);
	ROUGHNESS = mix(0.80, restos.z > 0.5 ? 0.95 : 0.50, cubre);
	SPECULAR = 0.30;
	AO = luz;
	AO_LIGHT_AFFECT = 0.6;
}
