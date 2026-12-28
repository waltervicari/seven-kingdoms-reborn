/* Las cuentas pesadas de la ropa: cómo cae la tela, contra qué choca, y cómo se alivia y se pinta la malla. Lo compila y lo llama nativo.py.
 *
 * La tela es la de «XPBD» en pasos chicos (Macklin y otros, 2019): cada arista del molde quiere medir lo que mide en el plano, y cada par de
 * triángulos vecinos quiere quedar plano. Todo en un solo hilo y en el mismo orden: da siempre lo mismo, byte por byte.
 * 7k-moderno. GPL-3.0-or-later. */
#include <math.h>
#include <stdlib.h>
#include <string.h>

typedef double V3[3];
static double dot(const double *a, const double *b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
static void resta(double *r, const double *a, const double *b) { r[0] = a[0] - b[0], r[1] = a[1] - b[1], r[2] = a[2] - b[2]; }
static void cruz(double *r, const double *a, const double *b) { r[0] = a[1] * b[2] - a[2] * b[1], r[1] = a[2] * b[0] - a[0] * b[2], r[2] = a[0] * b[1] - a[1] * b[0]; }

/* El punto del triángulo más cercano a p, en coordenadas baricéntricas (Ericson, «Real-Time Collision Detection», 5.1.5) */
static void cercano(const double *p, const double *a, const double *b, const double *c, double *u) {
	double ab[3], ac[3], ap[3], bp[3], cp[3];
	resta(ab, b, a), resta(ac, c, a), resta(ap, p, a);
	double d1 = dot(ab, ap), d2 = dot(ac, ap);
	if (d1 <= 0 && d2 <= 0) { u[0] = 1, u[1] = u[2] = 0; return; }
	resta(bp, p, b);
	double d3 = dot(ab, bp), d4 = dot(ac, bp);
	if (d3 >= 0 && d4 <= d3) { u[1] = 1, u[0] = u[2] = 0; return; }
	double vc = d1 * d4 - d3 * d2;
	if (vc <= 0 && d1 >= 0 && d3 <= 0) { double v = d1 / (d1 - d3); u[0] = 1 - v, u[1] = v, u[2] = 0; return; }
	resta(cp, p, c);
	double d5 = dot(ab, cp), d6 = dot(ac, cp);
	if (d6 >= 0 && d5 <= d6) { u[2] = 1, u[0] = u[1] = 0; return; }
	double vb = d5 * d2 - d1 * d6;
	if (vb <= 0 && d2 >= 0 && d6 <= 0) { double w = d2 / (d2 - d6); u[0] = 1 - w, u[1] = 0, u[2] = w; return; }
	double va = d3 * d6 - d5 * d4;
	if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) { double w = (d4 - d3) / ((d4 - d3) + (d5 - d6)); u[0] = 0, u[1] = 1 - w, u[2] = w; return; }
	double k = 1 / (va + vb + vc);
	u[1] = vb * k, u[2] = vc * k, u[0] = 1 - u[1] - u[2];
}

/* ---------------------------------------------------------------- distancia a lo que choca
 * cerrado: un cuerpo sin agujeros; adentro es negativo, de punta a punta. Si no, una tela: detrás de ella es negativo, sólo hasta «banda».
 * out ya trae lo anterior y se queda con lo menor. */
void distancia_a_malla(const double *V, const int *T, int nt, const double *o, double h, const int *n, double banda, int cerrado, float *out) {
	long N = (long)n[0] * n[1] * n[2];
	float *d = malloc(N * sizeof(float));
	int *cual = malloc(N * sizeof(int));
	for (long i = 0; i < N; i++) d[i] = 1e9f, cual[i] = -1;
	for (int t = 0; t < nt; t++) {
		const double *a = V + 3 * T[3 * t], *b = V + 3 * T[3 * t + 1], *c = V + 3 * T[3 * t + 2];
		int lo[3], hi[3];
		for (int k = 0; k < 3; k++) {
			double mi = fmin(a[k], fmin(b[k], c[k])) - banda, ma = fmax(a[k], fmax(b[k], c[k])) + banda;
			lo[k] = (int)fmax(0, ceil((mi - o[k]) / h)), hi[k] = (int)fmin(n[k] - 1, floor((ma - o[k]) / h));
		}
		for (int z = lo[2]; z <= hi[2]; z++) for (int y = lo[1]; y <= hi[1]; y++) for (int x = lo[0]; x <= hi[0]; x++) {
			double p[3] = {o[0] + x * h, o[1] + y * h, o[2] + z * h}, u[3], q[3];
			cercano(p, a, b, c, u);
			for (int k = 0; k < 3; k++) q[k] = p[k] - u[0] * a[k] - u[1] * b[k] - u[2] * c[k];
			double e = dot(q, q);
			long i = ((long)z * n[1] + y) * n[0] + x;
			if (e >= d[i]) continue;
			d[i] = (float)e, cual[i] = t;
			if (!cerrado) {
				double ab[3], ac[3], nn[3];
				resta(ab, b, a), resta(ac, c, a), cruz(nn, ab, ac);
				/* en el canto de la tela no hay adentro ni afuera */
				int borde = u[0] < 1e-9 || u[1] < 1e-9 || u[2] < 1e-9;
				cual[i] = dot(q, nn) < 0 && (!borde || dot(q, nn) * dot(q, nn) > .5 * e * dot(nn, nn)) ? 1 : 0;
			}
		}
	}
	if (cerrado) {
		/* más allá de la banda, cada celda prueba con el triángulo de sus vecinas: dos pasadas de ida y vuelta por eje */
		for (int r = 0; r < 8; r++) {
			int sx = r & 1 ? -1 : 1, sy = r & 2 ? -1 : 1, sz = r & 4 ? -1 : 1;
			for (int k = 0; k < n[2]; k++) for (int j = 0; j < n[1]; j++) for (int i = 0; i < n[0]; i++) {
				int x = sx > 0 ? i : n[0] - 1 - i, y = sy > 0 ? j : n[1] - 1 - j, z = sz > 0 ? k : n[2] - 1 - k;
				long c = ((long)z * n[1] + y) * n[0] + x;
				int ot[3] = {-1, -1, -1};
				if (i) ot[0] = cual[c - sx];
				if (j) ot[1] = cual[c - sy * n[0]];
				if (k) ot[2] = cual[c - sz * (long)n[0] * n[1]];
				for (int m = 0; m < 3; m++) {
					int t = ot[m];
					if (t < 0 || t == cual[c]) continue;
					const double *a = V + 3 * T[3 * t], *b = V + 3 * T[3 * t + 1], *cc = V + 3 * T[3 * t + 2];
					double p[3] = {o[0] + x * h, o[1] + y * h, o[2] + z * h}, u[3], q[3];
					cercano(p, a, b, cc, u);
					for (int l = 0; l < 3; l++) q[l] = p[l] - u[0] * a[l] - u[1] * b[l] - u[2] * cc[l];
					double e = dot(q, q);
					if (e < d[c]) d[c] = (float)e, cual[c] = t;
				}
			}
		}
		/* cuántas veces se entra al cuerpo subiendo por cada columna */
		int *v = calloc(N, sizeof(int));
		for (int t = 0; t < nt; t++) {
			const double *a = V + 3 * T[3 * t], *b = V + 3 * T[3 * t + 1], *c = V + 3 * T[3 * t + 2];
			double ar = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]);
			if (fabs(ar) < 1e-16) continue;
			int x0 = (int)fmax(0, ceil((fmin(a[0], fmin(b[0], c[0])) - o[0]) / h)), x1 = (int)fmin(n[0] - 1, floor((fmax(a[0], fmax(b[0], c[0])) - o[0]) / h));
			int y0 = (int)fmax(0, ceil((fmin(a[1], fmin(b[1], c[1])) - o[1]) / h)), y1 = (int)fmin(n[1] - 1, floor((fmax(a[1], fmax(b[1], c[1])) - o[1]) / h));
			for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
				double px = o[0] + x * h + 1.37e-7, py = o[1] + y * h + 2.11e-7;
				double u = ((b[0] - px) * (c[1] - py) - (c[0] - px) * (b[1] - py)) / ar, w = ((c[0] - px) * (a[1] - py) - (a[0] - px) * (c[1] - py)) / ar, s = 1 - u - w;
				if (u < 0 || w < 0 || s < 0) continue;
				int z = (int)fmax(0, ceil((u * a[2] + w * b[2] + s * c[2] - o[2]) / h));
				if (z < n[2]) v[((long)z * n[1] + y) * n[0] + x] += ar > 0 ? -1 : 1;
			}
		}
		for (int y = 0; y < n[1]; y++) for (int x = 0; x < n[0]; x++) {
			int c = 0;
			for (int z = 0; z < n[2]; z++) {
				long i = ((long)z * n[1] + y) * n[0] + x;
				c += v[i];
				float e = sqrtf(d[i]);
				if (c > 0) e = -e;
				if (e < out[i]) out[i] = e;
			}
		}
		free(v);
	} else
		for (long i = 0; i < N; i++) if (cual[i] >= 0) {
			float e = sqrtf(d[i]);
			if (e > banda) continue;
			if (cual[i]) e = -e;
			if (e < out[i]) out[i] = e;
		}
	free(d), free(cual);
}

typedef struct { const float *d; const double *o; double h; const int *n; } Campo;

/* La distancia en un punto y hacia dónde crece. Afuera de la grilla, lejos */
static double campo(const Campo *c, const double *p, double *g) {
	double f[3];
	int i[3];
	for (int k = 0; k < 3; k++) {
		double q = (p[k] - c->o[k]) / c->h;
		if (q < 0 || q >= c->n[k] - 1) { if (g) g[0] = g[1] = 0, g[2] = 1; return 1; }
		i[k] = (int)q, f[k] = q - i[k];
	}
	long s1 = c->n[0], s2 = (long)c->n[0] * c->n[1], b = (long)i[2] * s2 + i[1] * s1 + i[0];
	const float *d = c->d + b;
	double x = f[0], y = f[1], z = f[2];
	double c00 = d[0] + (d[1] - d[0]) * x, c10 = d[s1] + (d[s1 + 1] - d[s1]) * x, c01 = d[s2] + (d[s2 + 1] - d[s2]) * x, c11 = d[s2 + s1] + (d[s2 + s1 + 1] - d[s2 + s1]) * x;
	double c0 = c00 + (c10 - c00) * y, c1 = c01 + (c11 - c01) * y;
	if (g) {
		g[0] = ((d[1] - d[0]) * (1 - y) + (d[s1 + 1] - d[s1]) * y) * (1 - z) + ((d[s2 + 1] - d[s2]) * (1 - y) + (d[s2 + s1 + 1] - d[s2 + s1]) * y) * z;
		g[1] = (c10 - c00) * (1 - z) + (c11 - c01) * z;
		g[2] = c1 - c0;
		double l = sqrt(dot(g, g));
		if (l < 1e-9) g[0] = g[1] = 0, g[2] = 1;
		else g[0] /= l, g[1] /= l, g[2] /= l;
	}
	return c0 + (c1 - c0) * z;
}

void campo_en(const float *d, const double *o, double h, const int *n, int np, const double *p, double *r, double *g) {
	Campo c = {d, o, h, n};
	for (int i = 0; i < np; i++) r[i] = campo(&c, p + 3 * i, g + 3 * i);
}

/* ---------------------------------------------------------------- la caída */
typedef struct {
	int n, ne, nb, na, pasos, sub;
	double dt, g, roce, separa, grosor, frena, frena_fin, empuje, viscosa;
	double *x;
	const double *w;
	const int *e; const double *l0, *ce;          /* aristas: lo que mide cada una y cuánto cede */
	const int *b; const double *kb, *cb;          /* dobleces: cuatro puntos, sus pesos y cuánto cede */
	const float *sdf; const double *o; double h; const int *dim;
	const int *v0, *v1;                           /* vecinos hasta el segundo anillo: ésos no chocan entre sí */
	const int *ai; const double *az, *al; const double *a0, *a1; const double *adentro;   /* lo que aprieta: punto, altura (o -1), distancia máxima, cuándo empieza y termina, de cuánto parte */
} Caida;

static int en(const int *v, int a, int b, int x) {
	while (a < b) { int m = (a + b) / 2; if (v[m] < x) a = m + 1; else b = m; }
	return v[a] == x;
}

void caer(const Caida *q) {
	int n = q->n;
	double *x = q->x, *p = malloc(sizeof(double) * 3 * n), *v = calloc(3 * n, sizeof(double));
	double h = q->dt / q->sub, ih2 = 1 / (h * h);
	Campo c = {q->sdf, q->o, q->h, q->dim};
	int nh = 1;
	while (nh < 2 * n) nh *= 2;
	int *cab = malloc(sizeof(int) * (nh + 1)), *lis = malloc(sizeof(int) * n), *cel = malloc(sizeof(int) * n);
	int npar = 0, cpar = 64 * n, *par = malloc(sizeof(int) * 2 * cpar);
	double r2 = q->grosor * q->grosor, cg = q->grosor * 1.5;
	for (int f = 0; f < q->pasos; f++) {
		double fr = f > q->pasos * .75 ? q->frena_fin : q->frena, am = exp(-fr * h);
		for (int s = 0; s < q->sub; s++) {
			double t = (f + (double)s / q->sub) * q->dt;
			for (int i = 0; i < n; i++) {
				if (q->w[i] == 0) { memcpy(p + 3 * i, x + 3 * i, 24); continue; }
				double *vi = v + 3 * i;
				vi[2] -= q->g * h;
				double l = sqrt(dot(vi, vi));
				if (l > 3) vi[0] *= 3 / l, vi[1] *= 3 / l, vi[2] *= 3 / l;
				for (int k = 0; k < 3; k++) p[3 * i + k] = x[3 * i + k], x[3 * i + k] += h * vi[k];
			}
			/* lo que mide cada arista */
			for (int j = 0; j < q->ne; j++) {
				int m = j, a = q->e[2 * m], b = q->e[2 * m + 1];
				double d[3], w = q->w[a] + q->w[b];
				if (w == 0) continue;
				resta(d, x + 3 * a, x + 3 * b);
				double l = sqrt(dot(d, d));
				if (l < 1e-9) continue;
				double la = -(l - q->l0[m]) / (w + q->ce[m] * ih2) / l;
				for (int k = 0; k < 3; k++) x[3 * a + k] += q->w[a] * la * d[k], x[3 * b + k] -= q->w[b] * la * d[k];
			}
			for (int j = 0; j < q->nb; j++) {
				int m = j;
				const int *b = q->b + 4 * m;
				const double *K = q->kb + 4 * m;
				double L[3] = {0, 0, 0}, w = 0;
				for (int i = 0; i < 4; i++) {
					w += q->w[b[i]] * K[i] * K[i];
					for (int k = 0; k < 3; k++) L[k] += K[i] * x[3 * b[i] + k];
				}
				double la = -1 / (w + q->cb[m] * ih2);
				for (int i = 0; i < 4; i++) for (int k = 0; k < 3; k++) x[3 * b[i] + k] += q->w[b[i]] * K[i] * la * L[k];
			}
			/* la tela contra sí misma: los que pueden tocarse se buscan cada tanto */
			if (q->grosor > 0) {
				if (s % 5 == 0) {
					memset(cab, 0, sizeof(int) * (nh + 1));
					for (int i = 0; i < n; i++) {
						int a = (int)floor(x[3 * i] / cg), b = (int)floor(x[3 * i + 1] / cg), d = (int)floor(x[3 * i + 2] / cg);
						cel[i] = (int)(((unsigned)a * 92837111u ^ (unsigned)b * 689287499u ^ (unsigned)d * 283923481u) & (nh - 1));
						cab[cel[i]]++;
					}
					for (int i = 0; i < nh; i++) cab[i + 1] += cab[i];
					for (int i = n - 1; i >= 0; i--) lis[--cab[cel[i]]] = i;
					npar = 0;
					for (int i = 0; i < n; i++) {
						int a = (int)floor(x[3 * i] / cg), b = (int)floor(x[3 * i + 1] / cg), d = (int)floor(x[3 * i + 2] / cg);
						for (int da = -1; da < 2; da++) for (int db = -1; db < 2; db++) for (int dd = -1; dd < 2; dd++) {
							int k = (int)(((unsigned)(a + da) * 92837111u ^ (unsigned)(b + db) * 689287499u ^ (unsigned)(d + dd) * 283923481u) & (nh - 1));
							for (int u = cab[k]; u < cab[k + 1]; u++) {
								int j = lis[u];
								if (j <= i) continue;
								double e[3];
								resta(e, x + 3 * i, x + 3 * j);
								if (dot(e, e) > cg * cg || en(q->v1, q->v0[i], q->v0[i + 1], j)) continue;
								int rep = 0;                          /* dos celdas distintas pueden caer en el mismo cajón */
								for (int z = npar - 1; z >= 0 && par[2 * z] == i; z--) if (par[2 * z + 1] == j) { rep = 1; break; }
								if (!rep && npar < cpar) par[2 * npar] = i, par[2 * npar + 1] = j, npar++;
							}
						}
					}
				}
				for (int m = 0; m < npar; m++) {
					int a = par[2 * m], b = par[2 * m + 1];
					double d[3], w = q->w[a] + q->w[b];
					resta(d, x + 3 * a, x + 3 * b);
					double l = dot(d, d);
					if (l >= r2 || l < 1e-16 || w == 0) continue;
					l = sqrt(l);
					double la = .6 * (q->grosor - l) / l / w;
					for (int k = 0; k < 3; k++) {
						x[3 * a + k] += q->w[a] * la * d[k], x[3 * b + k] -= q->w[b] * la * d[k];
						/* y se rozan */
						double va = x[3 * a + k] - p[3 * a + k], vb = x[3 * b + k] - p[3 * b + k], me = (va + vb) / 2;
						if (q->w[a] > 0) x[3 * a + k] += (me - va) * .25;
						if (q->w[b] > 0) x[3 * b + k] += (me - vb) * .25;
					}
				}
			}
			for (int m = 0; m < q->na; m++) {
				int i = q->ai[m];
				if (t < q->a0[m] || q->w[i] == 0) continue;
				double u = fmin(1, (t - q->a0[m]) / fmax(1e-6, q->a1[m] - q->a0[m])), g[3];
				u = u * u * (3 - 2 * u);
				double lim = q->adentro[m] + (q->al[m] - q->adentro[m]) * u, d = campo(&c, x + 3 * i, g);
				if (d > lim) { g[2] = 0; for (int k = 0; k < 3; k++) x[3 * i + k] -= g[k] * fmin(.5 * (d - lim), .002); }
				if (q->az[m] >= 0) { double z = q->az[m] - x[3 * i + 2]; x[3 * i + 2] += fmax(-.0012, fmin(.0012, .25 * z)) * u; }
			}
			/* contra el cuerpo y lo que ya está puesto */
			for (int i = 0; i < n; i++) {
				if (q->w[i] == 0) continue;
				double g[3], d = campo(&c, x + 3 * i, g) - q->separa;
				if (d < 0) {
					double hondo = fmin(-d, q->empuje), dx[3];
					for (int k = 0; k < 3; k++) x[3 * i + k] += g[k] * hondo;
					for (int k = 0; k < 3; k++) dx[k] = x[3 * i + k] - p[3 * i + k];
					double nn = dot(dx, g), ta = 0;
					for (int k = 0; k < 3; k++) dx[k] -= nn * g[k], ta += dx[k] * dx[k];
					ta = sqrt(ta);
					double kf = ta > 1e-12 ? fmin(1, q->roce * hondo / ta) : 0;
					for (int k = 0; k < 3; k++) x[3 * i + k] -= dx[k] * kf;
				}
			}
			for (int i = 0; i < 3 * n; i++) v[i] = (x[i] - p[i]) / h * am;
			/* la tela se frena a sí misma: los vecinos tienden a ir juntos. Mata el temblor y deja caer */
			for (int j = 0; j < q->ne; j++) {
				int a = q->e[2 * j], b = q->e[2 * j + 1];
				if (q->w[a] == 0 || q->w[b] == 0) continue;
				for (int k = 0; k < 3; k++) { double d = (v[3 * a + k] - v[3 * b + k]) * q->viscosa; v[3 * a + k] -= d, v[3 * b + k] += d; }
			}
		}
	}
	free(p), free(v), free(cab), free(lis), free(cel), free(par);
}

/* ---------------------------------------------------------------- pintar triángulos en una imagen
 * uv (m, 3, 2) en píxeles; attr (m, 3, k). quien: el triángulo de cada píxel (-1 donde no hay). */
void triangulos(const double *uv, const float *attr, int m, int k, int W, int H, float *out, int *quien) {
	for (int t = 0; t < m; t++) {
		const double *a = uv + 6 * t, *b = a + 2, *c = a + 4;
		double ar = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]);
		if (fabs(ar) < 1e-12) continue;
		int x0 = (int)fmax(0, ceil(fmin(a[0], fmin(b[0], c[0])) - .5)), x1 = (int)fmin(W - 1, floor(fmax(a[0], fmax(b[0], c[0])) - .5));
		int y0 = (int)fmax(0, ceil(fmin(a[1], fmin(b[1], c[1])) - .5)), y1 = (int)fmin(H - 1, floor(fmax(a[1], fmax(b[1], c[1])) - .5));
		for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
			double px = x + .5, py = y + .5;
			double u = ((b[0] - px) * (c[1] - py) - (c[0] - px) * (b[1] - py)) / ar, w = ((c[0] - px) * (a[1] - py) - (a[0] - px) * (c[1] - py)) / ar, s = 1 - u - w;
			if (u < -1e-9 || w < -1e-9 || s < -1e-9) continue;
			long i = (long)y * W + x;
			quien[i] = t;
			const float *A = attr + (long)3 * k * t;
			for (int j = 0; j < k; j++) out[i * k + j] = (float)(u * A[j] + w * A[k + j] + s * A[2 * k + j]);
		}
	}
}

/* De cada punto al más cercano de los segmentos (m, 2, 2): distancia y recorrido */
void a_segmentos(const float *q, long n, const double *seg, const double *s0, int m, float tope, float *d, float *s) {
	for (long i = 0; i < n; i++) {
		double me = (double)tope * tope, re = 0, x = q[2 * i], y = q[2 * i + 1];
		for (int j = 0; j < m; j++) {
			const double *a = seg + 4 * j;
			double dx = a[2] - a[0], dy = a[3] - a[1], l2 = dx * dx + dy * dy, t = l2 > 0 ? ((x - a[0]) * dx + (y - a[1]) * dy) / l2 : 0;
			t = t < 0 ? 0 : t > 1 ? 1 : t;
			double ex = x - a[0] - t * dx, ey = y - a[1] - t * dy, e = ex * ex + ey * ey;
			if (e < me) me = e, re = s0[j] + t * sqrt(l2);
		}
		d[i] = (float)sqrt(me), s[i] = (float)re;
	}
}

/* ---------------------------------------------------------------- aliviar la malla
 * Junta de a dos puntos vecinos, siempre el que menos cambia la forma (Garland y Heckbert, 1997), y el que queda es uno de los que ya estaban:
 * así su lugar en el molde es exacto. fijo: 0 libre, 1 está en una costura o en un borde (sólo se junta con otro a lo largo de ella), 2 no se toca.
 * tri: índices de los puntos con las costuras pegadas; esq: los mismos triángulos con los puntos del molde. Devuelve cuántos triángulos quedan. */
typedef struct { double c; int a, b, va, vb; } Par;
static void sube(Par *m, int i) { while (i > 0) { int p = (i - 1) / 2; if (m[p].c < m[i].c || (m[p].c == m[i].c && (m[p].a < m[i].a || (m[p].a == m[i].a && m[p].b <= m[i].b)))) break; Par t = m[p]; m[p] = m[i], m[i] = t, i = p; } }
static int menor(const Par *x, const Par *y) { return x->c < y->c || (x->c == y->c && (x->a < y->a || (x->a == y->a && x->b < y->b))); }
static void baja(Par *m, int n, int i) { for (;;) { int k = 2 * i + 1; if (k >= n) return; if (k + 1 < n && menor(m + k + 1, m + k)) k++; if (!menor(m + k, m + i)) return; Par t = m[k]; m[k] = m[i], m[i] = t, i = k; } }
static double error(const double *Q, const double *p) {
	return Q[0] * p[0] * p[0] + 2 * Q[1] * p[0] * p[1] + 2 * Q[2] * p[0] * p[2] + 2 * Q[3] * p[0] + Q[4] * p[1] * p[1] + 2 * Q[5] * p[1] * p[2] + 2 * Q[6] * p[1] + Q[7] * p[2] * p[2] + 2 * Q[8] * p[2] + Q[9];
}
static void plano(double *Q, const double *n, double d, double w) {
	double v[4] = {n[0], n[1], n[2], d};
	int k = 0;
	for (int i = 0; i < 4; i++) for (int j = i; j < 4; j++) Q[k++] += w * v[i] * v[j];
}

int aliviar(int nv, const double *P, int nt, int *tri, int *esq, const int *isla, const double *st, const int *fijo, const double *peso, int meta) {
	double *Q = calloc(10 * nv, sizeof(double));
	int *ver = calloc(nv, sizeof(int)), *cab = malloc(sizeof(int) * nv), *sig = malloc(sizeof(int) * 3 * nt), *vivo = malloc(sizeof(int) * nt);
	int vivos = nt;
	for (int i = 0; i < nv; i++) cab[i] = -1;
	for (int t = 0; t < nt; t++) {
		vivo[t] = 1;
		double ab[3], ac[3], n[3];
		resta(ab, P + 3 * tri[3 * t + 1], P + 3 * tri[3 * t]), resta(ac, P + 3 * tri[3 * t + 2], P + 3 * tri[3 * t]), cruz(n, ab, ac);
		double l = sqrt(dot(n, n));
		for (int k = 0; k < 3; k++) sig[3 * t + k] = cab[tri[3 * t + k]], cab[tri[3 * t + k]] = 3 * t + k;
		if (l < 1e-14) continue;
		for (int k = 0; k < 3; k++) n[k] /= l;
		double d = -dot(n, P + 3 * tri[3 * t]);
		for (int k = 0; k < 3; k++) plano(Q + 10 * tri[3 * t + k], n, d, l * peso[tri[3 * t + k]]);
	}
	/* en los bordes, un plano parado: el contorno de la prenda no se come */
	int cap = 16 * nt + 64, m = 0;
	Par *mo = malloc(sizeof(Par) * cap);
	for (int t = 0; t < nt; t++) for (int k = 0; k < 3; k++) {
		int a = tri[3 * t + k], b = tri[3 * t + (k + 1) % 3];
		if (!fijo[a] || !fijo[b]) continue;
		int otro = 0;
		for (int u = cab[a]; u >= 0; u = sig[u]) if (u / 3 != t) for (int j = 0; j < 3; j++) if (tri[u / 3 * 3 + j] == b) otro = 1;
		if (otro) continue;
		double ab[3], ac[3], n[3], r[3];
		resta(ab, P + 3 * b, P + 3 * a), resta(ac, P + 3 * tri[3 * t + (k + 2) % 3], P + 3 * a), cruz(n, ab, ac), cruz(r, ab, n);
		double l = sqrt(dot(r, r));
		if (l < 1e-14) continue;
		for (int j = 0; j < 3; j++) r[j] /= l;
		double w = 4 * dot(ab, ab), d = -dot(r, P + 3 * a);
		plano(Q + 10 * a, r, d, w), plano(Q + 10 * b, r, d, w);
	}
	/* a se va con b */
#define PONER(A, B) do { if (fijo[A] < 2) { \
	double q_[10], e_[3]; \
	for (int z_ = 0; z_ < 10; z_++) q_[z_] = Q[10 * (A) + z_] + Q[10 * (B) + z_]; \
	resta(e_, P + 3 * (A), P + 3 * (B)); \
	if (m == cap) { mo = realloc(mo, sizeof(Par) * (cap *= 2)); } \
	mo[m] = (Par){fmax(0, error(q_, P + 3 * (B))) + 1e-9 * dot(e_, e_), A, B, ver[A], ver[B]}, sube(mo, m), m++; } } while (0)
	for (int t = 0; t < nt; t++) for (int k = 0; k < 3; k++) { int a = tri[3 * t + k], b = tri[3 * t + (k + 1) % 3]; PONER(a, b); PONER(b, a); }
	while (vivos > meta && m > 0) {
		Par c = mo[0];
		mo[0] = mo[--m];
		baja(mo, m, 0);
		int a = c.a, b = c.b;
		if (ver[a] != c.va || ver[b] != c.vb) continue;
		/* los triángulos de la arista: por cada paño que toca a, tiene que haber uno, para saber adónde va su lugar en el molde */
		int na = 0, nab = 0, de[8], ha[8], np = 0, mal = 0;
		for (int u = cab[a]; u >= 0; u = sig[u]) {
			int t = u / 3;
			if (!vivo[t]) continue;
			na++;
			for (int j = 0; j < 3; j++) if (tri[3 * t + j] == b) {
				nab++;
				int e = esq[u], hay = 0;
				for (int z = 0; z < np; z++) if (de[z] == e) { hay = 1; if (ha[z] != esq[3 * t + j]) mal = 1; }
				if (!hay && np < 8) de[np] = e, ha[np++] = esq[3 * t + j];
			}
		}
		if (!nab) continue;
		if (fijo[a] && (!fijo[b] || mal || !(nab == 1 || np == 2))) continue;      /* por la costura o por el borde, nunca cruzando el paño */
		if (!fijo[a] && nab != 2) continue;
		for (int u = cab[a]; u >= 0 && !mal; u = sig[u]) {
			int t = u / 3, k = u % 3, con = 0;
			if (!vivo[t]) continue;
			int hay = -1;
			for (int z = 0; z < np; z++) if (de[z] == esq[u]) hay = ha[z];
			if (hay < 0) { mal = 1; break; }
			for (int j = 0; j < 3; j++) con |= tri[3 * t + j] == b;
			if (con) continue;
			/* que no se dé vuelta, ni en el cuerpo ni en el molde */
			int x = tri[3 * t + (k + 1) % 3], y = tri[3 * t + (k + 2) % 3];
			double d1[3], d2[3], n0[3], n1[3];
			resta(d1, P + 3 * x, P + 3 * a), resta(d2, P + 3 * y, P + 3 * a), cruz(n0, d1, d2);
			double m0 = fmax(dot(d1, d1), dot(d2, d2));
			resta(d1, P + 3 * x, P + 3 * b), resta(d2, P + 3 * y, P + 3 * b), cruz(n1, d1, d2);
			double l0 = sqrt(dot(n0, n0)), l1 = sqrt(dot(n1, n1));
			if (dot(n0, n1) < .25 * l0 * l1) mal = 1;
			double m1 = fmax(dot(d1, d1), dot(d2, d2));
			if (l1 < .06 * m1 && l1 * m0 < .5 * l0 * m1) mal = 1;           /* ni quede una astilla, salvo que ya lo fuera: una hoja de espada */
			const double *A = st + 2 * hay, *B = st + 2 * esq[3 * t + (k + 1) % 3], *C = st + 2 * esq[3 * t + (k + 2) % 3];
			double g = (B[0] - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (B[1] - A[1]);
			if (g < 1e-9) mal = 1;
		}
		if (mal) continue;
		/* que no queden dos hojas pegadas: los vecinos en común son sólo los de los triángulos que se van */
		int comunes = 0;
		for (int u = cab[a]; u >= 0; u = sig[u]) if (vivo[u / 3]) {
			int x = tri[u / 3 * 3 + (u % 3 + 1) % 3];
			if (x == b) continue;
			for (int w = cab[b]; w >= 0; w = sig[w]) if (vivo[w / 3]) { int hay = 0; for (int j = 0; j < 3; j++) hay |= tri[w / 3 * 3 + j] == x; if (hay) { comunes++; break; } }
		}
		if (comunes > nab) continue;
		int u = cab[a];
		while (u >= 0) {
			int t = u / 3, k = u % 3, s = sig[u];
			if (vivo[t]) {
				int con = 0;
				for (int j = 0; j < 3; j++) con |= tri[3 * t + j] == b;
				if (con) vivo[t] = 0, vivos--;
				else {
					for (int z = 0; z < np; z++) if (de[z] == esq[u]) { esq[u] = ha[z]; break; }
					tri[3 * t + k] = b, sig[u] = cab[b], cab[b] = u;
				}
			}
			u = s;
		}
		cab[a] = -1;
		for (int z = 0; z < 10; z++) Q[10 * b + z] += Q[10 * a + z];
		ver[a]++, ver[b]++;
		for (int w = cab[b]; w >= 0; w = sig[w]) if (vivo[w / 3]) for (int j = 1; j < 3; j++) { int x = tri[w / 3 * 3 + (w % 3 + j) % 3]; PONER(b, x); PONER(x, b); }
	}
	int k = 0;
	for (int t = 0; t < nt; t++) if (vivo[t]) { memmove(tri + 3 * k, tri + 3 * t, 12), memmove(esq + 3 * k, esq + 3 * t, 12); k++; }
	free(Q), free(ver), free(cab), free(sig), free(vivo), free(mo);
	(void)isla;
	return k;
}

/* ---------------------------------------------------------------- ruido de valor en tres dimensiones, de 0 a 1 */
static double azar(long i, long j, long k) {
	long n = (i * 374761393L + j * 668265263L + k * 2147483647L) & 0x7FFFFFFF;
	n = ((n ^ (n >> 13)) * 1274126177L) & 0x7FFFFFFF;
	return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0;
}
void ruido(const float *p, long n, int dim, double escala, int octavas, int semilla, float *out) {
	for (long m = 0; m < n; m++) {
		double r = 0, a = 1, t = 0, e = escala;
		for (int o = 0; o < octavas; o++, a *= .5, e *= 2) {
			double q[3] = {0, 0, 0}, f[3];
			long i[3];
			for (int k = 0; k < 3; k++) {
				q[k] = (k < dim ? p[m * dim + k] : 0) * e + 100.0 + (semilla + o) * 17.31;
				i[k] = (long)floor(q[k]), f[k] = q[k] - i[k];
				f[k] = f[k] * f[k] * f[k] * (f[k] * (f[k] * 6 - 15) + 10);
			}
			double s = 0;
			for (int d = 0; d < (dim > 2 ? 8 : 4); d++)
				s += (d & 1 ? f[0] : 1 - f[0]) * (d & 2 ? f[1] : 1 - f[1]) * (dim > 2 ? (d & 4 ? f[2] : 1 - f[2]) : 1) * azar(i[0] + (d & 1), i[1] + ((d >> 1) & 1), i[2] + (d >> 2));
			r += a * s, t += a;
		}
		out[m] = (float)(r / t);
	}
}

/* Difuminado: tres pasadas de promedio, que se parecen a una campana, contando sólo lo que tiene peso. im (H, W, k), con los bordes repetidos */
void difuminar(float *im, float *w, int H, int W, int k, int r) {
	int M = H > W ? H : W;
	double *ac = malloc(sizeof(double) * (M + 1) * (k + 1));
	for (long i = 0; i < (long)H * W; i++) for (int c = 0; c < k; c++) im[i * k + c] *= w[i];
	for (int v = 0; v < 3; v++) for (int eje = 0; eje < 2; eje++) {
		int N = eje ? W : H, O = eje ? H : W;
		long paso = eje ? 1 : W, salto = eje ? W : 1;
		for (int o = 0; o < O; o++) {
			long b = o * salto;
			for (int c = 0; c <= k; c++) ac[c] = 0;
			for (int i = 0; i < N; i++) {
				long q = b + i * paso;
				for (int c = 0; c < k; c++) ac[(i + 1) * (k + 1) + c] = ac[i * (k + 1) + c] + im[q * k + c];
				ac[(i + 1) * (k + 1) + k] = ac[i * (k + 1) + k] + w[q];
			}
			for (int i = 0; i < N; i++) {
				int a = i - r < 0 ? 0 : i - r, z = i + r + 1 > N ? N : i + r + 1;
				long q = b + i * paso;
				double d = 1.0 / (2 * r + 1);
				for (int c = 0; c < k; c++) im[q * k + c] = (float)((ac[z * (k + 1) + c] - ac[a * (k + 1) + c]) * d);
				w[q] = (float)((ac[z * (k + 1) + k] - ac[a * (k + 1) + k]) * d);
			}
		}
	}
	for (long i = 0; i < (long)H * W; i++) if (w[i] > 1e-6f) for (int c = 0; c < k; c++) im[i * k + c] /= w[i];
	free(ac);
}

/* ---------------------------------------------------------------- un árbol de triángulos: rayos y el punto más cercano */
typedef struct { float lo[3], hi[3]; int a, n; } Nodo;                 /* n > 0: hoja, con n triángulos desde a. Si no, los hijos son a y a + 1 */
typedef struct { Nodo *q; int nq; int *t; double *p; } Arbol;
static _Thread_local const double *_med; static _Thread_local int _eje;      /* por hilo: ceder.py arma varios a la vez */
static int _cmp(const void *x, const void *y) {
	int i = *(const int *)x, j = *(const int *)y;
	double a = _med[3 * i + _eje], b = _med[3 * j + _eje];
	return a < b ? -1 : a > b ? 1 : i - j;
}
static void partir(Arbol *A, int k, int a, int n, const double *med) {
	Nodo *q = A->q + k;
	for (int e = 0; e < 3; e++) q->lo[e] = 1e30f, q->hi[e] = -1e30f;
	double lo[3] = {1e30, 1e30, 1e30}, hi[3] = {-1e30, -1e30, -1e30};
	for (int i = a; i < a + n; i++) for (int e = 0; e < 3; e++) {
		for (int v = 0; v < 3; v++) { float x = (float)A->p[9 * A->t[i] + 3 * v + e]; q->lo[e] = fminf(q->lo[e], x - 1e-7f), q->hi[e] = fmaxf(q->hi[e], x + 1e-7f); }
		lo[e] = fmin(lo[e], med[3 * A->t[i] + e]), hi[e] = fmax(hi[e], med[3 * A->t[i] + e]);
	}
	q->a = a, q->n = n;
	if (n <= 4) return;
	int e = 0;
	for (int i = 1; i < 3; i++) if (hi[i] - lo[i] > hi[e] - lo[e]) e = i;
	_med = med, _eje = e;
	qsort(A->t + a, n, sizeof(int), _cmp);
	int h = A->nq, m = n / 2;
	A->nq += 2;
	q->a = h, q->n = 0;
	partir(A, h, a, m, med), partir(A, h + 1, a + m, n - m, med);
}
void *arbol_nuevo(const double *V, const int *T, int nt) {
	Arbol *A = malloc(sizeof(Arbol));
	A->q = malloc(sizeof(Nodo) * (2 * nt + 2)), A->t = malloc(sizeof(int) * nt), A->p = malloc(sizeof(double) * 9 * nt);
	double *med = malloc(sizeof(double) * 3 * nt);
	for (int i = 0; i < nt; i++) {
		A->t[i] = i;
		for (int v = 0; v < 3; v++) for (int e = 0; e < 3; e++) A->p[9 * i + 3 * v + e] = V[3 * T[3 * i + v] + e];
		for (int e = 0; e < 3; e++) med[3 * i + e] = (A->p[9 * i + e] + A->p[9 * i + 3 + e] + A->p[9 * i + 6 + e]) / 3;
	}
	A->nq = 1;
	partir(A, 0, 0, nt, med);
	free(med);
	return A;
}
void arbol_borrar(void *a) { Arbol *A = a; free(A->q), free(A->t), free(A->p), free(A); }
static double rayo(const Arbol *A, const double *o, const double *d, double lejos) {
	int pila[64], s = 0;
	double mejor = lejos, inv[3];
	for (int e = 0; e < 3; e++) inv[e] = 1 / (fabs(d[e]) < 1e-12 ? 1e-12 : d[e]);
	pila[s++] = 0;
	while (s) {
		const Nodo *q = A->q + pila[--s];
		double a = 0, b = mejor;
		for (int e = 0; e < 3; e++) { double x = (q->lo[e] - o[e]) * inv[e], y = (q->hi[e] - o[e]) * inv[e]; if (x > y) { double z = x; x = y, y = z; } if (x > a) a = x; if (y < b) b = y; }
		if (a > b) continue;
		if (!q->n) { pila[s++] = q->a, pila[s++] = q->a + 1; continue; }
		for (int i = q->a; i < q->a + q->n; i++) {
			const double *p = A->p + 9 * A->t[i];
			double e1[3], e2[3], h[3], w[3], g[3];
			resta(e1, p + 3, p), resta(e2, p + 6, p), cruz(h, d, e2);
			double k = dot(e1, h);
			if (fabs(k) < 1e-16) continue;
			resta(w, o, p);
			double u = dot(w, h) / k;
			if (u < 0 || u > 1) continue;
			cruz(g, w, e1);
			double v = dot(d, g) / k;
			if (v < 0 || u + v > 1) continue;
			double t = dot(e2, g) / k;
			if (t > 0 && t < mejor) mejor = t;
		}
	}
	return mejor;
}
/* Cuánto cielo ve cada punto, con la misma cuenta que piel.oclusion */
void cielo(void *a, const double *P, const double *N, int n, const double *D, int nd, double lejos, double sale, double *out) {
	for (int i = 0; i < n; i++) {
		const double *q = N + 3 * i;
		double r[3] = {0, 0, 1}, t[3], b[3], s = 0;
		if (fabs(q[2]) >= .9) r[0] = 1, r[2] = 0;
		cruz(t, r, q);
		double l = sqrt(dot(t, t));
		for (int e = 0; e < 3; e++) t[e] /= fmax(l, 1e-12);
		cruz(b, q, t);
		double o[3] = {P[3 * i] + q[0] * sale, P[3 * i + 1] + q[1] * sale, P[3 * i + 2] + q[2] * sale};
		for (int k = 0; k < nd; k++) {
			double d[3];
			for (int e = 0; e < 3; e++) d[e] = D[3 * k] * t[e] + D[3 * k + 1] * b[e] + D[3 * k + 2] * q[e];
			double h = rayo(a, o, d, lejos);
			s += h >= lejos ? 1.0 : pow(h / lejos, .6) * .8;
		}
		out[i] = s / nd;
	}
}
void cercanos(void *a, const double *P, int n, int *cual, double *bari) {
	const Arbol *A = a;
	for (int i = 0; i < n; i++) {
		const double *o = P + 3 * i;
		int pila[64], s = 0;
		double mejor = 1e30;
		pila[s++] = 0;
		while (s) {
			const Nodo *q = A->q + pila[--s];
			double d = 0;
			for (int e = 0; e < 3; e++) { double x = o[e] < q->lo[e] ? q->lo[e] - o[e] : o[e] > q->hi[e] ? o[e] - q->hi[e] : 0; d += x * x; }
			if (d >= mejor) continue;
			if (!q->n) { pila[s++] = q->a, pila[s++] = q->a + 1; continue; }
			for (int j = q->a; j < q->a + q->n; j++) {
				const double *p = A->p + 9 * A->t[j];
				double u[3], w[3];
				cercano(o, p, p + 3, p + 6, u);
				for (int e = 0; e < 3; e++) w[e] = o[e] - u[0] * p[e] - u[1] * p[3 + e] - u[2] * p[6 + e];
				double f = dot(w, w);
				if (f < mejor) mejor = f, cual[i] = A->t[j], memcpy(bari + 3 * i, u, 24);
			}
		}
	}
}
