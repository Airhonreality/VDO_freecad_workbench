"""Lista de corte sobre un COCO real (requiere FreeCAD).

Contrasta la extracción de `cad/lista_corte` con el cálculo a mano de
`tests/test_lista_corte_optimizador.py`: COCO_4C 600 x 720 x 580 mm,
espesor 18 mm, una división vertical, valores por defecto.
"""

import unittest

import FreeCAD as App

from freecad.vdo.cad import coco as C
from freecad.vdo.cad import lista_corte as E
from freecad.vdo.cad import panel as P
from freecad.vdo.core.layout_matriz import Layout
from tests.soporte.requisitos import requiere_freecad

# rol -> (largo, ancho, espesor) a mano, en mm
ESPERADAS = {
    "lateral_izquierdo": (580.0, 702.0, 18.0),
    "lateral_derecho": (580.0, 702.0, 18.0),
    "base": (564.0, 580.0, 18.0),
    "techo": (600.0, 580.0, 18.0),
    "division_x": (571.0, 684.0, 18.0),
    "fondo": (570.0, 690.0, 6.0),
}


@requiere_freecad
class TestListaCorteCocoEjemplo(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestListaCorteCocoEjemplo")

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def _coco(self):
        layout = Layout()
        layout.add_column()  # una división vertical: dos columnas, una fila
        obj = C.make_coco(self.doc, {
            "nombre": "COCO_4C", "alto": 720, "ancho": 600,
            "fondo_modulo": 580, "espesor": 18,
            "divisiones": layout.dumps(),
        })
        self.doc.recompute()
        return obj

    def test_seis_piezas_con_medidas_a_mano(self):
        self._coco()
        piezas = E.extraer_piezas_del_documento("todo")
        self.assertEqual(len(piezas), 6)
        self.assertEqual(sorted(p["rol"] for p in piezas), sorted(
            ["lateral_izquierdo", "lateral_derecho", "base", "techo",
             "division_x", "fondo"]))
        for pieza in piezas:
            with self.subTest(rol=pieza["rol"]):
                esperado = ESPERADAS[pieza["rol"]]
                obtenido = (float(pieza["largo"]), float(pieza["ancho"]),
                            float(pieza["espesor"]))
                self.assertEqual(obtenido, esperado)
                self.assertEqual(int(pieza["cantidad"]), 1)

    def test_superficies_por_espesor_a_mano(self):
        self._coco()
        piezas = E.extraer_piezas_del_documento("todo")
        por_espesor = {}
        for p in piezas:
            por_espesor[float(p["espesor"])] = por_espesor.get(float(p["espesor"]), 0) \
                + float(p["largo"]) * float(p["ancho"])
        self.assertEqual(por_espesor[18.0], 1880004.0)
        self.assertEqual(por_espesor[6.0], 393300.0)

    def test_contenedor_materializado_no_se_cuenta_dos_veces(self):
        coco = self._coco()
        panel = P.crear_pieza(self.doc, {
            "nombre": "Panel_Hijo", "etiqueta": "Panel_Hijo",
            "orientacion": "horizontal", "usar_params": False,
            "cantos": {"norte": "RIG", "sur": "FX", "este": "FX", "oeste": "FX"},
            "largo": 500.0, "ancho": 300.0, "espesor": 18.0,
        })
        self.doc.recompute()
        coco.Hijos = [panel]
        self.doc.recompute()

        piezas = E.extraer_piezas_del_documento("todo")
        esperadas = E.extraer_piezas_panel(panel)
        self.assertEqual(len(piezas), len(esperadas))
        self.assertTrue(all(not p["nombre"].startswith("COCO_4C_") for p in piezas),
                        "el JSON del contenedor materializado no debe leerse")


if __name__ == "__main__":
    unittest.main()
