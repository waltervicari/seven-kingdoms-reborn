// Los íconos del minimapa: qué hay en cada foto, y dónde, de qué color y con qué pedazo de la hoja se dibuja cada uno. Es lo que hacen Minimapa3D.foto(), _dibujar_iconos(),
// _chico(), _lugar() y _en_pixeles(); el porqué de cada cuenta está allá, y los nombres son los mismos. Lo que se cambie en uno se cambia en el otro mientras existan los dos:
// «./sk probar rapido» dice si dan distinto. El lado de Godot está en minimapa3d.gd. GPL-3.0-or-later. Parte de 7k-moderno.
use godot::classes::RenderingServer;
use godot::prelude::*;

const MAPA: f32 = 200.0;
const LLENA: f64 = 0.655;
const TIERRA: i32 = 76;
const MAR: i32 = 83;
const ATACA: i32 = 5;

// Los íconos, en el orden de la hoja
const PUEBLO: i32 = 0;
const FUERTE: i32 = 1;
const SEDE: i32 = 2;
const GUARIDA: i32 = 3;
const MINA: i32 = 4;
const PUERTO: i32 = 5;
const BLOQUE: i32 = 6;
const TROPA: i32 = 7;
const BARCO: i32 = 8;
const VUELA: i32 = 9;
const YACIMIENTO: i32 = 10;
const ARO: i32 = 13;

fn mide(que: i32) -> f64 {
    match que {
        PUEBLO => 13.5,
        FUERTE => 13.0,
        SEDE | GUARIDA => 12.5,
        MINA => 11.5,
        PUERTO => 12.0,
        BARCO | VUELA => 11.0,
        _ => 8.5, // YACIMIENTO
    }
}

fn chico(juego: i64, que: i32) -> Option<Vector2> {
    let (x, y) = match (juego, que) {
        (0, PUEBLO) => (10.0, 11.0),
        (0, FUERTE) => (12.0, 12.0),
        (0, SEDE) => (13.0, 13.0),
        (0, GUARIDA) => (12.0, 13.0),
        (1, PUEBLO) => (14.0, 15.0),
        (1, FUERTE) => (16.0, 16.0),
        (1, SEDE) => (17.0, 17.0),
        (1, GUARIDA) => (16.0, 17.0),
        _ => return None,
    };
    Some(Vector2::new(x, y))
}

fn de_edificio(tipo: i32) -> i32 {
    match tipo {
        1 => SEDE,
        5 => FUERTE,
        6 => MINA,
        9 => PUERTO,
        10 => GUARIDA,
        _ => BLOQUE,
    }
}

const BLANCO: Color = Color::from_rgba(1.0, 1.0, 1.0, 1.0);
const NEGRO: Color = Color::from_rgba(0.0, 0.0, 0.0, 1.0);

fn mezclar(a: Color, b: Color, k: f32) -> Color {
    let m = |x: f32, y: f32| x + (y - x) * k;
    Color::from_rgba(m(a.r, b.r), m(a.g, b.g), m(a.b, b.b), m(a.a, b.a))
}

fn v(x: f32, y: f32) -> Vector2 {
    Vector2::new(x, y)
}

fn cuadro(p: Vector2, t: Vector2) -> Rect2 {
    Rect2 { position: p, size: t }
}

fn medio(r: Rect2) -> Vector2 {
    v(r.position.x + r.size.x * 0.5, r.position.y + r.size.y * 0.5)
}

fn crecer(r: Rect2, k: f64) -> Rect2 {
    let k = k as f32;
    cuadro(v(r.position.x - k, r.position.y - k), v(r.size.x + k * 2.0, r.size.y + k * 2.0))
}

fn entre(x: f32, de: f32, a: f32) -> f32 {
    if x < de { de } else if x > a { a } else { x }
}

struct Punto {
    r: Rect2, // en casilleros
    color: Color,
    titila: bool,
    que: i32, // -1: no se dibuja
}

impl Punto {
    /// Dónde y de qué tamaño va, si no es de los chicos: Minimapa3D._lugar()
    fn lugar(&self, lado: f64) -> Rect2 {
        let k = (lado / MAPA as f64) as f32;
        let r = cuadro(self.r.position * k, self.r.size * k);
        let c = medio(r);
        if self.que == BLOQUE || self.que == TROPA {
            let l = LLENA as f32;
            let t = v(r.size.x / l, r.size.y / l);
            return crecer(cuadro(v(c.x - t.x / 2.0, c.y - t.y / 2.0), t), if self.que == TROPA { 1.0 } else { 0.0 });
        }
        let m = mide(self.que);
        let (tope, m) = ((lado - m) as f32, m as f32);
        cuadro(v(entre(c.x - m / 2.0, 0.0, tope), entre(c.y - m / 2.0, 0.0, tope)), v(m, m))
    }
}

/// Un pedido de dibujo: dónde, qué pedazo de la hoja y de qué color
struct Pedido {
    r: Rect2,
    de: Rect2,
    color: Color,
}

struct Pantalla {
    lado: f64,
    escala: f64,
    chicos: i64,
    origen: Vector2,
}

impl Pantalla {
    fn en_pixeles(&self, r: Rect2) -> Rect2 {
        let (e, o) = (self.escala as f32, self.origen);
        let ida = |x: f32, o: f32| ((x + o) * e).round();
        let de = v(ida(r.position.x, o.x), ida(r.position.y, o.y));
        let a = v(ida(r.position.x + r.size.x, o.x), ida(r.position.y + r.size.y, o.y));
        cuadro(v(de.x / e - o.x, de.y / e - o.y), v((a.x - de.x) / e, (a.y - de.y) / e))
    }

    /// Minimapa3D._chico()
    fn chico(&self, q: &Punto, color: Color, van: &mut Vec<Pedido>) -> bool {
        if self.chicos < 0 || matches!(q.que, TROPA | BARCO | VUELA | YACIMIENTO) {
            return false;
        }
        let (l, e) = (self.lado as f32, self.escala as f32);
        let a_puntos = |p: Vector2| v(p.x * l / MAPA, p.y * l / MAPA);
        if q.que == BLOQUE || q.color != BLANCO && matches!(q.que, PUEBLO | MINA | PUERTO) {
            let r = self.en_pixeles(cuadro(a_puntos(q.r.position), a_puntos(q.r.size)));
            let fondo = v(ARO as f32 * 24.0 + 24.0 + 6.0, 128.0 + 6.0);
            let t = v(12.0, 12.0);
            van.push(Pedido { r: crecer(r, 1.0 / self.escala), de: cuadro(v(fondo.x, fondo.y + 24.0), t), color: Color::from_rgba(color.r, color.g, color.b, 0.8) });
            van.push(Pedido { r, de: cuadro(fondo, t), color });
            return true;
        }
        let Some(m) = chico(self.chicos, q.que) else { return false };
        let t = v((m.x + 1.0) / e, (m.y + 1.0) / e);
        let c = a_puntos(medio(q.r));
        let en = v(entre(c.x - m.x / e / 2.0, 0.0, l - t.x), entre(c.y - m.y / e / 2.0, 0.0, l - t.y));
        let de = cuadro(v(q.que as f32 * 24.0 + 1.0, 128.0 + self.chicos as f32 * 24.0 + 1.0), v(m.x + 1.0, m.y + 1.0));
        van.push(Pedido { r: cuadro(self.en_pixeles(cuadro(en, t)).position, t), de, color });
        true
    }
}

/// En qué lugar de cada fila está cada dato: Simulacion.EDIFICIO_*, PUEBLO_*, SITIO_* y UNIDAD_*
#[derive(Default)]
struct Campos {
    edificio: [usize; 8], // cuántos son, tipo, reino, x1, y1, x2, y2, atacado
    pueblo: [usize; 5],   // cuántos son, reino, x1, y1, atacado
    sitio: [usize; 3],    // cuántos son, x, y
    unidad: [usize; 6],   // cuántos son, x, y, movil, reino, acción
}

#[derive(GodotClass)]
#[class(init, base = RefCounted)]
pub struct CuentasMinimapa {
    campos: Campos,
    lado: f64,
    puntos: Vec<Punto>,
    fijos: usize,
    van: Vec<Pedido>,
}

#[godot_api]
impl CuentasMinimapa {
    /// campos: los de Campos, en ese orden
    #[func]
    fn empezar(&mut self, campos: PackedInt32Array, lado: f64) -> bool {
        let c: Vec<usize> = campos.as_slice().iter().map(|v| *v as usize).collect();
        if c.len() != 22 {
            return false;
        }
        self.lado = lado;
        self.campos.edificio.copy_from_slice(&c[..8]);
        self.campos.pueblo.copy_from_slice(&c[8..13]);
        self.campos.sitio.copy_from_slice(&c[13..16]);
        self.campos.unidad.copy_from_slice(&c[16..]);
        true
    }

    /// Lo que hay en esta foto, de abajo para arriba. Devuelve el medio, en puntos de la interfaz, de cada cosa que atacan o ataca
    #[func]
    fn foto(&mut self, edificios: PackedInt32Array, pueblos: PackedInt32Array, sitios: PackedInt32Array, unidades: PackedInt32Array, colores: PackedColorArray) -> PackedVector2Array {
        let colores = colores.as_slice();
        let de = |reino: i32| if reino != 0 { colores.get(reino as usize).copied().unwrap_or(BLANCO) } else { BLANCO };
        let mut puntos = std::mem::take(&mut self.puntos);
        puntos.clear();
        let [cuantos, reino, x1, y1, atacado] = self.campos.pueblo;
        let de_pueblos = |libres: bool, puntos: &mut Vec<Punto>| {
            for f in pueblos.as_slice().chunks_exact(cuantos) {
                if (f[reino] == 0) == libres {
                    puntos.push(Punto { r: cuadro(v(f[x1] as f32, f[y1] as f32), v(4.0, 4.0)), color: de(f[reino]), titila: f[atacado] == 1, que: PUEBLO });
                }
            }
        };
        de_pueblos(true, &mut puntos);
        let mut con_mina: Vec<Rect2> = Vec::new();
        let [cuantos, tipo, reino, x1, y1, x2, y2, atacado] = self.campos.edificio;
        for bloques in [true, false] {
            for f in edificios.as_slice().chunks_exact(cuantos) {
                let que = de_edificio(f[tipo]);
                if (que == BLOQUE) != bloques {
                    continue;
                }
                let desde = v(f[x1] as f32, f[y1] as f32);
                let mut mide = v(f[x2] as f32 - desde.x + 1.0, f[y2] as f32 - desde.y + 1.0);
                if f[reino] == 0 && mide == v(4.0, 4.0) {
                    mide = v(3.0, 3.0);
                }
                let r = cuadro(desde, mide);
                if que == MINA {
                    con_mina.push(r);
                }
                puntos.push(Punto { r, color: de(f[reino]), titila: f[atacado] == 1, que });
            }
        }
        de_pueblos(false, &mut puntos);
        let [cuantos, x, y] = self.campos.sitio;
        for f in sitios.as_slice().chunks_exact(cuantos) {
            let r = cuadro(v((f[x] - 1) as f32, (f[y] - 1) as f32), v(3.0, 3.0));
            let c = medio(r);
            let tapado = con_mina.iter().any(|m| c.x >= m.position.x && c.y >= m.position.y && c.x < m.position.x + m.size.x && c.y < m.position.y + m.size.y);
            puntos.push(Punto { r, color: NEGRO, titila: false, que: if tapado { -1 } else { YACIMIENTO } });
        }
        self.fijos = puntos.len();
        let [cuantos, x, y, movil, reino, accion] = self.campos.unidad;
        for f in unidades.as_slice().chunks_exact(cuantos) {
            let (menos, t, que) = match f[movil] {
                TIERRA => (0.0, 2.0, TROPA),
                MAR => (1.0, 3.0, BARCO),
                _ => (1.0, 3.0, VUELA),
            };
            puntos.push(Punto { r: cuadro(v(f[x] as f32 / 32.0 - menos, f[y] as f32 / 32.0 - menos), v(t, t)), color: de(f[reino]), titila: f[accion] == ATACA, que });
        }
        self.puntos = puntos;
        self.puntos.iter().filter(|q| q.titila).map(|q| if q.que < 0 { medio(q.r) } else { medio(q.lugar(self.lado)) }).collect()
    }

    /// Lo mismo que _dibujar_iconos(), en el lienzo de ese nodo. Se llama desde su aviso de dibujar
    #[func]
    fn dibujar(&mut self, lienzo: Rid, hoja: Rid, destello: bool, escala: f64, chicos: i64, origen: Vector2) {
        self.armar(destello, escala, chicos, origen);
        let mut rs = RenderingServer::singleton();
        for p in &self.van {
            rs.canvas_item_add_texture_rect_region_ex(lienzo, p.r, hoja, p.de).modulate(p.color).done();
        }
    }

    /// Los mismos pedidos en números, para comparar: dónde (4), qué pedazo de la hoja (4) y el color (4)
    #[func]
    fn pedidos(&mut self, destello: bool, escala: f64, chicos: i64, origen: Vector2) -> PackedFloat32Array {
        self.armar(destello, escala, chicos, origen);
        let uno = |r: Rect2| [r.position.x, r.position.y, r.size.x, r.size.y];
        self.van.iter().flat_map(|p| uno(p.r).into_iter().chain(uno(p.de)).chain([p.color.r, p.color.g, p.color.b, p.color.a])).collect()
    }

    /// Los edificios, los pueblos y los sitios, en casilleros: x, y, ancho y alto de cada uno
    #[func]
    fn lugares(&self) -> PackedInt32Array {
        self.puntos[..self.fijos].iter().flat_map(|q| [q.r.position.x, q.r.position.y, q.r.size.x, q.r.size.y].map(|x| x.round() as i32)).collect()
    }
}

impl CuentasMinimapa {
    fn armar(&mut self, destello: bool, escala: f64, chicos: i64, origen: Vector2) {
        let en = Pantalla { lado: self.lado, escala, chicos, origen };
        self.van.clear();
        for q in self.puntos.iter().filter(|q| q.que >= 0) {
            let mut color = if q.color == NEGRO { Color::from_rgba(0.16, 0.15, 0.17, 1.0) } else { q.color };
            if q.titila && destello {
                color = mezclar(color, if color == BLANCO { Color::from_rgba(1.0, 0.45, 0.35, 1.0) } else { BLANCO }, 0.6);
            }
            if !en.chico(q, color, &mut self.van) {
                self.van.push(Pedido { r: q.lugar(self.lado), de: cuadro(v(q.que as f32 * 128.0 + 1.0, 1.0), v(126.0, 126.0)), color });
            }
        }
    }
}
