"""guardar_exr y guardar_png, de arte/terreno/comun.py. Se cargan por su lugar en el disco y no por su nombre: una etnia puede tener su propia carpeta
llamada «comun», y según el orden de sys.path se importaba ésa. GPL-3.0-or-later. Parte de 7k-moderno."""
import importlib.util
import pathlib

_q = importlib.util.spec_from_file_location("terreno_comun", pathlib.Path(__file__).parents[1] / "terreno/comun.py")
_comun = importlib.util.module_from_spec(_q)
_q.loader.exec_module(_comun)
guardar_exr, guardar_png = _comun.guardar_exr, _comun.guardar_png
