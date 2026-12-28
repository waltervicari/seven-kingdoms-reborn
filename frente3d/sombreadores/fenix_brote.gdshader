// Una partícula del Fénix: lengua de fuego, brasa, copo de ceniza, pluma que se consume o bocanada, de la hoja de arte/unidades/fenix_brotes.py. De cara a la cámara, y con lo de arriba del
// cuadro hacia donde apunta el eje Y de la copia. INSTANCE_CUSTOM: x qué cuadro; y su edad, de 0 a 1; z cuánto está girada; w 1 si es luz y 0 si tapa. COLOR: el tinte y cuánto se ve.
// GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform sampler2D hoja : hint_default_black, filter_linear_mipmap, repeat_disable;

varying flat vec4 suyo;
varying flat vec4 tinte;

void vertex() {
	suyo = INSTANCE_CUSTOM;
	tinte = vec4(COLOR.rgb * COLOR.rgb, COLOR.a);
	vec3 eje = MODEL_MATRIX[1].xyz;
	vec2 va = (VIEW_MATRIX * vec4(eje, 0.0)).xy;
	float largo = length(eje);
	va = length(va) > 0.05 * largo ? normalize(va) : vec2(0.0, 1.0);
	float s = sin(suyo.z), c = cos(suyo.z);
	vec2 q = mat2(vec2(c, s), vec2(-s, c)) * (VERTEX.xy * vec2(length(MODEL_MATRIX[0].xyz), largo));
	vec4 medio = VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz, 1.0);
	VERTEX = medio.xyz + vec3(vec2(va.y, -va.x) * q.x + va * q.y, 0.0);
	MODELVIEW_MATRIX = mat4(1.0);
	float n = floor(suyo.x + 0.5), col = mod(n, 8.0);
	UV = (vec2(col, (n - col) / 8.0) + clamp(UV, 0.02, 0.98)) * vec2(0.125, 0.25);
}

vec3 lumbre(float k) {
	// cuanto más caliente, más amarillo: un naranja solo, muy prendido, el revelado de la imagen lo vuelve salmón
	vec3 c = mix(vec3(0.16, 0.004, 0.0), vec3(0.74, 0.055, 0.0), smoothstep(0.05, 0.40, k));
	c = mix(c, vec3(1.05, 0.30, 0.004), smoothstep(0.36, 0.68, k));
	return mix(c, vec3(1.35, 0.70, 0.04), smoothstep(0.70, 1.0, k));
}

void fragment() {
	vec4 h = texture(hoja, UV);
	float n = floor(suyo.x + 0.5), edad = suyo.y;
	vec3 c;
	float a, tapa;
	if (n < 8.0) {                      // lengua: se consume por donde es más fina
		a = h.a * smoothstep(edad * 1.25 - 0.30, edad * 1.25 + 0.05, h.g);
		c = lumbre(h.r * (1.10 - 0.55 * edad)) * 1.15;
		tapa = 0.80;                 // sobre la nieve, lo que sólo suma no se ve
	} else if (n < 12.0) {              // brasa: de oro a rojo oscuro
		a = h.a;
		c = lumbre((0.55 + 0.6 * h.b) * (1.0 - 0.75 * edad)) * 1.5;
		tapa = 0.55;
	} else if (n < 16.0) {              // ceniza: gris, con el borde prendido al principio
		a = h.a;
		c = vec3(0.055, 0.050, 0.050) * (0.5 + h.b) + lumbre(0.7) * h.r * smoothstep(0.55, 0.0, edad) * 1.6;
		tapa = 1.0;
	} else if (n < 24.0) {              // pluma: el fuego le entra por la punta
		float queda = h.g + 0.06 - max(edad * 1.35 - 0.12, 0.0);
		a = h.a * smoothstep(0.0, 0.05, queda);
		float filo = smoothstep(0.16, 0.0, queda);
		c = tinte.rgb * (0.35 + 1.5 * h.b) * (1.0 - 0.8 * smoothstep(0.30, 0.10, queda)) + lumbre(0.55 + 0.4 * h.b) * filo * 1.5;
		tapa = 1.0;
	} else {
		a = h.a;
		c = tinte.rgb * mix(0.55 + 0.7 * h.b, 1.0, suyo.w);
		tapa = 1.0 - suyo.w;
	}
	a *= tinte.a;
	ALBEDO = c * a;
	ALPHA = a * tapa;
	PREMUL_ALPHA_FACTOR = 1.0;
}
