// Cómo se deshace lo que cayó: la carne pierde el color, se hincha apenas, se abre y se la come la tierra; la ropa se apaga y se deshilacha; el hierro se herrumbra
// y la madera se pone gris. Lo incluye el sombreador de cada cosa cuando se dibuja para restos3d.gd (con PUDRE definido: arte/restos/*_restos.gdshader); los vivos
// no saben nada de esto. Debajo va el esqueleto (esqueleto_restos.gdshader), con el mismo calendario.
//
// INSTANCE_CUSTOM, acá: x la fila de la pose en que quedó; y cuándo cayó; z desde cuándo está apurado, o 0; w la herida, como siempre.
// El calendario va de 0 a 1 y sigue los cinco dibujos de 1997: tendido, desollado, costillas con carne, costillar pelado, nada.
// 7k-moderno. GPL-3.0-or-later.
#ifndef RUIDO_YA
global uniform sampler2D mapa_ruido : filter_linear_mipmap, repeat_enable;
#endif
global uniform vec4 restos;          // x: el reloj; y: cuántos segundos dura todo; z: 1, la versión sobria, sin sangre

// Con ENTERO, sin agujeros: a la placa le cuesta la mitad, y hasta que se abre no hacen falta (restos3d.gd sabe hasta cuándo)
#ifndef TEJIDO
#define TEJIDO 0                     // de qué es lo que no diga otra cosa: 0 carne, 1 tela, 2 pelo
#endif
uniform ivec2 duros = ivec2(0);      // qué huesos (por su columna, un bit cada uno) llevan armas, escudos o carga; y cuáles, capas y faldas
uniform ivec2 telas = ivec2(0);
uniform ivec2 cabezas = ivec2(0);    // y cuál, la cabeza
uniform int familia = 0;             // 0 carne; 1 hueso; 2 piedra; 3 planta; 4 madera y hierro
uniform float porte = 1.0;            // contra una persona: lo que se hincha y se hunde

const float APURO = 5.0;             // cuánto más rápido se va el que está de más

varying flat float r_va;               // por dónde va
varying flat float r_cual;             // su azar
varying flat float r_dureza;           // 1 un arma, 0,5 una tela, 0 lo demás
varying vec3 r_pegado;                 // el punto en la pose de modelado: el dibujo no nada

float por_donde_va(vec4 c) {
	return clamp((restos.x - c.y + (c.z > 0.0 ? max(restos.x - c.z, 0.0) * APURO : 0.0)) / restos.y, 0.0, 1.0);
}

bool esta_en(int columna, ivec2 a) { return columna < 64 && ((columna < 32 ? a.x : a.y) >> (columna % 32) & 1) == 1; }

vec2 al_azar(float a) { return fract(sin(vec2(a * 127.1 + 3.7, a * 311.7 + 1.3)) * 43758.5453) * 2.0 - 1.0; }

// Lo último: se lo traga el pasto
float tragado(float y, float va, float desde, float hasta) { return mix(y, -0.045 * porte, smoothstep(desde, hasta, va)); }

float que_tan_duro(float columna) {
	int k = int(columna + 0.5);
	return esta_en(k, duros) ? 1.0 : TEJIDO == 1 || esta_en(k, telas) ? 0.5 : 0.0;
}

// En vertex(), después de la pose. antes: el punto en la de modelado
#define PUDRIR_VERTICE(antes, tono) { r_va = por_donde_va(INSTANCE_CUSTOM); r_cual = tono; r_pegado = (antes) / porte; r_dureza = que_tan_duro(CUSTOM0.x * 255.0); vec3 q_donde = VERTEX; pudrir_vertice(q_donde, NORMAL, CUSTOM0.x * 255.0, tono, INSTANCE_CUSTOM); VERTEX = q_donde; }

// donde: ya puesto en su pose, tendido, con el suelo en y = 0
void pudrir_vertice(inout vec3 donde, vec3 normal, float columna, float tono, vec4 c) {
	float va = por_donde_va(c), dureza = que_tan_duro(columna), alto = max(donde.y, 0.0);
	if (familia == 0) {
		if (dureza < 0.25 && TEJIDO == 0) {
			donde += normal * 0.0085 * porte * smoothstep(0.10, 0.24, va) * smoothstep(0.42, 0.26, va) * (1.0 - restos.z);
			donde -= normal * 0.010 * porte * smoothstep(0.30, 0.60, va);
		}
		float cede = dureza > 0.75 ? 0.30 : dureza > 0.25 ? 0.44 : 0.52;
		if (TEJIDO == 1 && esta_en(int(columna + 0.5), cabezas)) {
			donde.y -= alto * 0.22 * smoothstep(0.52, 0.84, va);      // una corona, un casco o un turbante baja con la calavera (esqueleto_restos.gdshader): si no, quedaba adentro
		} else {
			donde.y -= alto * cede * smoothstep(0.26, 0.64, va);
		}
		donde.y = tragado(donde.y, va, dureza > 0.75 ? 0.86 : 0.80, dureza > 0.75 ? 0.99 : 0.95);
	} else if (familia == 1 || familia == 2) {      // se desarma: cada hueso, o cada peña, por su lado
		vec2 lado = al_azar(columna * 0.137 + tono);
		float suelta = smoothstep(0.03, 0.30, va), pesa = familia == 1 ? 1.0 : 0.6;
		donde.xz += lado * 0.15 * pesa * porte * suelta;
		donde.y -= alto * (familia == 1 ? 0.62 : 0.30) * smoothstep(0.05, 0.36, va);
		float turno = 0.56 + 0.30 * abs(lado.x);
		donde.y = familia == 1 ? tragado(donde.y, va, turno, turno + 0.16) : donde.y - (alto + 0.03 * porte) * smoothstep(turno, 1.0, va) - 0.02 * smoothstep(0.98, 1.0, va);
	} else if (familia == 3) {      // se seca y se encoge
		donde -= normal * 0.018 * porte * smoothstep(0.08, 0.60, va);
		donde.y -= alto * 0.60 * smoothstep(0.18, 0.75, va);
		donde.y = tragado(donde.y, va, 0.82, 0.99);
	} else {                        // la madera cede de a poco, y cada pieza un poco distinto
		donde.y -= alto * (0.32 + 0.22 * al_azar(columna * 0.31 + tono).x) * smoothstep(0.25, 0.80, va);
		donde.y -= (alto + 0.05) * smoothstep(0.76, 1.0, va);
	}
}

// Lo mismo, para la sombra: se aplasta hasta que no hay
void pudrir_sombra(inout vec3 donde, float columna, float tono, vec4 c) {
	float va = por_donde_va(c), alto = max(donde.y, 0.0), hasta = familia == 0 ? 0.62 : 0.95;
	donde.y -= (alto + 0.05) * smoothstep(0.22, hasta, va);
}

// En fragment(): lo de abajo, sobre lo que ya está
#define PUDRIR { vec3 q_color = ALBEDO; float q_rugosa = ROUGHNESS, q_metal = METALLIC, q_brilla = SPECULAR; pudrir(q_color, q_rugosa, q_metal, q_brilla); ALBEDO = q_color; ROUGHNESS = q_rugosa; METALLIC = q_metal; SPECULAR = q_brilla; }

// Cambia lo que ya se calculó, y agujerea
void pudrir(inout vec3 color, inout float rugosa, inout float metal, inout float brilla) {
	vec2 q = vec2(r_pegado.x + r_pegado.z * 0.8, r_pegado.y + r_pegado.z * 0.3);
	vec4 n = texture(mapa_ruido, q * 2.1 + r_cual * 7.0), f = texture(mapa_ruido, q * 7.5 + r_cual * 3.0);
	float k = smoothstep(0.24, 0.76, n.x * 0.62 + f.y * 0.38), gris = dot(color, vec3(0.2126, 0.7152, 0.0722));
	float hierro = smoothstep(0.25, 0.6, metal), viejo = smoothstep(0.10, 0.70, r_va);
#if TEJIDO == 0
	if (familia == 0 || familia == 4) {      // en los monstruos y las armas el acero no siempre dice que es metal: lo duro, claro y sin color
		hierro = max(hierro, (familia == 4 ? smoothstep(0.22, 0.34, gris) : step(0.75, r_dureza)) * smoothstep(0.24, 0.10, (max(color.r, max(color.g, color.b)) - min(color.r, min(color.g, color.b))) / (gris + 0.02)));
	}
#endif
	vec3 herrumbre = mix(vec3(0.032, 0.0150, 0.0075), vec3(0.095, 0.0405, 0.0135), f.x) * (0.6 + 0.8 * n.z);
	vec3 tierra = vec3(0.080, 0.062, 0.040);
	if (familia == 0) {
		float duro = max(step(0.75, r_dureza), hierro);
		if (r_dureza < 0.25 && TEJIDO == 0 && hierro < 0.5) {
			// primero se r_va la sangre de la piel, después se mancha, y donde se abre se ve lo de adentro
			float come = smoothstep(0.27, 0.62, r_va) * 1.12;
			vec3 livida = mix(vec3(gris) * vec3(0.92, 0.94, 0.80), color, 0.30);
			vec3 manchada = gris * mix(vec3(0.60, 0.62, 0.40), vec3(0.62, 0.42, 0.36), n.w) * mix(1.0, 0.55, smoothstep(0.3, 0.7, f.z));
			color = mix(color, livida, smoothstep(0.03, 0.16, r_va));
			color = mix(color, manchada, smoothstep(0.13, 0.34, r_va) * 0.85);
			float abre = smoothstep(come + 0.34, come + 0.05, k) * smoothstep(0.20, 0.30, r_va);
			vec3 adentro = restos.z > 0.5 ? tierra * (0.7 + 0.6 * f.x) : mix(vec3(0.062, 0.0085, 0.0055), vec3(0.028, 0.0090, 0.0055), smoothstep(0.35, 0.60, r_va)) * (0.3 + 1.4 * f.x);
			color = mix(color, adentro, abre);
			rugosa = mix(rugosa, restos.z > 0.5 ? 0.95 : 0.55, abre);
			brilla *= 1.0 - 0.6 * smoothstep(0.1, 0.5, r_va);
#ifndef ENTERO
			if (k < come) { discard; }
#endif
		} else if (TEJIDO == 2) {
			color = mix(color, tierra * (0.5 + gris * 4.0), 0.7 * viejo);
#ifndef ENTERO
			if (k < smoothstep(0.34, 0.66, r_va) * 1.1) { discard; }
#endif
		} else {
			// la tela se apaga, se embarra y se corta en jirones; algunos llegan al final. El hierro y el cuero duran más
			vec3 apagada = mix(vec3(gris), color, 0.42) * vec3(0.62, 0.54, 0.42);
			color = mix(color, mix(apagada, tierra * (0.7 + gris), 0.45 * n.z + 0.40 * smoothstep(0.30, 0.65, r_va) + 0.10), viejo * (1.0 - hierro) * 0.92);
			color = mix(color, herrumbre, hierro * smoothstep(0.12, 0.46, r_va + 0.16 * (f.z - 0.5)) * 0.97);
			float corta = mix(smoothstep(0.30, 0.86, r_va) * 0.66, smoothstep(0.55, 0.98, r_va) * 0.42, duro);
			color *= mix(1.0, mix(0.45, 1.0, smoothstep(corta, corta + 0.10, k)), smoothstep(0.0, 0.12, corta));
			rugosa = mix(rugosa, 0.95, viejo);
			metal *= 1.0 - 0.9 * viejo;
			brilla *= (1.0 - 0.7 * viejo) * (1.0 - 0.7 * viejo * hierro);      // la herrumbre no brilla: con el cielo encima se veía rosada
#ifndef ENTERO
			if (k < corta) { discard; }
#endif
		}
	} else if (familia == 1) {
		color = mix(color, gris * vec3(0.80, 0.76, 0.64) + tierra * 0.35 * n.z, viejo * (1.0 - hierro));
		color = mix(color, herrumbre, hierro * viejo);
		metal *= 1.0 - 0.9 * viejo;
#ifndef ENTERO
		if (k < smoothstep(0.55, 1.0, r_va) * 0.55) { discard; }
#endif
	} else if (familia == 2) {      // le crece verdín, y se raja
		float raja = smoothstep(0.045, 0.0, abs(f.w - 0.5)) * smoothstep(0.05, 0.25, r_va);
		color = mix(color, gris * vec3(0.62, 0.78, 0.40) * (0.5 + 0.8 * f.x), smoothstep(0.66, 0.30, n.y) * 0.80 * smoothstep(0.15, 0.65, r_va));
		color *= 1.0 - 0.6 * raja;
		rugosa = mix(rugosa, 0.95, viejo);
	} else if (familia == 3) {      // verde o naranja, a paja y a barro
		color = mix(color, gris * vec3(1.25, 0.98, 0.58), smoothstep(0.05, 0.40, r_va) * 0.85);
		color = mix(color, tierra * (0.6 + 0.8 * f.x), smoothstep(0.42, 0.85, r_va) * 0.85);
		rugosa = mix(rugosa, 0.95, viejo);
#ifndef ENTERO
		if (k < smoothstep(0.42, 0.95, r_va) * 0.85) { discard; }
#endif
	} else {
		vec3 lavada = mix(vec3(gris), color, 0.30) * vec3(0.92, 0.88, 0.80);
		color = mix(color, mix(lavada, tierra, 0.45 * n.z), viejo * (1.0 - hierro) * 0.9);
		color = mix(color, herrumbre, hierro * viejo * 0.93);
		rugosa = mix(rugosa, 0.95, viejo);
		metal *= 1.0 - 0.9 * viejo;
		float corta = smoothstep(0.42, 1.0, r_va) * 0.62;
		color *= mix(1.0, mix(0.5, 1.0, smoothstep(corta, corta + 0.10, k)), smoothstep(0.0, 0.12, corta));
#ifndef ENTERO
		if (k < corta) { discard; }
#endif
	}
}
