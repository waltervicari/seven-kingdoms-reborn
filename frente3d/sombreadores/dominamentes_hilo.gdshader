// Un hilo de luz: una tira que va de un punto a otro pasando cerca de un tercero, siempre de cara a la cámara, con una hebra viva adentro y algo que corre por ella.
// MODEL_MATRIX: origen, dónde empieza; primera columna, hasta dónde va; segunda, cuánto se aparta el medio. COLOR: el suyo y, en el alfa, el ancho.
// INSTANCE_CUSTOM: x cuánto brilla; y el azar; z por dónde va lo que corre, de 0 a 1. Lo pone guiones/dominamentes3d.gd. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled, skip_vertex_transform;

#include "ruido_fuego.gdshaderinc"

uniform float claro = 0.0;                                        // 1 sobre la nieve: sumar luz ahí no se ve, y va de su color y tapando más
varying flat vec3 suyo;
varying flat vec3 tinte;
varying vec2 en;

vec3 curva(float t, vec3 a, vec3 va, vec3 aparta) {
	return a + va * t + aparta * 4.0 * t * (1.0 - t);
}

void vertex() {
	suyo = INSTANCE_CUSTOM.xyz;
	tinte = COLOR.rgb * COLOR.rgb;
	float t = VERTEX.x, ancho = COLOR.a, azar = suyo.y * 40.0;
	vec3 a = MODEL_MATRIX[3].xyz, va = MODEL_MATRIX[0].xyz, aparta = MODEL_MATRIX[1].xyz;
	vec3 p = curva(t, a, va, aparta), t1 = normalize(curva(t + 0.02, a, va, aparta) - curva(t - 0.02, a, va, aparta));
	vec3 lado = normalize(cross(t1, CAMERA_POSITION_WORLD - p)), otro = cross(lado, t1);
	float largo = length(va), suelto = sin(t * PI);
	// tiembla como una cuerda floja, y en las puntas no
	p += (lado * sin(t * largo * 5.0 - TIME * 6.0 + azar) + otro * sin(t * largo * 3.7 + TIME * 4.4 + azar * 1.7)) * suelto * min(0.05, largo * 0.045);
	float pulso = exp(-pow((t - suyo.z) / 0.07, 2.0));
	p += lado * VERTEX.y * ancho * (0.35 + 0.65 * smoothstep(0.0, 0.10, t) * smoothstep(1.0, 0.90, t) + 1.1 * pulso);
	en = vec2(t, VERTEX.y);
	VERTEX = (VIEW_MATRIX * vec4(p, 1.0)).xyz;
	NORMAL = vec3(0.0, 0.0, 1.0);
}

void fragment() {
	float x = en.y, t = en.x;
	float n = ruido(vec2(t * 14.0 - TIME * 3.0, suyo.y * 50.0));
	float hebra = exp(-pow((x - 0.45 * (n - 0.5)) / 0.20, 2.0));
	float halo = pow(max(1.0 - abs(x), 0.0), 2.0) * 0.38;
	float pulso = exp(-pow((t - suyo.z) / 0.07, 2.0));
	float k = (hebra * (0.55 + 0.6 * n) + halo) * (0.75 + 2.2 * pulso) * smoothstep(0.0, 0.08, t) * smoothstep(1.0, 0.94, t) * suyo.x;
	ALBEDO = mix(tinte, vec3(1.0, 0.92, 1.0), clamp(hebra * 0.05 + pulso * hebra * 0.7, 0.0, 0.9)) * k * 2.0;
	ALPHA = clamp(k * 1.1, 0.0, 0.92);
	ALPHA = mix(ALPHA, clamp(ALPHA * 1.7, 0.0, 0.92), claro);
	ALBEDO = mix(ALBEDO, tinte * vec3(0.55, 0.40, 0.72) * ALPHA, claro * 0.85);
	PREMUL_ALPHA_FACTOR = 1.0;
}
