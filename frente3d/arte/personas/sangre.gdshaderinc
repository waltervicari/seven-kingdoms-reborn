// La sangre del herido, en la piel y en la ropa: hasta siete manchas, en lugares propios de cada uno, que crecen con la vida que le falta. Van pegadas al
// cuerpo: se calculan en la pose de modelado, y por eso no nadan al moverse. La mancha avanza por el borde: lo del medio ya es viejo, oscuro y mate, y lo
// recién hecho, rojo y mojado, hasta que pasa un rato sin que le peguen. Cuánto y cómo: Tropa.poner. Sin herida no se calcula nada.
// 7k-moderno. GPL-3.0-or-later.
global uniform sampler2D mapa_ruido : filter_linear_mipmap, repeat_enable;

varying vec3 en_reposo;
varying flat vec2 herido;           // cuánta vida le falta, y qué tan nueva es la última herida

// Dónde puede tener una, del lado izquierdo (la mitad salen del derecho), y hasta qué tamaño llega. En la pose de modelado, con los brazos abiertos hacia abajo
const vec4 HERIDAS[10] = {
	vec4(0.055, 0.735, 0.085, 0.092), vec4(0.070, 0.600, 0.085, 0.088), vec4(0.165, 0.790, 0.045, 0.066), vec4(0.235, 0.675, 0.050, 0.052),
	vec4(0.085, 0.430, 0.060, 0.082), vec4(0.050, 0.955, 0.075, 0.046), vec4(0.070, 0.700, -0.065, 0.100), vec4(0.115, 0.560, 0.020, 0.084),
	vec4(0.290, 0.585, 0.050, 0.046), vec4(0.095, 0.270, 0.050, 0.054)
};

// Cambia el color, la rugosidad, el brillo y el relieve, y devuelve cuánta sangre hay ahí
float ensangrentar(inout vec3 color, inout float rugosidad, inout float brillo, inout float relieve, float tono) {
	if (herido.x < 0.025) { return 0.0; }
	vec2 q = vec2(en_reposo.x + en_reposo.z * 0.8, en_reposo.y), paso = fwidth(q);
	int primera = int(fract(tono * 91.7) * 10.0), van = min(int((herido.x - 0.02) / 0.115) + 1, 7);
	vec3 en[7];                                          // de la que tiene cerca, a dónde le queda; las demás ni se miran
	bool hay = false;
	for (int i = 0; i < van; i++) {
		vec4 c = HERIDAS[(primera + i * 3) % 10];
		c.x *= fract(tono * 37.3 + float(i) * 0.618) < 0.5 ? 1.0 : -1.0;
		vec3 d = en_reposo - c.xyz;
		d.y *= d.y < 0.0 ? 0.52 : 1.15;                  // chorrea para abajo
		float crece = herido.x - float(i) * 0.115 - 0.02;
		en[i] = vec3(length(d), c.w * (0.42 + 0.58 * smoothstep(0.0, 0.42, crece)), crece);
		hay = hay || en[i].x < en[i].y * 2.8;
	}
	if (!hay) { return 0.0; }
	float nivel = log2(max(max(paso.x, paso.y) * vec2(textureSize(mapa_ruido, 0)).x * 1.9, 0.001));
	vec4 n = textureLod(mapa_ruido, q * 1.9 + tono * 7.0, nivel), f = textureLod(mapa_ruido, q * 7.0 + tono * 3.0, nivel + 1.9);
	float ondula = 0.40 + 0.80 * n.x + 0.75 * (f.y - 0.5), k = 0.0, hondo = 0.0;
	for (int i = 0; i < van; i++) {
		if (en[i].z <= 0.0) { continue; }
		float r = en[i].y * ondula, l = en[i].x;
		k = max(k, smoothstep(r, r * 0.70, l));
		hondo = max(hondo, 1.0 - l / max(r, 0.001));
		k = max(k, smoothstep(0.70, 0.76, f.z) * smoothstep(r * 2.0, r * 0.9, l) * 0.85);      // salpicado alrededor
	}
	if (k <= 0.0) { return 0.0; }
	float nueva = herido.y * (1.0 - 0.55 * smoothstep(0.15, 0.70, hondo));
	vec3 s = mix(vec3(0.030, 0.0060, 0.0040), vec3(0.074, 0.0022, 0.0018), nueva) * (0.75 + 0.5 * f.w);
	color = mix(color, s, k * mix(0.86, 0.94, smoothstep(0.0, 0.3, hondo)));
	rugosidad = mix(rugosidad, mix(0.88, 0.24, nueva), k);
	brillo = mix(brillo, mix(0.25, 0.60, nueva), k);
	relieve *= 1.0 - 0.5 * k * nueva;                     // mojada, la trama de la tela se pierde
	return k;
}
