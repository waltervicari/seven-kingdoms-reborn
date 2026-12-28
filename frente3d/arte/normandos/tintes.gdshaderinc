// El color de un punto del atlas de los edificios: la tela y la pintura del reino, y el tono de cada pieza. Uno solo para el edificio quieto, el que se
// construye o se cae y las banderas: el amarillo, que es el difícil, se arregla acá y nada más que acá.
// GPL-3.0-or-later. Parte de 7k-moderno.

const vec3 PESO_LUZ = vec3(0.3, 0.59, 0.11);

// La oclusión que trae el vértice. COLOR.a = de 0 a 0,45 si la pieza no está pintada, de 0,55 a 1 si va del color del reino.
float oclusion_del_vertice(vec4 color) { return clamp((color.a - (color.a > 0.5 ? 0.55 : 0.0)) / 0.45, 0.0, 1.0); }

// c = atlas; color = COLOR, con rgb = tono (0,5 = sin cambio)
vec3 pintar(vec4 c, vec4 color, vec3 reino) {
	float luz = dot(c.rgb, PESO_LUZ);
	bool pintado = color.a > 0.5;
	vec3 base = c.rgb;
	// alfa del atlas: de 0 a 0,5, tela o escudo que se tiñe (0 = entero); de 0,5 a 1, cuánta pintura le queda a lo que el modelo pinta
	float tela = clamp(1.0 - 2.0 * c.a, 0.0, 1.0);
	float pintura = pintado ? clamp(2.0 * c.a - 1.0, 0.0, 1.0) * (0.96 - 0.55 * smoothstep(0.22, 0.50, luz)) : 0.0;
	vec3 viejo = mix(reino, vec3(dot(reino, PESO_LUZ)), 0.12);
	base *= pintado ? 0.62 : 1.0;          // donde se fue la pintura queda madera oscura, no gris claro: de lejos el techo no se pica
	// el amarillo es tan claro como la paja y el lino, y se lavaba: en las telas va sin gris y más oscuro. Los otros seis no llegan a esa claridad
	vec3 de_tela = mix(viejo, reino * 0.72, smoothstep(0.42, 0.56, dot(reino, PESO_LUZ)));
	base = mix(base, de_tela * (0.10 + 1.30 * luz), tela);
	base = mix(base, viejo * (0.30 + 2.5 * luz), pintura);
	return base * color.rgb * 2.0;
}
