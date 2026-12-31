// Lo que un edificio, un árbol o un risco tapa de alguien que se mueve se ve a través: un tinte apenas del color de su reino y un contorno fino.
//
// El que tapa escribe un 2 en el estarcido (stencil_mode write, 2, en su sombreador; el de un árbol es tapadera.gdshader): queda donde es él lo que se ve, porque la profundidad de todo lo opaco
// ya se dibujó antes. La silueta va después de lo opaco, con la prueba de profundidad al revés: sólo lo que quedó detrás de algo, y sólo donde hay un 2.
// Ahí lo cambia por un 1, y así cada píxel se pinta una sola vez aunque un brazo pase por delante del cuerpo. Se dibuja dos veces: primero el
// cuerpo entero (borde = 0) y después, un poco más ancho, el contorno, que sólo encuentra libre lo de afuera. Va antes que la niebla, que la tapa como a
// lo demás.
//
// Al que se le tapa poco no se lo marca: se lo ve, y quedaban pedazos sueltos sobre los techos. Cuánto se le tapa se mira en ocho puntos del cuerpo, contra la
// profundidad de lo que ya se dibujó. La marca aparece y se va de a poco mientras camina. Al que no se marca no se le mueven los huesos. GPL-3.0-or-later. Parte de 7k-moderno.
render_mode unshaded, blend_mix, depth_test_inverted, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
stencil_mode read, write, compare_less, 1;

uniform sampler2D profundidad : hint_depth_texture, filter_nearest, repeat_disable;
uniform float borde = 0.0;
uniform float relleno = 0.16;                   // en el medio del cuerpo. 0, sólo el contorno: caravanas y civiles
uniform vec2 medidas = vec2(0.16, 0.92);         // del medio al costado, y el alto

const float CONTORNO = 0.90;
const float FILO = 0.85;          // hacia la orilla del cuerpo, casi el color puro: más transparente, sobre un techo de otro color no se sabe de qué reino es
const float ANCHO = 0.0011;       // el del contorno, en altos de pantalla: con otra resolución se ve igual
const float ROZA = 0.15;          // lo que está apenas detrás no se marca: un codo contra la pared, un pie en el umbral
const vec2 DESDE = vec2(0.30, 0.62);      // qué parte tapada empieza a marcarse, y con cuál se marca del todo

varying flat vec3 pinta;
varying flat float se_marca;
varying float orilla;             // 0 de frente a la cámara, 1 de costado

// Fuera de la pantalla no hace falta mover los huesos. lente[1][1] es negativo: la imagen va de arriba para abajo
bool afuera_de_la_pantalla(mat4 de_modelo, mat4 lente) {
	vec4 c = lente * (de_modelo * vec4(0.0, 0.4, 0.0, 1.0));
	return c.w < 0.1 || any(greaterThan(abs(c.xy), vec2(c.w + 3.0 * abs(lente[1][1]))));
}

// De 0 a 1. al_reves: INV_PROJECTION_MATRIX
float cuanto_se_marca(mat4 de_modelo, mat4 lente, mat4 al_reves) {
	float tapada = 0.0;
	for (int k = 0; k < 8; k++) {
		vec4 q = de_modelo * vec4(0.0, medidas.y * (0.12 + 0.11 * float(k)), 0.0, 1.0);
		q.x += medidas.x * 1.2 * (float((k * 3) % 8) / 3.5 - 1.0);      // cada uno en su columna: al caminar se tapan de a uno, no de a cuatro
		vec4 c = lente * q;
		vec2 uv = c.xy / c.w * 0.5 + 0.5;
		vec4 hay = al_reves * vec4(uv * 2.0 - 1.0, textureLod(profundidad, uv, 0.0).r, 1.0);
		tapada += smoothstep(0.0, 0.25, hay.z / hay.w - q.z - medidas.x - ROZA);      // lo de adelante del punto puede ser él mismo
	}
	return smoothstep(DESDE.x, DESDE.y, tapada / 8.0);
}

float de_costado(vec3 n, mat4 de_modelo) { return 1.0 - abs(normalize((de_modelo * vec4(n, 0.0)).xyz).z); }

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

// El contorno es claro en los reinos oscuros y oscuro en los claros: sobre un techo del mismo color que el reino, separa. Lleva algo del color del reino
vec3 color_de_silueta(vec3 reino) {
	return borde < 0.5 ? reino : dot(reino, vec3(0.2126, 0.7152, 0.0722)) > 0.27 ? reino * 0.06 : mix(vec3(0.95), reino, 0.08);
}

float opacidad() { return se_marca * (borde > 0.5 ? CONTORNO : relleno > 0.0 ? mix(relleno, FILO, smoothstep(0.35, 0.80, orilla)) : 0.0); }
