// El cuerpo de un dios que la cámara tiene encima se trasluce, y no tapa la pantalla. Decide el dios entero y no cada punto: encuadrado está siempre entero, aunque una punta
// de la alfombra o del ala pase cerca. Medido con la rueda a tope: a 1,9 casilleros o más de su medio se lo está mirando; a 1,4 o menos llena la pantalla.
// Se saltean píxeles, así que sigue siendo opaco y el orden de dibujo no cambia. La trama está quieta en la pantalla. La sombra tiene su propio sombreador, y sigue entera.
// En vertex(): se_deja_ver = dios_se_deja_ver(MODEL_MATRIX, CAMERA_POSITION_WORLD). GPL-3.0-or-later. Parte de 7k-moderno.
varying flat float se_deja_ver;

float dios_se_deja_ver(mat4 modelo, vec3 camara) {
	return smoothstep(1.35, 1.85, distance((modelo * vec4(0.0, 0.9, 0.0, 1.0)).xyz, camara));
}

bool contra_la_camara(vec2 pixel) {
	return se_deja_ver <= fract(52.9829189 * fract(dot(pixel, vec2(0.06711056, 0.00583715))));
}
