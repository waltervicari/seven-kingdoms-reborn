// La marca de cada unidad: dónde va en la pantalla, de qué tamaño, y dibujarla cuando cambia. Es lo que hacen MarcasInterfaz._poner_unidades(), _leer(), _dibujar_barra(),
// _dibujar_rango() y _estirar_rango(), y lo que ellas usan de CoronillaInterfaz y de FigurasInterfaz; el porqué de cada cuenta está allá, y los nombres son los mismos. Lo que se cambie
// en uno se cambia en el otro: «./sk probar rapido» avisa. El lado de Godot: guiones/marcas_rapido.gd. GPL-3.0-or-later. Parte de 7k-moderno.
use crate::cuentas::*;
use crate::ubicar::Ubicar;
use godot::classes::rendering_server::CanvasItemTextureFilter;
use godot::classes::{Camera3D, Image, RenderingServer};
use godot::prelude::*;
use std::collections::HashMap;

const TAU: f64 = PI * 2.0;
const TURNOS: i64 = 16;
const CHAPA: f64 = 0.76;
const FIGURA: f64 = 1.06;
const ANCHO: f64 = 44.0; // FigurasInterfaz
const AIRE: f64 = 3.0;
const VUELTAS: usize = 16;
const AL_ANDAR: f64 = 0.032;
const NEGRO: Color = Color::from_rgba(0.05, 0.035, 0.02, 0.9);
const FILETE: Color = Color::from_rgba(0.72, 0.58, 0.31, 1.0);
const HUECO: Color = Color::from_rgba(0.09, 0.075, 0.06, 1.0);
const BRILLO: Color = Color::from_rgba(1.0, 1.0, 1.0, 0.26);
const MAL_HERIDA: f64 = 0.66;
const MUERE: i32 = 8;
const LIDERAZGO: i32 = 2;
const POR_OTRO: usize = 15;
// Los íconos, en el orden de marcas_rapido.gd
const REY: usize = 1;
const GENERAL: usize = 2;
const ESPIA: usize = 3;
const SOLDADO: usize = 4;

fn por3(v: Vector3, k: f64) -> Vector3 {
    let k = k as f32;
    Vector3::new(v.x * k, v.y * k, v.z * k)
}

fn punto(a: Vector3, b: Vector3) -> f64 {
    (a.x * b.x + a.y * b.y + a.z * b.z) as f64
}

/// v.rotated(Vector3.UP, a)
fn girado(v: Vector3, a: f64) -> Vector3 {
    let (s, c) = ((a as f32).sin(), (a as f32).cos());
    Vector3::new(c * v.x + 0.0 * v.y + s * v.z, v.y, -s * v.x + 0.0 * v.y + c * v.z)
}

/// Los dos dibujos de una marca: la barra de vida, y de ella cuelga el rango
struct Lienzo {
    dibujo: Rid,
    rango: Rid,
}

impl Lienzo {
    fn nuevo(rs: &mut Gd<RenderingServer>, capa: Rid) -> Self {
        let (dibujo, rango) = (rs.canvas_item_create(), rs.canvas_item_create());
        rs.canvas_item_set_parent(dibujo, capa);
        rs.canvas_item_set_parent(rango, dibujo);
        rs.canvas_item_set_default_texture_filter(rango, CanvasItemTextureFilter::LINEAR_WITH_MIPMAPS);
        Self { dibujo, rango }
    }
}

impl Drop for Lienzo {
    fn drop(&mut self) {
        let mut rs = RenderingServer::singleton();
        rs.free_rid(self.rango);
        rs.free_rid(self.dibujo);
    }
}

struct Marca {
    lienzo: Option<Lienzo>, // None si sólo se compara
    foto: i64,
    viva: bool,
    herida: bool,
    vida: f64,
    de_mas: f64,
    icono: usize,
    lado: f64,
    color: Color,
    con_barra: bool,
    con_rango: bool,
    va_barra: f64,
    va_rango: f64,
    talla_barra: f64,
    talla_rango: f64,
    sobre: f64,
    claro: f64,
    se_ve: bool,
    lugar: Vector2,
    orden: i64,
    vuelta: i64,
}

/// De un cuerpo: los puntos que pueden ser el más alto. CoronillaInterfaz
struct Cabeza {
    puntas: Vec<Vector3>,
    de_cada: Vec<(i32, Vec<Vector3>)>, // la columna de su hueso en la imagen
    parada: [Option<Vector3>; VUELTAS],
    huesos: Gd<Image>,
    alto: i64, // el de la imagen
}

impl Cabeza {
    fn la_mas_alta(&self, arriba: Vector3, rumbo: f64) -> Vector3 {
        let d = girado(arriba, -rumbo);
        let (mut va, mut r) = (f64::NEG_INFINITY, Vector3::ZERO);
        for q in &self.puntas {
            let x = punto(d, *q);
            if x > va {
                (va, r) = (x, *q);
            }
        }
        girado(r, rumbo)
    }

    fn ahora(&self, fila: Option<f64>, rumbo: f64, talla: f64, arriba: Vector3) -> f64 {
        let Some(fila) = fila else { return 0.0 };
        let y = ((fila + 0.5) as i64).clamp(0, self.alto - 1) as i32;
        let d = girado(arriba, -rumbo);
        let mut va = 0.0f64;
        for (k, puntos) in &self.de_cada {
            let mut q = Vector3::ZERO;
            let mut medio = 0.0;
            for (e, de) in [d.x, d.y, d.z].into_iter().enumerate() {
                let c = self.huesos.get_pixel(k + e as i32, y);
                q += Vector3::new(c.r * de, c.g * de, c.b * de);
                medio += c.a as f64 * de as f64;
            }
            for p in puntos {
                va = va.max(medio + punto(q, *p));
            }
        }
        va * talla
    }
}

/// Alguien a la vista, en este cuadro
struct Quien {
    id: i64,
    lugar: Vector3,
    pies: Vector3,
    alto: f64,
    cuerpo: Option<usize>, // si es una persona ya vestida
    rumbo: f64,
    corre: Vector2,
    clip: usize,
    t: f64,
    talla: f64,
}

struct Figura {
    rid: Rid,
    alto: f64, // por cada punto de ancho
    color: Color,
}

/// En qué lugar de su fila está cada dato, en el orden de marcas_rapido.gd
#[derive(Default, Clone, Copy)]
struct Campos {
    son: usize,
    id: usize,
    accion: usize,
    vida: usize,
    vida_max: usize,
    rango: usize,
    espia: usize,
    oficio: usize,
    propia: usize,
    reino: usize,
}

/// Los colores de TemaInterfaz.de_vida(): verde, amarillo, rojo
type DeVida = [Color; 3];

#[derive(GodotClass)]
#[class(init, base = RefCounted)]
pub struct Marcas {
    campos: Campos,
    manda: bool,
    #[init(val = Rid::Invalid)]
    capa: Rid,
    figuras: Vec<Figura>, // el esmalte, el aro y los íconos
    #[init(val = [Color::BLACK; 3])]
    de_vida: DeVida,
    marcas: HashMap<i64, Marca>,
    cabezas: HashMap<usize, Cabeza>,
    unidades: PackedInt32Array,
    fila: HashMap<i64, usize>,
    colores: Vec<Color>,
    foto: i64,
    arriba: Vector3,
    quienes: Vec<Quien>,
    con_vida: Vec<i64>,
    en_grupo: Vec<i64>,
}

#[godot_api]
impl Marcas {
    /// campos: ver Campos. capa: de dónde cuelgan. manda: si dibuja, o sólo hace la cuenta para comparar. de_vida: verde, amarillo y rojo
    #[func]
    fn empezar(&mut self, campos: PackedInt32Array, capa: Rid, manda: bool, de_vida: PackedColorArray) {
        let c: Vec<usize> = campos.as_slice().iter().map(|v| *v as usize).collect();
        self.campos = Campos { son: c[0], id: c[1], accion: c[2], vida: c[3], vida_max: c[4], rango: c[5], espia: c[6], oficio: c[7], propia: c[8], reino: c[9] };
        self.capa = capa;
        self.manda = manda;
        self.de_vida.copy_from_slice(de_vida.as_slice());
    }

    /// El esmalte, el aro y después los íconos: su imagen, cuánto mide de alto por punto de ancho, y su color
    #[func]
    fn sumar_figura(&mut self, rid: Rid, alto: f64, color: Color) {
        self.figuras.push(Figura { rid, alto, color });
    }

    /// Lo que CoronillaInterfaz leyó de un cuerpo. son: de cada hueso, su columna y cuántos puntos
    #[func]
    fn sumar_cabeza(&mut self, cuerpo: i64, puntas: PackedVector3Array, son: PackedInt32Array, huesos: Gd<Image>) {
        let puntas = puntas.to_vec();
        let mut desde = 0;
        let de_cada = son.as_slice().chunks_exact(2).map(|s| {
            let suyos = puntas[desde..desde + s[1] as usize].to_vec();
            desde += s[1] as usize;
            (s[0], suyos)
        });
        let de_cada = de_cada.collect();
        let alto = huesos.get_height() as i64;
        self.cabezas.insert(cuerpo as usize, Cabeza { puntas, de_cada, parada: [None; VUELTAS], huesos, alto });
    }

    /// Lo último que se leyó de la partida. numero: el de la foto; con uno nuevo, se vuelve a mirar qué lleva cada una. colores: por reino
    #[func]
    fn foto(&mut self, u: PackedInt32Array, colores: PackedColorArray, numero: i64) {
        self.fila.clear();
        self.fila.extend(u.as_slice().chunks_exact(self.campos.son).enumerate().map(|(i, f)| (f[self.campos.id] as i64, i * self.campos.son)));
        self.unidades = u;
        self.colores = colores.to_vec();
        self.foto = numero;
    }

    /// Los que se ven en este cuadro, antes de cuadro(). ubicar: de ahí salen las personas en pie, o null si vienen todos en otros: id, lugar, pies, alto, cuerpo (-1, ninguno), rumbo,
    /// corre, clip, t, talla. Devuelve el primero que no se sabe hasta dónde le llega la cabeza, o -1
    #[func]
    fn juntar(&mut self, ubicar: Option<Gd<Ubicar>>, otros: PackedFloat64Array, con_vida: PackedInt64Array, en_grupo: PackedInt64Array, siempre: bool, camara: Gd<Camera3D>) -> i64 {
        let q = &mut self.quienes;
        q.clear();
        if let Some(u) = &ubicar {
            q.extend(u.bind().a_la_vista().map(|v| Quien {
                id: v.id,
                lugar: v.lugar,
                pies: v.asoma.unwrap_or(v.lugar),
                alto: 1.0,
                cuerpo: v.vestido.then_some(v.cuerpo),
                rumbo: v.rumbo,
                corre: v.corre,
                clip: v.clip,
                t: v.t,
                talla: v.talla,
            }));
        }
        let v3 = |f: &[f64]| Vector3::new(f[0] as f32, f[1] as f32, f[2] as f32);
        q.extend(otros.as_slice().chunks_exact(POR_OTRO).map(|f| Quien {
            id: f[0] as i64,
            lugar: v3(&f[1..]),
            pies: v3(&f[4..]),
            alto: f[7],
            cuerpo: (f[8] >= 0.0).then_some(f[8] as usize),
            rumbo: f[9],
            corre: Vector2::new(f[10] as f32, f[11] as f32),
            clip: f[12] as usize,
            t: f[13],
            talla: f[14],
        }));
        self.con_vida.clear();
        self.con_vida.extend_from_slice(con_vida.as_slice());
        self.con_vida.sort_unstable();
        self.en_grupo.clear();
        self.en_grupo.extend_from_slice(en_grupo.as_slice());
        self.en_grupo.sort_unstable();
        for s in &self.quienes {
            if s.cuerpo.is_none_or(|c| self.cabezas.contains_key(&c)) {
                continue;
            }
            let Some(l) = self.leer(s.id) else { continue };
            let elegida = self.con_vida.binary_search(&s.id).is_ok();
            if (l.vida < 0.995 || elegida || l.icono != 0 && siempre) && !camara.is_position_behind(s.lugar) {
                return s.id;
            }
        }
        -1
    }

    /// k: la pantalla (x, y, ancho, alto), y talla, va_vida, de_rango, va_jefe, va_tropa, claro, siempre, delta y vuelta, los de _poner_unidades()
    #[func]
    fn cuadro(&mut self, k: PackedFloat64Array, camara: Gd<Camera3D>, ubicar: Gd<Ubicar>) {
        let k = k.as_slice();
        let pantalla = [k[0] as f32, k[1] as f32, k[0] as f32 + k[2] as f32, k[1] as f32 + k[3] as f32];
        let (talla, va_vida, de_rango, va_jefe, va_tropa, claro, siempre, delta, vuelta) = (k[4], k[5], k[6], k[7], k[8], k[9], k[10] != 0.0, k[11], k[12] as i64);
        let mut rs = RenderingServer::singleton();
        let ubicar = ubicar.bind();
        // CoronillaInterfaz.mirar()
        let base = camara.get_global_basis();
        let ojo = camara.get_global_position();
        let [x, y, z] = base.rows;
        let (arriba, adelante) = (Vector3::new(x.y, y.y, z.y), Vector3::new(-x.z, -y.z, -z.z));
        let va = arriba - self.arriba;
        if (va.x * va.x + va.y * va.y + va.z * va.z) as f64 > 1e-7 {
            for c in self.cabezas.values_mut() {
                c.parada = [None; VUELTAS];
            }
        }
        self.arriba = arriba;
        let mut orden = 0;
        let quienes = std::mem::take(&mut self.quienes);
        for s in &quienes {
            if !self.marcas.contains_key(&s.id) {
                let lienzo = self.manda.then(|| Lienzo::nuevo(&mut rs, self.capa));
                self.marcas.insert(s.id, Marca::nueva(lienzo));
            }
            let leida = if self.marcas[&s.id].foto != self.foto { Some(self.leer(s.id)) } else { None };
            let m = self.marcas.get_mut(&s.id).unwrap();
            m.vuelta = vuelta;
            if let Some(l) = leida {
                m.foto = self.foto;
                m.viva = l.is_some();
                if let Some(l) = l {
                    if l.vida != m.vida {
                        m.talla_barra = 0.0;
                    }
                    if l.icono != m.icono || l.color != m.color {
                        m.talla_rango = 0.0;
                    }
                    m.vida = l.vida;
                    m.herida = l.vida < 0.995;
                    m.icono = l.icono;
                    m.lado = l.lado;
                    m.color = l.color;
                }
            }
            let elegida = self.con_vida.binary_search(&s.id).is_ok();
            let con_barra = m.herida || elegida;
            let con_rango = m.icono != 0 && (siempre || elegida) && (m.lado > 20.0 || m.vida <= MAL_HERIDA || self.en_grupo.binary_search(&s.id).is_err());
            let mut p = NINGUN_LADO;
            if m.viva && (con_barra || con_rango) && !camara.is_position_behind(s.lugar) {
                if let Some((cuerpo, c)) = s.cuerpo.and_then(|n| Some((n, self.cabezas.get_mut(&n)?))) {
                    let mut pies = s.pies + Vector3::new(s.corre.x, 0.0, s.corre.y);
                    let medio = camara.unproject_position(pies + Vector3::UP).x;
                    if m.lado <= 20.0 {
                        let k = ((s.rumbo / TAU * VUELTAS as f64).round() as i64).rem_euclid(VUELTAS as i64) as usize;
                        let suya = match c.parada[k] {
                            Some(v) => v,
                            None => c.la_mas_alta(arriba, TAU * k as f64 / VUELTAS as f64) + por3(arriba, AL_ANDAR),
                        };
                        c.parada[k] = Some(suya);
                        pies += por3(suya, s.talla);
                    } else {
                        let va = pies - ojo;
                        let suyo = arriba - por3(adelante, punto(arriba, va) / punto(adelante, va));
                        let punta = por3(c.la_mas_alta(suyo, s.rumbo), s.talla);
                        let de_mas = (c.ahora(ubicar.fila(cuerpo, s.clip, s.t), s.rumbo, s.talla, suyo) - punto(punta, suyo)).max(0.0);
                        m.de_mas = lerp(m.de_mas, de_mas, 1.0 - (-delta * if de_mas > m.de_mas { 25.0 } else { 4.0 }).exp());
                        pies += punta + por3(arriba, m.de_mas);
                    }
                    p = Vector2::new(medio, camara.unproject_position(pies).y);
                } else {
                    p = camara.unproject_position(s.pies + por3(Vector3::UP, s.alto));
                }
            }
            let se_ve = p.x >= pantalla[0] && p.y >= pantalla[1] && p.x < pantalla[2] && p.y < pantalla[3];
            if se_ve != m.se_ve {
                m.se_ve = se_ve;
                if let Some(l) = &m.lienzo {
                    rs.canvas_item_set_visible(l.dibujo, se_ve);
                }
            }
            if !se_ve {
                continue;
            }
            p.y = (p.y as f64 - AIRE) as f32;
            if con_barra != m.con_barra {
                m.con_barra = con_barra;
                m.talla_barra = 0.0;
                m.talla_rango = 0.0;
            }
            if con_rango != m.con_rango {
                m.con_rango = con_rango;
                if let Some(l) = &m.lienzo {
                    rs.canvas_item_set_visible(l.rango, con_rango);
                }
            }
            let jefe = m.lado > 20.0;
            m.va_barra = if elegida { talla } else { va_vida };
            m.va_rango = if elegida { de_rango } else if jefe { va_jefe } else { va_tropa };
            let tapa = if elegida || jefe { 1.0 } else { claro };
            if tapa != m.claro {
                m.claro = tapa;
                if let Some(l) = &m.lienzo {
                    rs.canvas_item_set_modulate(l.rango, Color::from_rgba(1.0, 1.0, 1.0, tapa as f32));
                }
            }
            if m.talla_barra != m.va_barra {
                m.dibujar_barra(&mut rs, &self.de_vida);
            }
            if (m.talla_rango != m.va_rango || m.sobre != m.va_barra) && (m.icono != 0 || m.talla_rango == 0.0) {
                if m.talla_rango == 0.0 || (m.orden + vuelta) % TURNOS == 0 {
                    m.dibujar_rango(&mut rs, &self.figuras);
                } else {
                    m.estirar_rango(&mut rs);
                }
            }
            if p != m.lugar {
                m.lugar = p;
                if let Some(l) = &m.lienzo {
                    rs.canvas_item_set_transform(l.dibujo, corrido(1.0, p));
                }
            }
            if m.orden <= orden {
                m.orden = orden + 1;
                if let Some(l) = &m.lienzo {
                    rs.canvas_item_set_draw_index(l.dibujo, m.orden as i32);
                }
            }
            orden = m.orden;
        }
        self.quienes = quienes;
        self.marcas.retain(|_, m| m.vuelta == vuelta);
    }

    /// Cómo quedó cada una, para comparar y para las pruebas: MarcasRapido.CAMPOS números de cada una
    #[func]
    fn estado(&self) -> PackedFloat64Array {
        let b = |v: bool| v as i32 as f64;
        let mut r = Vec::with_capacity(self.marcas.len() * 21);
        for (id, m) in &self.marcas {
            r.extend([*id as f64, b(m.se_ve), b(m.viva), b(m.herida), m.vida, m.icono as f64, m.lado, m.color.r as f64, m.color.g as f64, m.color.b as f64, b(m.con_barra), b(m.con_rango)]);
            r.extend([m.va_barra, m.va_rango, m.talla_barra, m.talla_rango, m.sobre, m.claro, m.lugar.x as f64, m.lugar.y as f64, m.de_mas]);
        }
        r.into()
    }

    #[func]
    fn cuantas(&self) -> i64 {
        self.marcas.len() as i64
    }
}

struct Leida {
    vida: f64,
    icono: usize,
    lado: f64,
    color: Color,
}

impl Marcas {
    /// _leer(): qué lleva. None si ya no está, o cae
    fn leer(&self, id: i64) -> Option<Leida> {
        let k = self.campos;
        let f = &self.unidades.as_slice()[*self.fila.get(&id)?..];
        if f[k.accion] == MUERE {
            return None;
        }
        let (icono, lado) = match f[k.rango] {
            2 => (REY, 30.0),
            1 => (GENERAL, 25.0),
            _ if f[k.espia] != 0 => (ESPIA, 19.0),
            _ if f[k.oficio] == LIDERAZGO => (SOLDADO, 18.0),
            _ if f[k.propia] != 0 => match f[k.oficio] {
                1 => (5, 17.0),
                3 => (6, 17.0),
                4 => (7, 17.0),
                5 => (8, 17.0),
                _ => (0, 0.0),
            },
            _ => (0, 0.0),
        };
        Some(Leida { vida: f[k.vida] as f64 / (f[k.vida_max] as f64).max(1.0), icono, lado, color: self.colores.get(f[k.reino] as usize).copied().unwrap_or(self.colores[0]) })
    }
}

fn corrido(k: f64, a: Vector2) -> Transform2D {
    let k = k as f32;
    Transform2D { a: Vector2::new(k, 0.0), b: Vector2::new(0.0, k), origin: a }
}

fn agrandado(r: Rect2, g: f32) -> Rect2 {
    Rect2::new(Vector2::new(r.position.x - g, r.position.y - g), Vector2::new(r.size.x + g * 2.0, r.size.y + g * 2.0))
}

impl Marca {
    fn nueva(lienzo: Option<Lienzo>) -> Self {
        Self {
            lienzo,
            foto: -1,
            viva: false,
            herida: false,
            vida: 0.0,
            de_mas: 0.0,
            icono: 0,
            lado: 0.0,
            color: Color::BLACK,
            con_barra: false,
            con_rango: true,
            va_barra: 0.0,
            va_rango: 0.0,
            talla_barra: 0.0,
            talla_rango: 0.0,
            sobre: 0.0,
            claro: 1.0,
            se_ve: true,
            lugar: NINGUN_LADO,
            orden: 0,
            vuelta: 0,
        }
    }

    fn dibujar_barra(&mut self, rs: &mut Gd<RenderingServer>, de_vida: &DeVida) {
        self.talla_barra = self.va_barra;
        let Some(l) = &self.lienzo else { return };
        rs.canvas_item_clear(l.dibujo);
        if self.con_barra {
            let medio = Vector2::new(0.0, (-2.5 * self.va_barra - 2.0) as f32);
            let (ancho, alto) = (40.0 * self.va_barra, 5.0 * self.va_barra + 1.0);
            let lado = Vector2::new(ancho as f32, alto as f32);
            let r = Rect2::new(Vector2::new(medio.x - lado.x / 2.0, medio.y - lado.y / 2.0), lado);
            rs.canvas_item_add_rect(l.dibujo, agrandado(r, 2.5), NEGRO);
            rs.canvas_item_add_rect(l.dibujo, agrandado(r, 1.5), FILETE);
            rs.canvas_item_add_rect(l.dibujo, agrandado(r, 0.5), HUECO);
            let lleno = ancho * self.vida.clamp(0.04, 1.0);
            let color = de_vida[if self.vida > 0.66 { 0 } else if self.vida > 0.33 { 1 } else { 2 }];
            rs.canvas_item_add_rect(l.dibujo, Rect2::new(r.position, Vector2::new(lleno as f32, alto as f32)), color);
            rs.canvas_item_add_rect(l.dibujo, Rect2::new(r.position, Vector2::new(lleno as f32, (alto * 0.4) as f32)), BRILLO);
        }
    }

    fn dibujar_rango(&mut self, rs: &mut Gd<RenderingServer>, figuras: &[Figura]) {
        self.talla_rango = self.va_rango;
        self.sobre = self.va_barra;
        let Some(l) = &self.lienzo else { return };
        rs.canvas_item_clear(l.rango);
        if self.icono == 0 {
            return;
        }
        let y = if self.con_barra { -(5.0 * self.va_barra + 5.0) } else { 0.0 } as f32;
        let lado = self.lado * self.va_rango;
        let c = Vector2::new(0.0, y - (lado * CHAPA) as f32);
        let chapa = agrandado(Rect2::new(c, Vector2::ZERO), (lado * CHAPA) as f32);
        rs.canvas_item_add_texture_rect_ex(l.rango, chapa, figuras[0].rid).modulate(self.color).done();
        rs.canvas_item_add_texture_rect(l.rango, chapa, figuras[1].rid);
        let f = &figuras[1 + self.icono];
        let m = por(por(Vector2::new(1.0, f.alto as f32), lado * FIGURA), ANCHO);
        let m = Vector2::new(m.x / 40.0, m.y / 40.0);
        rs.canvas_item_add_texture_rect_ex(l.rango, Rect2::new(Vector2::new(c.x - m.x / 2.0, c.y - m.y / 2.0), m), f.rid).modulate(f.color).done();
        rs.canvas_item_set_transform(l.rango, Transform2D::IDENTITY);
    }

    fn estirar_rango(&self, rs: &mut Gd<RenderingServer>) {
        let Some(l) = &self.lienzo else { return };
        let k = self.va_rango / self.talla_rango;
        let y = if self.con_barra { k * (5.0 * self.sobre + 5.0) - (5.0 * self.va_barra + 5.0) } else { 0.0 };
        rs.canvas_item_set_transform(l.rango, corrido(k, Vector2::new(0.0, y as f32)));
    }
}
