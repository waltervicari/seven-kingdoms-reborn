// Un árbol tapa: lo que quede detrás se ve como silueta (silueta.gdshaderinc). Es un bulto liso del tamaño de cada árbol, que no se ve y sólo escribe el 2
// en el estarcido. Si lo escribieran las hojas, que se recortan, la placa ya no podría descartar antes de tiempo lo que no se ve: con un bosque en la
// pantalla eran 4 ms. No hace falta que sea justo: entre dos hojas, quien se ve no está detrás de nada. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_back, shadows_disabled, fog_disabled;
stencil_mode write, 2;

void fragment() {
	ALBEDO = vec3(0.0);
	ALPHA = 0.0;
}
