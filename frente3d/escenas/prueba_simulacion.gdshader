// El mapa de la simulación, coloreado directamente de las capas que devuelve Simulacion.capa(). GPL-3.0-or-later.
shader_type canvas_item;

uniform sampler2D suelo : filter_nearest;
uniform sampler2D cosas : filter_nearest;
uniform sampler2D territorio : filter_nearest;
uniform sampler2D vista : filter_nearest;
uniform sampler2D fuego : filter_nearest;
uniform sampler2D altura : filter_linear;
uniform vec4 colores[9] : source_color;

int leer(sampler2D capa, vec2 uv) {
	return int(texture(capa, uv).r * 255.0 + 0.5);
}

void fragment() {
	const vec3 TIPOS[5] = {vec3(0.0), vec3(0.16, 0.30, 0.42), vec3(0.30, 0.38, 0.18), vec3(0.43, 0.47, 0.25), vec3(0.50, 0.42, 0.30)};
	int s = leer(suelo, UV);
	vec3 color = TIPOS[clamp(s & 7, 0, 4)];
	// las alturas son de los vértices: 201 por lado
	vec2 v = (UV * 200.0 + 0.5) / 201.0;
	float h = texture(altura, v).r;
	float pendiente = h - texture(altura, v - vec2(0.8 / 201.0)).r;
	color *= 0.75 + 0.55 * h + pendiente * 5.0;

	int c = leer(cosas, UV);
	int bloque = c & 15;
	if (bloque == 1) color = vec3(0.32, 0.25, 0.19);
	else if (bloque == 2) color = mix(color, vec3(0.10, 0.22, 0.09), 0.75);
	else if (bloque == 15) color = vec3(0.45);
	if ((c >> 4) == 1) color = vec3(0.95, 0.75, 0.2);

	int dueno = leer(territorio, UV);
	if (dueno > 0 && dueno < 8) color = mix(color, colores[dueno].rgb, 0.16);
	if (leer(fuego, UV) > 0) color = vec3(1.0, 0.45, 0.1);

	int ve = leer(vista, UV);
	color *= ve == 0 ? 0.0 : mix(0.55, 1.0, clamp((float(ve) - 30.0) / 57.0, 0.0, 1.0));
	COLOR = vec4(color, 1.0);
}
