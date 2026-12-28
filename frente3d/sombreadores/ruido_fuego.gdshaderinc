// El ruido del fuego. Con enteros y no con el seno de siempre: una placa redondea distinto de un lado y del otro de cada cuadradito, y las llamas salían cortadas en
// escuadra (se vio en una RTX 3090). GPL-3.0-or-later. Parte de 7k-moderno.

// De 0 a 1, para un par de números enteros
float dado(vec2 p) {
	uvec2 q = uvec2(ivec2(p)) * uvec2(1597334673u, 3812015801u);
	return float((q.x ^ q.y) * 1597334673u) / 4294967295.0;
}

// Los mismos números ya sorteados, uno por punto (arte/unidades/ruido_fuego.py): la placa funde los cuatro vecinos en una lectura. Se repite cada 256
global uniform sampler2D azar_fuego : filter_linear, repeat_enable;

float ruido(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return textureLod(azar_fuego, (i + f + 0.5) / 256.0, 0.0).r;
}
