// Lo que el 3D calcula en cada cuadro. Un archivo por pieza; acá sólo se las nombra. Cómo se suma una: LEEME.md. GPL-3.0-or-later. Parte de 7k-moderno.
use godot::prelude::*;

mod cuentas;
mod marcas;
mod mapa;
mod minimapa;
mod ubicar;

struct Rapido;

#[gdextension(entry_symbol = rapido_iniciar)]
unsafe impl ExtensionLibrary for Rapido {}
