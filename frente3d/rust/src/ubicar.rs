// Dónde se ve cada persona en este cuadro, en qué pose, y la fila que va a la placa. Es lo que hacen Entidades3D.dibujar(), _poner_ser() y _poner_soldado(), Gestos entero y
// Pelea3D.sacudida(), para las personas en pie; el porqué de cada cuenta está allá. Los nombres son los mismos. Lo que se cambie en uno se cambia en el otro mientras existan los
// dos: «./sk probar rapido» dice si dan distinto, en qué cuadro y en quién. El lado de Godot: guiones/ubicar_rapido.gd. GPL-3.0-or-later. Parte de 7k-moderno.
use crate::cuentas::*;
use godot::prelude::*;
use std::collections::HashMap;

const POR_UNO: usize = 20;
const FPS: f64 = 30.0;
const CUADRO: f64 = 1.0 / 12.0;
const MITAD: f64 = 100.0;
const PACIENCIA: i64 = 3;
const ASIENTO: f64 = 0.10;
const DEMORA: f64 = 0.075;
const GIRA: f64 = 12.0;
const GIRA_TOPE: f64 = 8.0;
const GIRA_ALTO: f64 = 21.0;
const TUERCE: f64 = 1.2;
const PLANTADO: f64 = 0.27;
const ENTRE_ESPERAS: f64 = 0.85;
const POR_CICLO: f64 = 0.75;
const DURA: f64 = 0.45;
const TIEMBLA: f64 = 0.070;
const CORRE_HERIDO: f64 = 0.115;

const MARCHA: i32 = 3;
const ATACA: i32 = 5;
const PLAYA: i32 = 7;
const MUERE: i32 = 8;
const L_GUARDIA: i32 = 3;

const FIJOS: [&str; 15] = ["", "quieto", "quieto_2", "quieto_3", "caminar", "avanzar", "guardia", "guardia_2", "atacar_1", "atacar_2", "ballesta", "ballesta_2", "ballesta_3", "caminar_joven", "caminar_mayor"];
const QUIETO: usize = 1;
const CAMINAR: usize = 4;
const AVANZAR: usize = 5;
const G_GUARDIA: usize = 6;
const GUARDIA_2: usize = 7;
const ATACAR_1: usize = 8;
const ATACAR_2: usize = 9;
const BALLESTA: usize = 10;
const ESPERAS: [usize; 4] = [QUIETO, 2, QUIETO, 3];

/// Lo que se sabe de un movimiento por cómo se llama
struct Nombre {
    es: String,
    anda: bool,
    quieto: bool,
    ataca: bool,
    ladeado: bool,
    tarda: f64,
}

impl Nombre {
    fn nuevo(n: &str) -> Self {
        let tarda = match n.split('_').next().unwrap_or("") {
            "quieto" => 0.42,
            "caminar" => 0.28,
            "avanzar" => 0.26,
            "guardia" | "atacar" | "ballesta" => 0.24,
            "sigue" => 0.12,
            "cubrirse" | "golpeado" => 0.10,
            "morir" => 0.14,
            _ => 0.20,
        };
        Self { es: n.into(), anda: n.starts_with("caminar") || n == "avanzar", quieto: n.starts_with("quieto"), ataca: n.starts_with("atacar"), ladeado: n.ends_with("_l"), tarda }
    }
}

struct Cuerpo {
    clips: Vec<Option<(f64, f64, bool)>>,
    tallas: Vec<f64>,
    caminan: Vec<usize>,
    pasos: Vec<f64>,
    con_heridas: bool,
    capacidad: usize,
    filas: Vec<f32>,
    quienes: Vec<usize>,
}

/// Un movimiento que se está yendo, o el que manda
#[derive(Clone, Copy)]
struct Pose {
    anda: bool,
    vuelve: bool,
    desde: f64,
    dura: f64,
    t: f64,
}

const SIN_POSE: Pose = Pose { anda: false, vuelve: false, desde: 0.0, dura: 1.0, t: 0.0 };

impl Pose {
    fn sigue(&mut self, d: f64, anduvo: f64) {
        self.t = if self.anda {
            fposmod(self.t + anduvo * self.dura, self.dura)
        } else if self.vuelve {
            fposmod(self.t + d, self.dura)
        } else {
            (self.t + d).min(self.dura)
        };
    }
}

struct Gesto {
    rumbo: f64,
    quieto_en: Vector2,
    quieto_hacia: f64,
    corre: Vector2,
    mira: f64,
    sin_mezclar: bool,
    de: usize, // su cuerpo + 1; 0, ninguno
    talla: f64,
    camina: usize,
    paso_suyo: f64,
    azar: f64,
    nuevo: bool,
    donde: Vector2,
    alto: f64,
    gira: f64,
    gira_alto: f64,
    fase: f64,
    paso: f64,
    anduvo: f64,
    clip: usize,
    p0: Pose,
    p1: Pose,
    p2: Pose,
    hecho: f64,
    ritmo: f64,
    hecho1: f64,
    ritmo1: f64,
    arranca: bool,
    rapido: bool,
    zurdo: bool,
    hasta: f64,
    espera: usize,
    veces: i64,
    reposa: bool,
    lento: f64,
    girado: f64,
    co: f64,
    se: f64,
}

fn suave(x: f64) -> f64 {
    if x >= 1.0 { 1.0 } else { x * x * (3.0 - 2.0 * x) }
}

fn de_suave(y: f64) -> f64 {
    0.5 - ((1.0 - 2.0 * y).clamp(-1.0, 1.0).asin() / 3.0).sin()
}

impl Gesto {
    fn nuevo(azar: f64) -> Self {
        Self {
            rumbo: 0.0,
            quieto_en: NINGUN_LADO,
            quieto_hacia: 0.0,
            corre: por(Vector2::new(((azar * 31.7) % 1.0 - 0.5) as f32, ((azar * 57.3) % 1.0 - 0.5) as f32), 0.16),
            mira: ((azar * 83.1) % 1.0 - 0.5) * 0.22,
            sin_mezclar: false,
            de: 0,
            talla: 1.0,
            camina: CAMINAR,
            paso_suyo: 0.75,
            azar,
            nuevo: true,
            donde: Vector2::ZERO,
            alto: 0.0,
            gira: 0.0,
            gira_alto: 0.0,
            fase: azar,
            paso: 0.75,
            anduvo: 0.0,
            clip: 0,
            p0: SIN_POSE,
            p1: SIN_POSE,
            p2: SIN_POSE,
            hecho: 1.0,
            ritmo: 5.0,
            hecho1: 1.0,
            ritmo1: 5.0,
            arranca: false,
            rapido: false,
            zurdo: false,
            hasta: -1.0,
            espera: 0,
            veces: (azar * 97.0) as i64,
            reposa: false,
            lento: 0.52 + 0.20 * azar,
            girado: f64::INFINITY,
            co: 0.0,
            se: 0.0,
        }
    }

    fn perder(&mut self) {
        self.nuevo = true;
        self.quieto_en = NINGUN_LADO;
    }

    fn seguir(&mut self, p: Vector2, hacia: f64, delta: f64, pasa: f64) -> Vector2 {
        if self.nuevo {
            self.donde = p;
            self.rumbo = hacia;
            self.alto = hacia;
            self.gira = 0.0;
            self.gira_alto = 0.0;
            self.anduvo = 0.0;
            return p;
        }
        if p == self.donde && self.rumbo == hacia && self.alto == hacia {
            self.anduvo = 0.0;
            self.quieto_en = p;
            self.quieto_hacia = hacia;
            return p;
        }
        self.quieto_en = NINGUN_LADO;
        if p != self.donde {
            let mut va = por(p - self.donde, 1.0 - (-pasa / DEMORA).exp());
            self.anduvo = largo(va);
            if self.anduvo < 0.0002 {
                va = p - self.donde;
            }
            self.donde += va;
        } else {
            self.anduvo = 0.0;
        }
        if self.rumbo != hacia || self.alto != hacia {
            let d = delta.max(pasa);
            let mut falta = wrapf(self.rumbo - hacia, -PI, PI);
            let mut falta_alto = falta + wrapf(self.alto - self.rumbo, -PI, PI);
            let mut x = GIRA * d;
            let mut e = 1.0 / (1.0 + x + 0.48 * x * x + 0.235 * x * x * x);
            let mut k = (self.gira + GIRA * falta) * d;
            self.gira = (self.gira - GIRA * k) * e;
            k = (falta + k) * e - falta;
            if k.abs() > GIRA_TOPE * d {
                k = GIRA_TOPE * d * signo(k);
                self.gira = self.gira.clamp(-GIRA_TOPE, GIRA_TOPE);
            }
            falta += k;
            x = GIRA_ALTO * d;
            e = 1.0 / (1.0 + x + 0.48 * x * x + 0.235 * x * x * x);
            k = (self.gira_alto + GIRA_ALTO * falta_alto) * d;
            self.gira_alto = (self.gira_alto - GIRA_ALTO * k) * e;
            falta_alto = (falta_alto + k) * e;
            if falta.abs() + falta_alto.abs() < 0.004 && self.gira.abs() + self.gira_alto.abs() < 0.05 {
                falta = 0.0;
                falta_alto = 0.0;
                self.gira = 0.0;
                self.gira_alto = 0.0;
            }
            self.rumbo = hacia + falta;
            self.alto = hacia + falta_alto;
        }
        self.donde
    }

    fn vestir(&mut self, cual: usize, c: &Cuerpo) {
        self.de = cual + 1;
        let x = fposmod(self.azar * 7.0, 1.0);
        let cara = (if x < 0.38 { 0 } else if x < 0.76 { 1 } else { 2 }).min(c.tallas.len() - 1);
        self.talla = lerp(0.96, 1.04, self.azar) * c.tallas[cara];
        self.camina = c.caminan[cara];
        self.paso_suyo = c.pasos[cara] * self.talla;
        self.nuevo = true;
        self.quieto_en = NINGUN_LADO;
        self.girado = f64::INFINITY;
    }

    fn esperar(&mut self, reloj: f64) -> usize {
        self.veces += 1;
        let v = self.veces as f64;
        self.espera = ((v * 0.61803 + self.azar * 7.0) % 1.0 * 4.0) as usize;
        self.hasta = reloj + 5.0 + 9.0 * ((v * 0.41421 + self.azar * 13.0) % 1.0);
        ESPERAS[self.espera]
    }

    /// Lo que va en INSTANCE_CUSTOM, menos el golpe
    #[allow(clippy::too_many_arguments)]
    fn poner(&mut self, c: &Cuerpo, nombres: &[Nombre], mut clip: usize, mut t: f64, delta: f64, pasa: f64, reloj: f64) -> (f64, f64, f64) {
        let d = delta.max(pasa);
        let (mut x, mut y, mut z);
        (y, z) = (0.0, 0.0);
        if self.reposa && reloj <= self.hasta && self.hecho >= 1.0 && clip == QUIETO && !self.nuevo {
            self.p0.t += d * self.lento;
            if self.p0.t >= self.p0.dura {
                self.p0.t = fposmod(self.p0.t, self.p0.dura);
            }
            x = self.p0.desde + self.p0.t * FPS;
        } else {
            self.reposa = clip == QUIETO;
            if self.reposa {
                clip = if reloj > self.hasta { self.esperar(reloj) } else { ESPERAS[self.espera] };
                t = -1.0;
            } else if clip == CAMINAR {
                clip = self.camina;
            }
            if clip != self.clip || !self.p0.vuelve && t + 0.09 < self.p0.t || self.nuevo {
                self.cambiar(c, nombres, clip);
            }
            if self.p0.anda {
                self.fase += self.anduvo / self.paso;
                if self.fase >= 1.0 {
                    self.fase = fposmod(self.fase, 1.0);
                }
                self.p0.t = self.fase * self.p0.dura;
            } else if t < 0.0 {
                self.p0.t = fposmod(self.p0.t + d * self.lento, self.p0.dura);
            } else if self.p0.vuelve {
                let va = fposmod(t, self.p0.dura);
                let salto = (va - self.p0.t).abs();
                if salto > 0.35 && salto < self.p0.dura - 0.35 && self.hecho >= 1.0 {
                    self.cambiar(c, nombres, clip);
                }
                self.p0.t = va;
            } else {
                self.p0.t = t.clamp(0.0, self.p0.dura);
            }
            x = self.p0.desde + self.p0.t * FPS;
            if self.hecho < 1.0 {
                self.hecho += d * self.ritmo;
                if self.hecho < 1.0 {
                    let anduvo = self.anduvo / self.paso;
                    let mut queda = 1.0 - self.hecho * self.hecho * (3.0 - 2.0 * self.hecho);
                    self.p1.sigue(d, anduvo);
                    if self.hecho1 < 1.0 {
                        self.hecho1 += d * self.ritmo1;
                        if self.hecho1 < 1.0 {
                            let de_la_otra = queda * (1.0 - self.hecho1 * self.hecho1 * (3.0 - 2.0 * self.hecho1));
                            self.p2.sigue(d, anduvo);
                            queda -= de_la_otra;
                            z = ((self.p2.desde + self.p2.t * FPS) * 8.0 + 0.5).floor() * 128.0 + (de_la_otra * 127.0 + 0.5).floor();
                        }
                    }
                    y = ((self.p1.desde + self.p1.t * FPS) * 8.0 + 0.5).floor() * 128.0 + (queda * 127.0 + 0.5).floor();
                    if self.arranca || self.rapido {
                        y = -y;
                    }
                    if self.rapido || self.zurdo && !self.arranca {
                        z = if z != 0.0 { -z } else { -128.0 };
                    }
                }
            }
        }
        if self.alto != self.rumbo {
            let k = (((self.alto - self.rumbo) / TUERCE).clamp(-1.0, 1.0) * 63.0 + 64.5).floor();
            if k != 64.0 {
                x += k * 16384.0;
            }
        }
        if self.rumbo != self.girado {
            self.girado = self.rumbo;
            self.co = self.rumbo.cos() * self.talla;
            self.se = self.rumbo.sin() * self.talla;
        }
        (x, y, z)
    }

    fn cambiar(&mut self, cuerpo: &Cuerpo, nombres: &[Nombre], clip: usize) {
        let c = cuerpo.clips.get(clip).copied().flatten().unwrap_or((0.0, 1.0, true));
        let antes = self.clip;
        let andaba = self.p0.anda;
        let a_medias = !self.nuevo && self.hecho < 0.9;
        if a_medias && !self.sin_mezclar && self.p1.anda && self.hecho1 >= 1.0 && !self.p0.anda && !self.arranca && !self.rapido && self.p1.desde == c.0 {
            self.retomar(clip, nombres);
            return;
        }
        if self.nuevo {
            self.hecho = 1.0;
            self.hecho1 = 1.0;
        } else if !self.sin_mezclar {
            let e = suave(self.hecho);
            let pesa1 = (1.0 - e) * suave(self.hecho1);
            let pesa2 = 1.0 - e - pesa1;
            if pesa2 > 0.001 && e < pesa1 && e < pesa2 {
                self.p0 = self.p1;
                self.p1 = self.p2;
                self.hecho = de_suave(pesa1 / (pesa1 + pesa2));
            } else if pesa2 > pesa1 {
                self.p1 = self.p2;
                self.hecho = de_suave(e / (e + pesa2));
            } else if pesa2 > 0.001 {
                self.hecho = de_suave(e / (e + pesa1));
            }
            self.p2 = self.p1;
            self.hecho1 = self.hecho;
            self.ritmo1 = self.ritmo;
            self.p1 = self.p0;
            self.hecho = 0.0;
            self.ritmo = 1.0 / if nombres[antes].quieto && nombres[clip].quieto { ENTRE_ESPERAS } else { nombres[clip].tarda };
        }
        self.clip = clip;
        self.p0.desde = c.0;
        self.p0.dura = c.1;
        self.p0.vuelve = c.2;
        self.p0.anda = nombres[clip].anda;
        if self.p0.anda {
            self.paso = if clip == self.camina { self.paso_suyo } else { POR_CICLO * self.talla };
        }
        let arranca = self.p0.anda && !andaba && !self.nuevo;
        if !self.sin_mezclar && !a_medias {
            self.arranca = arranca;
            self.rapido = !arranca && self.ritmo > 5.5;
        }
        self.sin_mezclar = false;
        if arranca && (self.hecho1 >= 1.0 || !self.p2.anda) {
            self.fase = PLANTADO + if self.azar * 11.0 - (self.azar * 11.0).floor() < 0.5 { 0.5 } else { 0.0 };
        } else if andaba && !self.p0.anda && !a_medias {
            self.zurdo = self.fase < 0.5;
        }
        self.p0.t = if nombres[clip].quieto { self.azar * 5.0 + self.veces as f64 } else { 0.0 };
        self.nuevo = false;
    }

    fn retomar(&mut self, clip: usize, nombres: &[Nombre]) {
        std::mem::swap(&mut self.p0, &mut self.p1);
        self.p0.anda = true;
        self.p1.anda = false;
        self.clip = clip;
        self.fase = self.p0.t / self.p0.dura;
        self.paso = if clip == self.camina { self.paso_suyo } else { POR_CICLO * self.talla };
        self.hecho = 1.0 - self.hecho;
        self.ritmo = 1.0 / nombres[clip].tarda;
        self.zurdo = !self.zurdo;
    }
}

/// La Lucha de Pelea3D: lo que se mira en cada cuadro
struct Lucha {
    que: i32,
    clip: usize,
    t0: f64,
    t1: f64,
    seguido: bool,
    pega: f64,
    a_destiempo: f64,
    cuenta: i64,
    quieto: i64,
    hace: f64,
    fuerza: f64,
    empuja: Vector2,
    corre: Vector2,
    llega: Vector2,
    viene: Vector2,
    sale: f64,
    contado: bool, // el lado de Godot ya sabe que el último golpe terminó
}

impl Lucha {
    fn nueva() -> Self {
        let n = Vector2::ZERO;
        Self { que: 0, clip: 0, t0: 0.0, t1: 0.0, seguido: false, pega: 0.355, a_destiempo: 0.0, cuenta: 0, quieto: 0, hace: 9.0, fuerza: 0.0, empuja: n, corre: n, llega: n, viene: n, sale: 0.0, contado: true }
    }

    fn sacudida(&mut self, delta: f64, pasa: f64) -> Vector2 {
        if self.hace < 0.0 {
            self.hace += pasa;
            if self.hace >= 0.0 {
                self.hace = 0.0;
                self.viene = hasta_largo(self.viene + por(self.empuja, self.fuerza * 3.695), CORRE_HERIDO * 5.0);
            }
        } else {
            self.hace += delta;
        }
        let x = 2.0 * delta / TIEMBLA;
        let k = (-x).exp();
        self.corre = por(self.corre + por(self.llega + por(self.viene, 0.5 * x), x), k);
        self.llega = por(self.llega + por(self.viene, x), k);
        self.viene = por(self.viene, k);
        self.corre
    }
}

struct Persona {
    id: i64,
    foto: i64,
    cuerpo: Option<usize>,
    antes: Vector2,
    ahora: Vector2,
    rumbo_ahora: f64,
    rumbo: f64,
    parada: i64,
    accion: i32,
    golpe: i64,
    cubierta: bool,
    tira: bool,
    tiro: usize,
    color: Color,
    falta: f64,
    herida: f64,
    herido_en: f64,
    sangro: bool,
    visto_en: Vector2,
    a_la_vista: bool,
    en_lugares: bool,
    alto: f64,
    lugar: Vector3,
    asoma: Option<Vector3>, // lo que se escribió en Entidades3D.asoma, para las marcas
    pisa: Vector2,
    piso: f64,
    corrido: f64,
    clip: usize,
    t: f64,
    g: Gesto,
    lucha: Option<Lucha>,
}

fn mundo(px: i32) -> f32 {
    ((px + 16) as f64 / 32.0 - MITAD) as f32
}

/// En qué lugar de su fila está cada dato, en el orden de ubicar_rapido.gd
#[derive(Default, Clone, Copy)]
struct Campos {
    son: usize,
    id: usize,
    clase: usize,
    movil: usize,
    reino: usize,
    x: usize,
    y: usize,
    x_antes: usize,
    y_antes: usize,
    seguida: usize,
    dir: usize,
    accion: usize,
    cuadro: usize,
    espera: usize,
    guardia: usize,
    raza: usize,
    ataque: usize,
}

#[derive(GodotClass)]
#[class(init, base = RefCounted)]
pub struct Ubicar {
    campos: Campos,
    relieve: Option<Gd<Object>>,
    nombres: Vec<Nombre>,
    cuerpos: Vec<Cuerpo>,
    tiran: Vec<(i32, i32)>,
    gente: Vec<Persona>, // en el orden en que aparecieron, como el diccionario de Entidades3D
    cual: HashMap<i64, usize>,
    seca: f64,
    cuadros: i64,
    estropear: (i64, i64),
}

#[godot_api]
impl Ubicar {
    /// campos: ver Campos. tiran: raza y ataque, de a dos, de los que son de lejos. seca: Sangre3D.SECA
    #[func]
    fn empezar(&mut self, campos: PackedInt32Array, tiran: PackedInt32Array, seca: f64, relieve: Gd<Object>) -> bool {
        let c: Vec<usize> = campos.as_slice().iter().map(|v| *v as usize).collect();
        let [son, id, clase, movil, reino, x, y, x_antes, y_antes, seguida, dir, accion, cuadro, espera, guardia, raza, ataque] = c[..] else { return false };
        self.campos = Campos { son, id, clase, movil, reino, x, y, x_antes, y_antes, seguida, dir, accion, cuadro, espera, guardia, raza, ataque };
        self.tiran = tiran.as_slice().chunks_exact(2).map(|p| (p[0], p[1])).collect();
        self.seca = seca;
        self.relieve = Some(relieve);
        self.nombres = FIJOS.iter().map(|n| Nombre::nuevo(n)).collect();
        self.estropear = (-1, -1);
        true
    }

    /// El número de un movimiento
    #[func]
    fn clip(&mut self, nombre: GString) -> i64 {
        let n = nombre.to_string();
        if let Some(k) = self.nombres.iter().position(|q| q.es == n) {
            return k as i64;
        }
        self.nombres.push(Nombre::nuevo(&n));
        self.nombres.len() as i64 - 1
    }

    #[func]
    fn nombre(&self, clip: i64) -> GString {
        GString::from(self.nombres[clip as usize].es.as_str())
    }

    /// Un cuerpo nuevo: lo de su Tropa. clips: el número de cada movimiento, su primera fila, los segundos y si se repite, de a cuatro
    #[func]
    fn sumar_cuerpo(&mut self, clips: PackedFloat64Array, tallas: PackedFloat64Array, caminan: PackedInt32Array, pasos: PackedFloat64Array, con_heridas: bool, capacidad: i64) -> i64 {
        let mut c = vec![None; self.nombres.len()];
        for q in clips.as_slice().chunks_exact(4) {
            c[q[0] as usize] = Some((q[1], q[2], q[3] != 0.0));
        }
        self.cuerpos.push(Cuerpo {
            clips: c,
            tallas: tallas.to_vec(),
            caminan: caminan.as_slice().iter().map(|v| *v as usize).collect(),
            pasos: pasos.to_vec(),
            con_heridas,
            capacidad: capacidad.max(1) as usize,
            filas: Vec::new(),
            quienes: Vec::new(),
        });
        self.cuerpos.len() as i64 - 1
    }

    /// Una foto nueva. u: Simulacion.unidades(). colores: por reino, ya sin la curva sRGB. Las que faltan, o caen, dejan de ser de acá
    #[func]
    fn foto(&mut self, u: PackedInt32Array, colores: PackedColorArray, numero: i64) {
        let k = self.campos;
        let (u, colores) = (u.as_slice(), colores.as_slice());
        for f in u.chunks_exact(k.son) {
            if f[k.clase] != 72 || f[k.movil] != 76 || f[k.accion] == MUERE {
                continue;
            }
            let id = f[k.id] as i64;
            let ahora = Vector2::new(mundo(f[k.x]), mundo(f[k.y]));
            let nueva = !self.cual.contains_key(&id);
            if nueva {
                self.cual.insert(id, self.gente.len());
                self.gente.push(Persona::nueva(id));
            }
            let s = &mut self.gente[self.cual[&id]];
            s.foto = numero;
            s.color = colores[f[k.reino] as usize];
            s.ahora = ahora;
            let salta = nueva || f[k.seguida] == 0;
            s.antes = if salta { ahora } else { Vector2::new(mundo(f[k.x_antes]), mundo(f[k.y_antes])) };
            s.rumbo_ahora = PI - f[k.dir] as f64 * PI / 4.0;
            if salta {
                s.rumbo = s.rumbo_ahora;
                s.visto_en = ahora;
                s.parada = 99;
                s.g.perder();
            }
            s.parada = if s.antes != s.ahora { 0 } else { s.parada + 1 };
            s.accion = f[k.accion];
            let cuadro = f[k.cuadro] as i64;
            s.golpe = if s.accion != ATACA {
                0
            } else if cuadro > 1 {
                cuadro - 1
            } else if s.golpe > 0 && f[k.espera] > 0 {
                s.golpe + 1
            } else {
                0
            };
            s.cubierta = f[k.guardia] > 0;
            s.tira = self.tiran.contains(&(f[k.raza], f[k.ataque]));
        }
        if self.gente.iter().any(|s| s.foto != numero) {
            self.gente.retain(|s| s.foto == numero);
            self.contar();
        }
    }

    /// Lo que decide el lado de Godot y cambia poco: id, cuerpo (-1, ninguno), falta, herido_en, sangro, tiro
    #[func]
    fn suyos(&mut self, filas: PackedFloat64Array) {
        for f in filas.as_slice().chunks_exact(6) {
            if let Some(s) = self.cual.get(&(f[0] as i64)).map(|i| &mut self.gente[*i]) {
                let cuerpo = (f[1] >= 0.0).then_some(f[1] as usize);
                if cuerpo != s.cuerpo {
                    s.cuerpo = cuerpo;
                    // _cambiar_de_cuerpo(): lo que el nuevo no sabe hacer, se olvida
                    if let Some(c) = cuerpo
                        && self.cuerpos[c].clips.get(s.clip).is_none_or(|q| q.is_none())
                    {
                        s.clip = QUIETO;
                    }
                }
                s.falta = f[2];
                if s.falta == 0.0 {
                    s.herida = 0.0;
                }
                s.herido_en = f[3];
                s.sangro = f[4] != 0.0;
                s.tiro = f[5] as usize;
            }
        }
    }

    /// Las peleas de esta foto: id, si es otra Lucha, si le acaban de pegar, que, clip, t0, t1, seguido, pega, a_destiempo, cuenta, quieto, hace, fuerza, empuja, viene. que = -1: no pelea
    #[func]
    fn luchas(&mut self, filas: PackedFloat64Array) {
        for f in filas.as_slice().chunks_exact(18) {
            let Some(s) = self.cual.get(&(f[0] as i64)).map(|i| &mut self.gente[*i]) else { continue };
            if f[3] < 0.0 {
                s.lucha = None;
                continue;
            }
            if f[1] != 0.0 {
                s.lucha = None;
            }
            let l = s.lucha.get_or_insert_with(Lucha::nueva);
            l.que = f[3] as i32;
            l.clip = f[4] as usize;
            l.t0 = f[5];
            l.t1 = f[6];
            l.seguido = f[7] != 0.0;
            l.pega = f[8];
            l.a_destiempo = f[9];
            l.cuenta = f[10] as i64;
            l.quieto = f[11] as i64;
            if f[2] != 0.0 {
                l.hace = f[12];
                l.fuerza = f[13];
                l.empuja = Vector2::new(f[14] as f32, f[15] as f32);
                l.viene = Vector2::new(f[16] as f32, f[17] as f32);
                l.contado = false;
            }
        }
    }

    /// Lo que avanzaron las sacudidas desde la última vez, para que Pelea3D sepa si uno nuevo se suma o lo tapa: id, hace, viene
    #[func]
    fn sacudidas(&mut self) -> PackedFloat64Array {
        let mut r = Vec::new();
        for s in &mut self.gente {
            if let Some(l) = s.lucha.as_mut().filter(|l| !l.contado) {
                l.contado = l.hace >= DURA;
                r.extend([s.id as f64, l.hace, l.viene.x as f64, l.viene.y as f64]);
            }
        }
        r.into()
    }

    /// Un cuadro de pantalla. Llena lugares y asoma, y devuelve qué cuerpos tienen a alguien: después se pide datos() y cuantos() de cada uno
    #[func]
    #[allow(clippy::too_many_arguments)]
    fn cuadro(&mut self, alfa: f64, delta: f64, pasa: f64, medio: Vector2, radio: f64, todas: bool, reloj: f64, de_sangre: f64, con_sangre: bool, mut lugares: VarDictionary, mut asoma: VarDictionary) -> PackedInt32Array {
        self.cuadros += 1;
        for c in &mut self.cuerpos {
            c.filas.clear();
            c.quienes.clear();
        }
        let Some(relieve) = self.relieve.as_mut() else { return PackedInt32Array::new() };
        for (n, s) in self.gente.iter_mut().enumerate() {
            s.en_lugares = false;
            s.asoma = None;
            let Some(cual) = s.cuerpo else { continue };
            let mut p = lerp2(s.antes, s.ahora, alfa);
            if !todas && lejos2(p, medio) > radio * radio {
                s.visto_en = p;
                s.rumbo = s.rumbo_ahora;
                if s.a_la_vista {
                    s.a_la_vista = false;
                    s.g.perder();
                }
                continue;
            }
            s.a_la_vista = true;
            let hacia = if s.parada == 0 { s.rumbo_ahora } else { s.rumbo_ahora + s.g.mira };
            if p != s.g.quieto_en || hacia != s.g.quieto_hacia {
                p = s.g.seguir(p, hacia, delta, pasa);
                s.rumbo = s.g.rumbo;
                s.visto_en = p;
            }
            // _poner_ser() y _suelo()
            if s.corrido != 0.0 {
                s.corrido = if s.corrido.abs() > 1e-5 { s.corrido * (-delta / ASIENTO).exp() } else { 0.0 };
            }
            if p != s.pisa {
                s.pisa = p;
                s.piso = altura(relieve, p.x as f64, p.y as f64);
            }
            s.lugar = Vector3::new(p.x, (s.piso + s.corrido) as f32, p.y);
            s.alto = s.lugar.y as f64;
            s.en_lugares = true;
            lugares.set(s.id, s.lugar);
            let c = &self.cuerpos[cual];
            let (w, inclina, o, xyz) = s.poner(c, cual, &self.nombres, alfa, delta, pasa, reloj, de_sangre, con_sangre, self.seca, &mut asoma);
            let g = &s.g;
            let mut o = o;
            if self.estropear == (s.id, self.cuadros) || self.estropear == (0, self.cuadros) && n == 0 {
                o.x += 0.01;
            }
            let c = &mut self.cuerpos[cual];
            c.quienes.push(n);
            c.filas.extend_from_slice(&[
                g.co as f32, inclina.x, g.se as f32, o.x, 0.0, (inclina.y as f64 + g.talla) as f32, 0.0, o.y, -g.se as f32, inclina.z, g.co as f32, o.z, s.color.r, s.color.g, s.color.b, g.azar as f32, xyz.0 as f32,
                xyz.1 as f32, xyz.2 as f32, w as f32,
            ]);
        }
        self.cuerpos.iter().enumerate().filter(|(_, c)| !c.quienes.is_empty()).map(|(i, _)| i as i32).collect()
    }

    #[func]
    fn cuantos(&self, cuerpo: i64) -> i64 {
        self.cuerpos[cuerpo as usize].quienes.len() as i64
    }

    /// Las filas de ese cuerpo, como Tropa._datos: con lugar para su capacidad
    #[func]
    fn datos(&mut self, cuerpo: i64) -> PackedFloat32Array {
        let c = &mut self.cuerpos[cuerpo as usize];
        while c.quienes.len() > c.capacidad {
            c.capacidad *= 2;
        }
        let n = c.filas.len();
        c.filas.resize(c.capacidad * POR_UNO, 0.0);
        let r = PackedFloat32Array::from(c.filas.as_slice());
        c.filas.truncate(n);
        r
    }

    /// Cambió el suelo de esos sectores: Entidades3D._reapoyar()
    #[func]
    fn reapoyar(&mut self, sectores: PackedInt32Array, sector: i64, por_lado: i64) {
        let Some(relieve) = self.relieve.as_mut() else { return };
        for s in &mut self.gente {
            s.pisa = NINGUN_LADO;
            let c = Vector2::new((s.visto_en.x + MITAD as f32) / sector as f32, (s.visto_en.y + MITAD as f32) / sector as f32);
            let cual = c.y as i64 * por_lado + c.x as i64;
            if s.en_lugares && sectores.as_slice().contains(&(cual as i32)) {
                s.corrido = s.alto - altura(relieve, s.visto_en.x as f64, s.visto_en.y as f64);
            }
        }
    }

    /// Lo que otros guiones miran de una persona en pie: visto_en, rumbo, movimiento del gesto, segundo, talla. Vacío si no es de acá
    #[func]
    fn vista(&self, id: i64) -> PackedFloat64Array {
        let Some(s) = self.cual.get(&id).map(|i| &self.gente[*i]) else { return PackedFloat64Array::new() };
        [s.visto_en.x as f64, s.visto_en.y as f64, s.rumbo, s.g.rumbo, s.g.clip as f64, s.g.p0.t, s.g.talla, s.g.de as f64 - 1.0].into()
    }

    /// Todo lo de una, para que siga el guion: cae. En el orden de UbicarRapido.soltar(). Deja de ser de acá
    #[func]
    fn soltar(&mut self, id: i64) -> PackedFloat64Array {
        let Some(i) = self.cual.get(&id).copied() else { return PackedFloat64Array::new() };
        let s = self.gente.remove(i);
        self.contar();
        let b = |v: bool| v as i32 as f64;
        let v = |v: Vector2| [v.x as f64, v.y as f64];
        let g = &s.g;
        let mut r = Vec::with_capacity(80);
        r.extend(v(s.visto_en));
        r.extend([s.rumbo, b(s.a_la_vista), s.alto, s.corrido]);
        r.extend(v(s.pisa));
        r.extend([s.piso, s.clip as f64, s.t, s.herida]);
        // desde acá, el gesto: 12
        r.extend(v(g.quieto_en));
        r.extend(v(g.donde));
        r.extend([g.rumbo, g.quieto_hacia, b(g.sin_mezclar), g.de as f64 - 1.0, g.talla, g.camina as f64, g.paso_suyo, b(g.nuevo), g.alto, g.gira, g.gira_alto, g.fase, g.paso, g.anduvo, g.clip as f64]);
        for p in [&g.p0, &g.p1, &g.p2] {
            r.extend([b(p.anda), b(p.vuelve), p.desde, p.dura, p.t]);
        }
        r.extend([g.hecho, g.ritmo, g.hecho1, g.ritmo1, b(g.arranca), b(g.rapido), b(g.zurdo), g.hasta, g.espera as f64, g.veces as f64, b(g.reposa)]);
        // y la pelea, si hay: 57
        if let Some(l) = &s.lucha {
            r.push(l.hace);
            r.extend(v(l.corre));
            r.extend(v(l.llega));
            r.extend(v(l.viene));
            r.push(l.sale);
        }
        r.into()
    }

    /// Para comparar: quién es cada fila de ese cuerpo
    #[func]
    fn quienes(&self, cuerpo: i64) -> PackedInt64Array {
        self.cuerpos[cuerpo as usize].quienes.iter().map(|n| self.gente[*n].id).collect()
    }

    /// Y los que están a la vista, con su sacudida: id, hace, corre
    #[func]
    fn peleas(&self) -> PackedFloat64Array {
        let mut r = Vec::new();
        for s in self.gente.iter().filter(|s| s.a_la_vista) {
            if let Some(l) = &s.lucha {
                r.extend([s.id as f64, l.hace, l.sale, l.corre.x as f64, l.corre.y as f64]);
            }
        }
        r.into()
    }

    /// Un error a propósito, para ver que la comparación lo encuentra. id 0: el primero
    #[func]
    fn equivocarse(&mut self, id: i64, dentro_de: i64) {
        self.estropear = (id, self.cuadros + dentro_de);
    }

    /// Lo que hace la medición con todas juntas (costo3d.gd): la pone en un lugar sin que la foto lo diga
    #[func]
    fn poner_en(&mut self, id: i64, donde: Vector2, accion: i32, golpe: i64) {
        if let Some(s) = self.cual.get(&id).map(|i| &mut self.gente[*i]) {
            (s.antes, s.ahora, s.accion, s.golpe) = (donde, donde, accion, golpe);
        }
    }

    #[func]
    fn cuantas(&self) -> i64 {
        self.gente.len() as i64
    }

    #[func]
    fn vaciar(&mut self) {
        self.gente.clear();
        self.cual.clear();
    }

    fn contar(&mut self) {
        self.cual.clear();
        self.cual.extend(self.gente.iter().enumerate().map(|(i, s)| (s.id, i)));
    }
}

/// Lo que miran las marcas (marcas.rs) de alguien que está a la vista
pub struct Visto {
    pub id: i64,
    pub lugar: Vector3,
    pub asoma: Option<Vector3>,
    pub cuerpo: usize,
    pub vestido: bool, // su gesto ya es el de ese cuerpo
    pub rumbo: f64,
    pub corre: Vector2,
    pub clip: usize,
    pub t: f64,
    pub talla: f64,
}

impl Ubicar {
    /// Los que Rust puso en Entidades3D.lugares en este cuadro, en ese orden
    pub fn a_la_vista(&self) -> impl Iterator<Item = Visto> + '_ {
        self.gente.iter().filter(|s| s.en_lugares).filter_map(|s| {
            let (g, cuerpo) = (&s.g, s.cuerpo?);
            Some(Visto { id: s.id, lugar: s.lugar, asoma: s.asoma, cuerpo, vestido: g.de == cuerpo + 1, rumbo: g.rumbo, corre: g.corre, clip: g.clip, t: g.p0.t, talla: g.talla })
        })
    }

    /// Tropa.fila(): en qué fila de los movimientos cae. None si ese cuerpo no tiene ese movimiento
    pub fn fila(&self, cuerpo: usize, clip: usize, t: f64) -> Option<f64> {
        let (desde, dura, vuelve) = self.cuerpos.get(cuerpo)?.clips.get(clip).copied().flatten()?;
        Some(desde + if vuelve { fposmod(t, dura) } else { t.clamp(0.0, dura) } * FPS)
    }
}

fn altura(relieve: &mut Gd<Object>, x: f64, z: f64) -> f64 {
    relieve.call("altura", &[x.to_variant(), z.to_variant()]).try_to::<f64>().unwrap_or(0.0)
}

impl Persona {
    fn nueva(id: i64) -> Self {
        let azar = (id as f64 * 0.61803) % 1.0;
        Self {
            id,
            foto: 0,
            cuerpo: None,
            antes: Vector2::ZERO,
            ahora: Vector2::ZERO,
            rumbo_ahora: 0.0,
            rumbo: 0.0,
            parada: 99,
            accion: 0,
            golpe: 0,
            cubierta: false,
            tira: false,
            tiro: 0,
            color: Color::BLACK,
            falta: 0.0,
            herida: 0.0,
            herido_en: -1000.0,
            sangro: false,
            visto_en: Vector2::ZERO,
            a_la_vista: false,
            en_lugares: false,
            alto: 0.0,
            lugar: Vector3::ZERO,
            asoma: None,
            pisa: NINGUN_LADO,
            piso: 0.0,
            corrido: 0.0,
            clip: 0,
            t: 0.0,
            g: Gesto::nuevo(azar),
            lucha: None,
        }
    }

    /// _poner_soldado(). Devuelve golpe_y_herida, hacia dónde se inclina, dónde va y lo de Gesto::poner()
    #[allow(clippy::too_many_arguments)]
    fn poner(&mut self, c: &Cuerpo, cual: usize, nombres: &[Nombre], alfa: f64, delta: f64, pasa: f64, reloj: f64, de_sangre: f64, con_sangre: bool, seca: f64, asoma: &mut VarDictionary) -> (f64, Vector3, Vector3, (f64, f64, f64)) {
        let mut lugar = self.lugar;
        if self.parada >= PACIENCIA && self.accion != ATACA && self.lucha.is_none() && self.falta == 0.0 && !self.cubierta && self.g.de == cual + 1 {
            self.clip = QUIETO;
            lugar.x += self.g.corre.x;
            lugar.z += self.g.corre.y;
            let r = self.g.poner(c, nombres, QUIETO, -1.0, delta, pasa, reloj);
            return (0.0, Vector3::ZERO, lugar, r);
        }
        let mut clip = QUIETO;
        let mut t = reloj + self.g.azar * 4.0;
        if self.g.de != cual + 1 {
            self.g.vestir(cual, c);
        }
        let sabe = |n: usize| c.clips.get(n).copied().flatten();
        let marcha = self.accion == MARCHA || self.accion == PLAYA;
        let que = self.lucha.as_ref().map_or(0, |l| l.que);
        if let Some(l) = self.lucha.as_ref().filter(|l| l.que != 0) {
            if l.que == L_GUARDIA {
                clip = if l.cuenta % 3 == 2 { GUARDIA_2 } else { G_GUARDIA };
                t = (l.quieto as f64 + alfa) * CUADRO;
            } else {
                clip = l.clip;
                t = (l.t0 + (l.t1 - l.t0) * alfa).max(0.0);
                if l.a_destiempo != 0.0 {
                    let mut u = t / l.pega;
                    u *= (1.0 - u).max(0.0);
                    t += l.a_destiempo * u * u;
                }
            }
        } else if self.accion == ATACA {
            clip = if self.tira {
                BALLESTA + if sabe(BALLESTA + 2).is_some() { self.tiro } else { 0 }
            } else if self.golpe > 0 && nombres[self.clip].ataca && sabe(self.clip).is_some() {
                self.clip
            } else if (self.id + self.foto / 16) % 2 != 0 {
                ATACAR_1
            } else {
                ATACAR_2
            };
            t = (self.golpe as f64 - 1.0 + alfa).max(0.0) * CUADRO;
            if self.golpe == 0 || sabe(clip).is_none_or(|q| t >= q.1) {
                clip = G_GUARDIA;
                t = reloj + self.g.azar * 2.0;
            }
        } else if self.parada == 0 || self.parada < PACIENCIA && marcha {
            clip = if self.cubierta { AVANZAR } else { CAMINAR };
        } else if self.cubierta {
            clip = G_GUARDIA;
        }
        let mut w = 0.0;
        let mut inclina = Vector3::ZERO;
        if let Some(l) = &mut self.lucha {
            let sale = if que == 0 { 0.0 } else if nombres[clip].ladeado { 0.42 } else { 0.24 };
            if l.sale != sale {
                l.sale = move_toward(l.sale, sale, delta.max(pasa) * 1.2);
            }
            if l.sale != 0.0 {
                let k = l.sale as f32;
                let va = Vector3::new(self.rumbo.sin() as f32 * k, 0.0 * k, self.rumbo.cos() as f32 * k);
                self.asoma = Some(lugar + va);
                asoma.set(self.id, lugar + va);
            }
            if clip != self.clip && l.seguido && que != 0 {
                self.g.sin_mezclar = true;
            }
            if l.hace < DURA {
                let corre = l.sacudida(delta, pasa);
                w = largo(corre);
                inclina = Vector3::new(corre.x, (-0.25 * w) as f32, corre.y);
                w /= CORRE_HERIDO;
            }
        }
        if self.falta != 0.0 && con_sangre && c.con_heridas {
            if self.herida != self.falta {
                self.herida = if self.herida != 0.0 { move_toward(self.herida, self.falta, delta * 0.8) } else { self.falta };
            }
            let fresca = if self.sangro { (1.0 - (de_sangre - self.herido_en) / seca).max(0.0) } else { 0.0 };
            w = (w.clamp(0.0, 1.0) * 63.0).floor() + ((self.herida.clamp(0.0, 1.0) * 63.0).floor() + fresca.clamp(0.0, 1.0) * 0.98) / 64.0;
        } else if w != 0.0 {
            w = (w.clamp(0.0, 1.0) * 63.0).floor();
        }
        self.clip = clip;
        self.t = t;
        lugar.x += self.g.corre.x;
        lugar.z += self.g.corre.y;
        let r = self.g.poner(c, nombres, clip, t, delta, pasa, reloj);
        (w, inclina, lugar, r)
    }
}
