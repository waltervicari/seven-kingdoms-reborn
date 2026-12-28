// Las cuentas de Godot, iguales hasta el último decimal. En GDScript un número suelto es f64, y lo de adentro de Vector2, Vector3, Color y PackedFloat32Array, f32: para que
// una pieza dé lo mismo hay que respetarlo operación por operación. GPL-3.0-or-later. Parte de 7k-moderno.
use godot::prelude::Vector2;

pub const PI: f64 = std::f64::consts::PI;
const CASI: f64 = 0.00001; // CMP_EPSILON
pub const NINGUN_LADO: Vector2 = Vector2::new(f32::INFINITY, f32::INFINITY); // Vector2.INF

pub fn fposmod(x: f64, y: f64) -> f64 {
    let v = x % y;
    if (v < 0.0 && y > 0.0) || (v > 0.0 && y < 0.0) { v + y } else { v + 0.0 }
}

pub fn wrapf(v: f64, desde: f64, hasta: f64) -> f64 {
    let ancho = hasta - desde;
    let r = v - ancho * ((v - desde) / ancho).floor();
    if casi_igual(r, hasta) { desde } else { r }
}

fn casi_igual(a: f64, b: f64) -> bool {
    a == b || (a - b).abs() < (CASI * a.abs()).max(CASI)
}

pub fn lerp(a: f64, b: f64, k: f64) -> f64 {
    a + (b - a) * k
}

pub fn move_toward(de: f64, a: f64, paso: f64) -> f64 {
    if (a - de).abs() <= paso { a } else { de + if a > de { paso } else { -paso } }
}

pub fn signo(x: f64) -> f64 {
    if x > 0.0 { 1.0 } else if x < 0.0 { -1.0 } else { 0.0 }
}

pub fn lerp2(a: Vector2, b: Vector2, k: f64) -> Vector2 {
    let k = k as f32;
    Vector2::new(a.x + (b.x - a.x) * k, a.y + (b.y - a.y) * k)
}

pub fn por(v: Vector2, k: f64) -> Vector2 {
    let k = k as f32;
    Vector2::new(v.x * k, v.y * k)
}

pub fn largo(v: Vector2) -> f64 {
    (v.x * v.x + v.y * v.y).sqrt() as f64
}

pub fn lejos2(a: Vector2, b: Vector2) -> f64 {
    ((a.x - b.x) * (a.x - b.x) + (a.y - b.y) * (a.y - b.y)) as f64
}

pub fn hasta_largo(v: Vector2, tope: f64) -> Vector2 {
    let (l, tope) = ((v.x * v.x + v.y * v.y).sqrt(), tope as f32);
    if l > 0.0 && tope < l { Vector2::new(v.x / l * tope, v.y / l * tope) } else { v }
}

#[cfg(test)]
mod pruebas {
    use super::*;

    #[test]
    fn como_godot() {
        assert_eq!(fposmod(-0.25, 1.0), 0.75);
        assert_eq!(wrapf(PI * 1.5, -PI, PI), -PI * 0.5);
        assert_eq!(wrapf(PI, -PI, PI), -PI);
        assert_eq!(move_toward(1.0, 0.0, 0.25), 0.75);
        assert_eq!(largo(hasta_largo(Vector2::new(3.0, 4.0), 1.0)), 1.0);
    }
}
