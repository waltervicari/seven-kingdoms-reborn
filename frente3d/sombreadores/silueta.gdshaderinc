// Lo que un edificio, un árbol o un risco tapa de alguien que se mueve se ve a través, como una silueta del color de su reino.
//
// El que tapa escribe un 2 en el estarcido (stencil_mode write, 2, en su sombreador; el de un árbol es tapadera.gdshader): queda donde es él lo que se ve, porque la profundidad de todo lo opaco
// ya se dibujó antes. La silueta va después de lo opaco, con la prueba de profundidad al revés: sólo lo que quedó detrás de algo, y sólo donde hay un 2.
// Ahí lo cambia por un 1, y así cada píxel se pinta una sola vez aunque un brazo pase por delante del cuerpo. Se dibuja dos veces: primero el
// cuerpo entero (borde = 0) y después, un poco más ancho, el contorno, que sólo encuentra libre lo de afuera. Va antes que la niebla, que la tapa como a
// lo demás. GPL-3.0-or-later. Parte de 7k-moderno.
render_mode unshaded, blend_mix, depth_test_inverted, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
stencil_mode read, write, compare_less, 1;

uniform float borde = 0.0;

const float RELLENO = 0.62;
const float CONTORNO = 0.85;
const float ANCHO = 0.0016;       // el del contorno, en altos de pantalla: con otra resolución se ve igual
const float ROZA = 0.15;          // lo que está apenas detrás no se marca: un codo contra la pared, un pie en el umbral

varying flat vec3 pinta;

// Fuera de la pantalla no hace falta mover los huesos. lente[1][1] es negativo: la imagen va de arriba para abajo
bool afuera_de_la_pantalla(mat4 de_modelo, mat4 lente) {
	vec4 c = lente * (de_modelo * vec4(0.0, 0.4, 0.0, 1.0));
	return c.w < 0.1 || any(greaterThan(abs(c.xy), vec2(c.w + 3.0 * abs(lente[1][1]))));
}

vec4 silueta(vec3 v, vec3 n, mat4 de_modelo, mat4 lente, vec2 pantalla) {
	vec4 aca = de_modelo * vec4(v, 1.0);
	vec4 c = lente * aca;
	vec4 antes = lente * (aca + vec4(0.0, 0.0, ROZA, 0.0));
	c.z = antes.z / antes.w * c.w;
	if (borde > 0.5) {
		vec2 al_costado = (lente * (de_modelo * vec4(n, 0.0))).xy * pantalla;
		c.xy += al_costado / max(length(al_costado), 1e-4) * max(ANCHO * pantalla.y, 1.0) * 2.0 / pantalla * c.w;
	}
	return c;
}

// El contorno es claro en los reinos oscuros y oscuro en los claros: sobre un techo del mismo color que el reino, separa
vec3 color_de_silueta(vec3 reino) {
	return borde < 0.5 ? reino : dot(reino, vec3(0.2126, 0.7152, 0.0722)) > 0.27 ? vec3(0.012) : vec3(0.82);
}
