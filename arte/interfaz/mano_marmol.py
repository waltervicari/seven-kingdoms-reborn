"""La mano de la reputación: recorta las dos manos de mármol elegidas (mano_marmol/) y les pone una sombra suave, para que apoyen en la piedra de la barra.
python3 arte/interfaz/mano_marmol.py [CARPETA]. Sin carpeta, las deja en frente3d/arte/interfaz. GPL-3.0-or-later. Parte de 7k-moderno."""
import os, sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter

AQUI = os.path.dirname(os.path.abspath(__file__))
LADO, MARGEN = 448, 22

# el contorno, en puntos de la imagen de 1008x1048; la sombra entre el pulgar y los dedos queda adentro
CONTORNOS = {
	"arriba": [(667,33),(680,46),(678,80),(660,120),(630,158),(595,189),(553,205),(536,235),(503,267),(490,294),(600,334),(740,382),(788,400),(806,415),(814,455),(810,540),(796,590),(798,630),(788,683),
		(750,717),(754,760),(743,813),(710,852),(667,861),(665,885),(638,919),(590,950),(545,954),(500,943),(455,918),(420,942),(385,965),(340,987),(290,994),(240,982),(190,947),(140,911),(92,858),(62,808),(51,760),
		(55,700),(83,640),(127,570),(163,500),(203,430),(273,340),(333,260),(373,207),(442,147),(477,116),(530,101),(600,63)],
	"abajo": [(390,20),(440,24),(520,37),(580,62),(640,97),(695,124),(745,152),(795,190),(836,240),(864,295),(880,345),(886,390),(882,435),(872,480),(848,522),(795,557),(738,603),(688,663),(638,718),(578,778),
		(543,828),(508,862),(450,897),(395,937),(360,943),(320,982),(280,1017),(230,1031),(208,1023),(199,1000),(213,960),(243,900),(283,850),(333,802),(373,770),(390,740),(390,700),(330,698),(290,677),(252,643),
		(233,610),(233,580),(248,530),(264,505),(228,470),(215,430),(183,408),(168,385),(173,350),(190,320),(175,290),(169,240),(173,190),(202,168),(247,152),(277,132),(302,102),(308,72),(342,37)],
}


def curva(p):
	"""Una curva suave por todos los puntos (Catmull-Rom)."""
	n, s = len(p), []
	for i in range(n):
		a, b, c, d = p[i - 1], p[i], p[(i + 1) % n], p[(i + 2) % n]
		for k in range(8):
			t = k / 8
			s.append(tuple(0.5 * (2 * b[e] + (c[e] - a[e]) * t + (2 * a[e] - 5 * b[e] + 4 * c[e] - d[e]) * t * t + (3 * b[e] - a[e] - 3 * c[e] + d[e]) * t ** 3) for e in (0, 1)))
	return s


def forma(cual, tam):
	m = Image.new("L", (tam[0] * 2, tam[1] * 2))
	ImageDraw.Draw(m).polygon([(x * 2, y * 2) for x, y in curva(CONTORNOS[cual])], fill=255)
	return m.resize(tam, Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.2))


def hacer(cual):
	im = Image.open(os.path.join(AQUI, "mano_marmol", cual + ".png")).convert("RGB")
	m = forma(cual, im.size)
	if cual == "abajo":            # el dorso salió quemado: baja los blancos y le devuelve el bulto con una luz desde arriba a la izquierda
		im = im.point([round(v if v < 150 else 150 + (v - 150) * 0.80) for v in range(256)] * 3)
		hondo = m.filter(ImageFilter.GaussianBlur(95))
		corrida = ImageChops.offset(hondo, -70, -80)
		luz = Image.blend(hondo, corrida, 0.75).point([round(255 * min(1.0, 0.60 + 0.52 * v / 255)) for v in range(256)])
		im = ImageChops.multiply(im, Image.merge("RGB", (luz,) * 3))
	canto = ImageChops.multiply(m, m.filter(ImageFilter.GaussianBlur(13))).point([round(255 * min(1.0, 0.42 + 0.72 * v / 255)) for v in range(256)])      # el filo se va para atrás
	im = ImageChops.multiply(im, Image.merge("RGB", (canto,) * 3))
	caja = m.point(lambda v: 255 if v > 8 else 0).getbbox()
	ancho, alto = caja[2] - caja[0], caja[3] - caja[1]
	k = (LADO - 2 * MARGEN) / max(ancho, alto)
	chica = (round(ancho * k), round(alto * k))
	mano, corte = im.crop(caja).resize(chica, Image.LANCZOS), m.crop(caja).resize(chica, Image.LANCZOS)
	en = ((LADO - chica[0]) // 2, (LADO - chica[1]) // 2)
	alfa = Image.new("L", (LADO, LADO))
	alfa.paste(corte, en)
	sombra = ImageChops.lighter(ImageChops.offset(alfa, 9, 11).filter(ImageFilter.GaussianBlur(9)).point(lambda v: round(v * 0.62)), alfa.filter(ImageFilter.GaussianBlur(5)).point(lambda v: round(v * 0.75)))
	sale = Image.new("RGBA", (LADO, LADO), (18, 13, 8, 0))
	sale.putalpha(sombra)
	encima = Image.new("RGBA", (LADO, LADO))
	encima.paste(mano, en)
	encima.putalpha(alfa)
	return Image.alpha_composite(sale, encima)


if __name__ == "__main__":
	a = sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, "../../frente3d/arte/interfaz")
	for cual, nombre in (("arriba", "mano"), ("abajo", "mano_abajo")):
		hacer(cual).save(os.path.join(a, nombre + ".webp"), quality=92, method=6)
