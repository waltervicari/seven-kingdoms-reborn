// Una espada del menú, ya alumbrada por Cycles (arte/menus/espadas.py). Con el mouse encima se aclara, le sale el halo dorado del original y un brillo
// la recorre una vez, de la guarda a la punta, según su relieve. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type canvas_item;

uniform sampler2D relieve : filter_linear_mipmap;      // la normal en rojo y verde, y el halo en azul
uniform float prendida : hint_range(0.0, 1.0) = 0.0;
uniform float brillo = -1.0;             // por dónde va, de 0 a 1 a lo largo
uniform float apagada : hint_range(0.0, 1.0) = 0.0;

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	vec3 r = texture(relieve, UV).rgb;
	vec3 n = normalize(vec3((r.rg * 2.0 - 1.0) * vec2(1.0, -1.0), 0.75));
	float lugar = exp(-pow((UV.x - UV.y * 0.05 - brillo) * 11.0, 2.0));
	vec3 l = normalize(vec3((brillo - UV.x) * 3.0, -0.35, 0.75));
	float s = pow(max(dot(reflect(-l, n), vec3(0.0, 0.0, 1.0)), 0.0), 6.0) * lugar;
	c.rgb *= 1.10 + 0.13 * prendida;
	c.rgb += vec3(1.0, 0.93, 0.78) * s * 0.75 * smoothstep(0.12, 0.5, dot(c.rgb, vec3(0.33)));
	float gris = dot(c.rgb, vec3(0.30, 0.59, 0.11));
	c.rgb = mix(c.rgb, vec3(gris) * vec3(0.70, 0.70, 0.72), apagada);
	float halo = smoothstep(0.04, 0.75, r.b) * 0.85 * prendida * (1.0 - apagada);
	float a = c.a + halo * (1.0 - c.a);
	COLOR = vec4((c.rgb * c.a + vec3(0.95, 0.74, 0.22) * halo * (1.0 - c.a)) / max(a, 0.001), a);
}
