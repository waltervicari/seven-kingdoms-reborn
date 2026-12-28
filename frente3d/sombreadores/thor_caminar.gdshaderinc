// La segunda parte de thor_volumen.gdshaderinc: va después de hay() y propia(). GPL-3.0-or-later. Parte de 7k-moderno.
// De cerca se trasluce (TRANSPARENTE a LLENA: a cuántos casilleros de la cámara está lo que se ve): si no, adentro de la nube no se ve nada. Se aclara al final y no
// raleando el humo, que dejaba a la vista la panza, negra y sin copos. Más allá, y a la distancia de juego, no cambia
const float TRANSPARENTE = 0.9, LLENA = 3.4;

vec4 caminar(vec2 pantalla, vec4 donde, mat4 inv_proy, float absorbe, vec3 humo, vec3 tierra) {
	vec3 va = normalize(lugar - ojo);
	vec3 a = (-mitad - ojo) / va, b = (mitad - ojo) / va;
	vec3 cerca = min(a, b), lejos = max(a, b);
	float t0 = max(max(max(cerca.x, cerca.y), cerca.z), 0.0), t1 = min(min(lejos.x, lejos.y), lejos.z);
	vec4 f = inv_proy * vec4(pantalla * 2.0 - 1.0, texture(fondo, pantalla).r, 1.0);
	t1 = min(t1, length(f.xyz / f.w));
	if (t1 <= t0) {
		return vec4(0.0);
	}
	vec3 s = normalize(a_local * sol);
	float paso = max((t1 - t0) / float(pasos), 0.03);
	float t = t0 + paso * 0.45 * fract(52.9829189 * fract(dot(donde.xy, vec2(0.06711056, 0.00583715))));
	float queda = 1.0, hondo = 0.0;
	vec3 suma = vec3(0.0);
	for (int i = 0; i < pasos && t < t1 && queda > 0.02; i++) {
		vec3 p = ojo + va * t;
		vec2 d = hay(p);
		if (d.x > 0.004) {
			float tapa = pasos < 40 ? hay(p + s * 0.14).x * 0.21 + hay(p + s * 0.46).x * 0.37 : hay(p + s * 0.10).x * 0.10 + hay(p + s * 0.26).x * 0.18 + hay(p + s * 0.55).x * 0.30;
			float llega = exp(-tapa * absorbe * 1.7) * 0.95 + 0.05 * exp(-tapa * absorbe * 0.22);
			float junto = 1.0 - exp(-d.x * absorbe * 1.6);          // el borde fino queda más oscuro que el lomo: así se leen los copos
			vec3 de = mix(humo, tierra, d.y);
			float alto = clamp(p.y / mitad.y * 0.5 + 0.5, 0.0, 1.0);
			vec3 c = de * (luz * llega * mix(0.40, 1.0, junto) * 1.7 + cielo * mix(0.02, 0.40, alto * alto * alto)) + propia(p, d.x);
			float o = 1.0 - exp(-d.x * absorbe * paso);
			suma += c * o * queda;
			hondo += t * o * queda;
			queda *= 1.0 - o;
		}
		t += paso;
	}
	float cubre = 1.0 - queda;
	return vec4(suma / max(cubre, 1e-4), cubre * smoothstep(TRANSPARENTE, LLENA, hondo / max(cubre, 1e-4)));
}
