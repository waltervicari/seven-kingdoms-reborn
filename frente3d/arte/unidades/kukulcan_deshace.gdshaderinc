// Cómo se deshace Kukulcán al irse: en jirones que se queman por el filo, de la cola y el ruedo a la cabeza. Lo usan él y su sombra, así se van a la vez.
// 7k-moderno. GPL-3.0-or-later.
float dado(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yxz + 33.33);
	return fract((p.x + p.y) * p.z);
}

float bruma(vec3 p) {
	vec3 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(dado(i), dado(i + vec3(1, 0, 0)), f.x), mix(dado(i + vec3(0, 1, 0)), dado(i + vec3(1, 1, 0)), f.x), f.y),
			mix(mix(dado(i + vec3(0, 0, 1)), dado(i + vec3(1, 0, 1)), f.x), mix(dado(i + vec3(0, 1, 1)), dado(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

// de 0 a 1: con cuánto de deshecho desaparece ese punto. p, en reposo (la cabeza va para +Z)
float aguanta(vec3 p) {
	return clamp(0.46 * bruma(p * 15.0) + 0.40 * bruma(p * 41.0) + 0.18 * smoothstep(-1.6, 1.0, p.z), 0.02, 1.0);
}
