// El fuego simulado del dragón (arte/unidades/dragon_fuego.py): cómo se lee un cuadro de sus láminas y de qué color es lo que arde. En cada lámina: rojo, cuánta luz le llega al
// humo; verde, cuánto calor se ve; azul, cuánto hay en lo más caliente; alfa, cuánto tapa. GPL-3.0-or-later. Parte de 7k-moderno.

// Un cuadro (con decimales: se funde con el que sigue). uv de 0 a 1, con el 0 de y arriba
vec4 cuadro(sampler2D lamina, vec2 uv, vec2 son, float cual, bool vuelve) {
	float total = son.x * son.y, a = floor(cual), b = vuelve ? mod(a + 1.0, total) : min(a + 1.0, total - 1.0);
	a = vuelve ? mod(a, total) : min(a, total - 1.0);
	uv = clamp(uv, 0.004, 0.996);
	vec2 dx = dFdx(uv) / son, dy = dFdy(uv) / son;
	return mix(textureGrad(lamina, (uv + vec2(mod(a, son.x), floor(a / son.x))) / son, dx, dy), textureGrad(lamina, (uv + vec2(mod(b, son.x), floor(b / son.x))) / son, dx, dy), fract(cual));
}

// De brasa a casi blanco. Rojos y naranjas con muy poco azul: la partida se ve con AgX, que a lo muy brillante lo lava y lo volvía salmón
vec3 de_fuego(float h) {
	vec3 c = mix(vec3(0.05, 0.001, 0.0), vec3(0.62, 0.018, 0.0), smoothstep(0.04, 0.34, h));
	c = mix(c, vec3(1.70, 0.34, 0.004), smoothstep(0.30, 0.62, h));
	return mix(c, vec3(3.7, 2.05, 0.24), smoothstep(0.60, 1.0, h));
}
