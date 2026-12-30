"""Fuente única de valores de dominio en la colocación de puertas y cajones (modo puro).

Los pares nombre-valor que ya tienen constante en core/defaults.py no deben volver a escribirse
como literal en los módulos de la tarea de COCO. Si el valor cambia en el manifiesto, el código
debe seguirlo sin tocar dos sitios.

Comprobación estática (AST): busca diccionarios con clave de dominio y valor numérico literal.
"""

import ast
import os
import unittest

from tests.soporte.literales_dominio import pares_dominio

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI = os.path.join(RAIZ, "freecad", "vdo", "ui")

# Clave -> valor literal que no debe aparecer en estos módulos (usar la constante de defaults).
PROHIBIDOS = {
    "espesor": 18,
    "GrosorCaja": 16.0,
    "GrosorFondo": 6.0,
    "GrosorFachada": 18.0,
}
FICHEROS = ("coco_unified_task.py", "coco_edicion_widgets.py")


def _pares_literales(ruta):
    with open(ruta, encoding="utf-8") as f:
        arbol = ast.parse(f.read(), filename=ruta)
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Dict):
            for clave, valor in zip(nodo.keys, nodo.values):
                if (isinstance(clave, ast.Constant) and isinstance(clave.value, str)
                        and isinstance(valor, ast.Constant)
                        and isinstance(valor.value, (int, float))
                        and not isinstance(valor.value, bool)):
                    yield nodo.lineno, clave.value, valor.value


class FuenteUnicaDominioTests(unittest.TestCase):

    def test_colocacion_no_repite_valores_de_defaults(self):
        hallazgos = []
        for nombre in FICHEROS:
            ruta = os.path.join(UI, nombre)
            for linea, clave, valor in _pares_literales(ruta):
                if clave in PROHIBIDOS and valor == PROHIBIDOS[clave]:
                    hallazgos.append(f"{nombre}:{linea} {clave}: {valor}")
        self.assertEqual(hallazgos, [],
                         "Valor de dominio escrito a mano; usar core/defaults.py:\n"
                         + "\n".join(hallazgos))


# --- Paso 5: constantes de dominio repetidas en la capa UI y en core/cad ----------------
VDO = os.path.join(RAIZ, "freecad", "vdo")
FICHEROS_PASO5 = (
    "ui/chassis_canvas.py", "ui/chassis_config.py", "ui/chassis_constantes.py",
    "ui/chassis_construccion.py", "ui/chassis_estado.py", "ui/chassis_widget.py",
    "ui/chassis_estilos.py", "ui/chassis_eventos.py",
    "ui/inspector_paginas.py", "ui/coco_unified_valores.py",
    "core/zocalo_core.py", "cad/zocalo.py",
    "core/reengrose_modelo.py", "ui/box_controller.py", "ui/box_canvas.py",
    "ui/reengrose_ui_construccion.py", "ui/inspector_pagina_pieza.py",
    "ui/box_construccion.py", "datos/formularios.py", "cad/panel.py", "core/dto.py",
)


class FuenteUnicaPaso5Tests(unittest.TestCase):

    def test_paso5_no_repite_pares_de_dominio(self):
        hallazgos = []
        for rel in FICHEROS_PASO5:
            ruta = os.path.join(VDO, rel)
            with open(ruta, encoding="utf-8") as f:
                fuente = f.read()
            for linea, nombre, valor in pares_dominio(fuente, rel):
                hallazgos.append(f"{rel}:{linea} {nombre}={valor}")
        self.assertEqual(hallazgos, [],
                         "Par nombre-valor de dominio escrito a mano; usar datos/valores.py "
                         "o core/defaults.py:\n" + "\n".join(hallazgos))


if __name__ == "__main__":
    unittest.main()
