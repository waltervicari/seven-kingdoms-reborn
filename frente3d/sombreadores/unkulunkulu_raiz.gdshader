// Las raíces que uNkulunkulu saca de la tierra (poder_unkulunkulu.gd). CUSTOM0: el medio de su tallo; UV: alrededor y a lo largo; UV2: cuándo le toca salir, y el azar.
// Corteza de dos hebras trenzadas, con la savia de luz corriendo por el surco. Al secarse se afina, se apaga y se va a pedazos. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode cull_back;

#include "ruido_fuego.gdshaderinc"

uniform float crece = 0.0;
uniform float seca = 0.0;
uniform float hace = 0.0;
varying float falta;

void vertex() {
	falta = crece * 1.06 - UV2.x;
	float g = smoothstep(0.0, 0.16, falta) * (1.0 - 0.55 * seca);
	VERTEX = mix(CUSTOM0.xyz, VERTEX, g);
	VERTEX += vec3(sin(hace * 2.3 + UV.y * 9.0 + UV2.y * 20.0), 0.0, cos(hace * 1.9 + UV.y * 8.0 + UV2.y * 30.0)) * 0.014 * UV.y * UV.y;
}

void fragment() {
	if (falta < 0.0) { discard; }
	float a = UV.x * 6.28318, l = UV.y * 26.0;
	float trenza = abs(sin(a * 1.5 + l + UV2.y * 9.0));
	float n = ruido(vec2(UV.x * 7.0, UV.y * 60.0) + UV2.y * 50.0) * 0.6 + ruido(vec2(UV.x * 14.0, UV.y * 170.0)) * 0.4;
	if (ruido(vec2(UV.x * 7.0, UV.y * 40.0) + 9.0) < smoothstep(0.30, 1.0, seca) * 1.15 - 0.05) { discard; }
	float surco = pow(smoothstep(0.50, 0.0, trenza), 1.8);             // la savia se ve ancha y se pierde: finita, de lejos parecía un contorno dibujado
	vec3 corteza = mix(vec3(0.016, 0.009, 0.007), mix(vec3(0.105, 0.058, 0.034), vec3(0.070, 0.082, 0.026), UV2.y), trenza) * (0.55 + 0.9 * n);
	ALBEDO = mix(corteza, mix(vec3(0.12, 0.24, 0.04), vec3(0.24, 0.09, 0.13), UV2.y), 0.65 * smoothstep(0.55, 1.0, UV.y) * (1.0 - seca));
	float savia = 0.45 + 0.85 * pow(0.5 + 0.5 * sin(UV2.x * 15.0 - hace * 9.0), 3.0);
	float onda = pow(0.5 + 0.5 * sin(UV2.x * 9.0 - hace * 5.5 + UV2.y * 2.0), 8.0) * (0.35 + 0.65 * trenza);      // y una ola que la enciende entera, de abajo para arriba
	float punta = smoothstep(0.14, 0.0, falta) * (1.0 - smoothstep(0.92, 1.0, crece));      // la punta, mientras crece, es pura luz
	EMISSION = (mix(vec3(0.10, 0.62, 0.02), vec3(0.95, 0.50, 0.04), smoothstep(0.35, 1.0, UV.y)) * (surco * savia * 1.1 + 0.32 * onda) + vec3(1.0, 0.90, 0.40) * punta * 2.6) * (1.0 - smoothstep(0.0, 0.7, seca));
	vec3 t = normalize(cross(NORMAL, vec3(0.0, 1.0, 0.01)));
	NORMAL = normalize(NORMAL + t * cos(a * 1.5 + l + UV2.y * 9.0) * sign(sin(a * 1.5 + l + UV2.y * 9.0)) * 0.38);
	ROUGHNESS = 0.62 + 0.2 * n;
	SPECULAR = 0.22;
}
