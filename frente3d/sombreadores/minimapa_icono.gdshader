// Un ícono del minimapa: el rojo de la imagen dice dónde va el color del reino, el verde los detalles claros, el azul la luz (0,5 es el color tal cual), y el
// alfa la silueta con su contorno y su sombra. Todos salen de una sola imagen y se dibujan juntos. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type canvas_item;

varying vec4 tinta;

void vertex() {
	tinta = COLOR;
}

void fragment() {
	vec4 t = texture(TEXTURE, UV);
	vec3 c = mix(vec3(0.035, 0.028, 0.022), tinta.rgb * (0.35 + 1.30 * t.b) + max(t.b - 0.62, 0.0) * 0.9, t.r);
	COLOR = vec4(mix(c, dot(tinta.rgb, vec3(0.33)) > 0.8 ? vec3(0.05, 0.04, 0.03) : vec3(1.0, 0.98, 0.92), t.g), t.a * tinta.a);
}
