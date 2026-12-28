// Las nubes y los humos de los dioses se aclaran de a poco cuando la cámara se les acerca, y no la tapan si se mete adentro. lejos: a cuántos casilleros de la cámara está
// ese punto. De 3,4 en adelante da 1 justo: a la distancia de juego (más de 10) no cambia nada. GPL-3.0-or-later. Parte de 7k-moderno.
float se_aclara(float lejos) {
	return smoothstep(0.9, 3.4, lejos);
}
