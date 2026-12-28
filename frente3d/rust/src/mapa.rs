// Qué sectores del mapa hay que sembrar o borrar en este cuadro, según dónde está la cámara: es Mapa3DVegetacion._que_sembrar(), y tiene que dar lo mismo («./sk probar rapido»).
// Lo demás del mapa ya es C++ (puente/src/relieve.cpp). GPL-3.0-or-later. Parte de 7k-moderno.
use godot::prelude::*;

#[derive(GodotClass)]
#[class(init, base = RefCounted)]
pub struct CuentasMapa {}

#[godot_api]
impl CuentasMapa {
    /// adornos y cultivos: los sembrados, por sector. hasta y campos: a cuántos casilleros se siembra cada uno. Devuelve el adorno que falta más cerca, o -1; cuántos adornos se
    /// borran, y cuáles; cuántos campos se borran, y cuáles; y los campos que faltan, en orden
    #[func]
    #[allow(clippy::too_many_arguments)]
    fn que_sembrar(&self, camara: Vector2, hasta: f64, campos: f64, adornos: VarDictionary, cultivos: VarDictionary, por_lado: i64, sector: f64, mitad: f64) -> PackedInt32Array {
        let (mut falta, mut cerca) = (-1, hasta + sector * 0.7);
        let (mut sobran, mut campos_sobran, mut campos_faltan) = (Vec::new(), Vec::new(), Vec::new());
        for s in 0..por_lado * por_lado {
            let x = camara.x - (((s % por_lado) as f64 + 0.5) * sector - mitad) as f32;
            let z = camara.y - (((s / por_lado) as f64 + 0.5) * sector - mitad) as f32;
            let d = (x * x + z * z).sqrt() as f64;
            if adornos.contains_key(s) {
                if d > hasta + sector * 1.6 {
                    sobran.push(s as i32);
                }
            } else if d < cerca {
                cerca = d;
                falta = s as i32;
            }
            if cultivos.contains_key(s) {
                if d > campos + sector * 1.6 {
                    campos_sobran.push(s as i32);
                }
            } else if d < campos + sector * 0.7 {
                campos_faltan.push(s as i32);
            }
        }
        let mut r = vec![falta, sobran.len() as i32];
        r.extend(sobran);
        r.push(campos_sobran.len() as i32);
        r.extend(campos_sobran);
        r.extend(campos_faltan);
        PackedInt32Array::from(r)
    }
}
