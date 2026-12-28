// Lo que vuela: una flecha, un lanzón, una bala, una piedra. COLOR del vértice: el color, y en alfa cuánto tiene de metal. La veta, el óxido y el picado salen de
// un ruido puesto sobre la pieza, sin texturas: miden diez píxeles. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

varying vec3 pieza;
varying flat float azar;
varying vec4 pinta;

float dado(vec3 p) { return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }

float ruido(vec3 p) {
	vec3 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(dado(i), dado(i + vec3(1, 0, 0)), f.x), mix(dado(i + vec3(0, 1, 0)), dado(i + vec3(1, 1, 0)), f.x), f.y),
			mix(mix(dado(i + vec3(0, 0, 1)), dado(i + vec3(1, 0, 1)), f.x), mix(dado(i + vec3(0, 1, 1)), dado(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

void vertex() {
	pieza = VERTEX;
	azar = INSTANCE_CUSTOM.x;
	pinta = COLOR;      // el de la malla por el de la copia, que es blanco
}

void fragment() {
	float veta = ruido(vec3(pieza.xy * 160.0, pieza.z * 14.0) + azar * 31.0);
	float grano = ruido(pieza * 55.0 + azar * 17.0);
	vec3 c = pinta.rgb * mix(0.72 + 0.56 * veta, 0.78 + 0.44 * grano, pinta.a);
	c = mix(c, vec3(0.24, 0.125, 0.07), pinta.a * smoothstep(0.60, 0.85, grano) * 0.55);      // óxido
	ALBEDO = c * c;                                                                            // los colores están como se ven
	METALLIC = pinta.a * 0.55;
	ROUGHNESS = mix(0.88, 0.42 + 0.25 * grano, pinta.a);
	SPECULAR = 0.4;
}
