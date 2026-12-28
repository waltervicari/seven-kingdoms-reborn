// El relieve de una letra: aclara el borde que mira a la luz y oscurece el otro. Vale para la dorada, que sobresale, y para la grabada, con "sube"
// negativo. La sombra, que Godot dibuja con el mismo material, es negra y queda igual. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type canvas_item;

uniform float sube = 1.0;
uniform float ancho = 1.3;               // de ese borde, en píxeles
uniform vec4 claro : source_color = vec4(1.0, 0.95, 0.55, 1.0);
uniform vec4 oscuro : source_color = vec4(0.42, 0.25, 0.03, 1.0);

varying vec4 tinta;                      // en fragment(), COLOR ya viene multiplicado por la letra

void vertex() {
	tinta = COLOR;
}

void fragment() {
	vec2 e = TEXTURE_PIXEL_SIZE * ancho;
	float a = texture(TEXTURE, UV).a;
	float luz = (texture(TEXTURE, UV + e).a - texture(TEXTURE, UV - e).a) * sube;
	vec3 c = mix(tinta.rgb, claro.rgb, clamp(luz, 0.0, 1.0) * 0.85);
	c = mix(c, oscuro.rgb, clamp(-luz, 0.0, 1.0) * 0.80);
	COLOR = vec4(mix(tinta.rgb, c, step(0.25, max(tinta.r, max(tinta.g, tinta.b)))), tinta.a * a);
}
