"""Ronda 27 (D-32): un panel vertical dentro de un COCO conserva su pose relativa y su BoundBox.

El panel se crea con su COCO como padre (ParentCOCO) y se coloca con ΔX 0 respecto al COCO. Luego
se mueve el COCO. La orientación no cambia la pose (LocalPlacement) ni la pertenencia: el panel se
desplaza con el COCO, y su caja (X 565, Y 18, Z 2250) se desplaza con él sin cambiar de tamaño.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from tests.soporte.requisitos import requiere_freecad

_DOC = "TestPanelOrientacionCoco"


def _pose(x, y, z=0.0):
    return App.Placement(App.Vector(x, y, z), App.Rotation())


@requiere_freecad
class PanelVerticalEnCocoTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument(_DOC)
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def test_panel_vertical_en_coco_con_delta_x_cero_conserva_pose_y_caja(self):
        from freecad.vdo.cad.colocacion import escribir_pose
        from freecad.vdo.creacion import crear_modulo_interactivo

        coco = crear_modulo_interactivo("coco_4c", {"nombre": "COCO_Vertical"})
        coco.Placement = _pose(1000.0, 250.0, 0.0)
        self.doc.recompute()

        def colocar(obj, on_done, on_cancel):
            origen = coco.Placement.Base
            escribir_pose(obj, _pose(origen.x, origen.y + 50.0, origen.z))
            on_done()

        panel = crear_modulo_interactivo(
            "panel_estandar",
            {"nombre": "Columna_Vertical", "orientacion": "vertical",
             "largo": 2250.0, "ancho": 565.0, "espesor": 18.0,
             "usar_params": False, "parent_coco": coco},
            abrir_panel=lambda spec, obj, on_accept, on_cancel: on_accept(),
            colocar=colocar)
        self.doc.recompute()

        self.assertEqual(panel.ParentCOCO.Name, coco.Name)
        self.assertAlmostEqual(panel.LocalPlacement.Base.x, 0.0, places=6)
        caja_antes = panel.Shape.BoundBox
        relativa_antes = coco.Placement.inverse().multiply(panel.Placement)
        self.assertAlmostEqual(caja_antes.ZLength, 2250.0, places=6)

        coco.Placement = _pose(3000.0, 600.0, 0.0)
        self.doc.recompute()

        relativa_despues = coco.Placement.inverse().multiply(panel.Placement)
        self.assertAlmostEqual(relativa_despues.Base.x, relativa_antes.Base.x, places=6)
        self.assertAlmostEqual(relativa_despues.Base.y, relativa_antes.Base.y, places=6)
        self.assertAlmostEqual(relativa_despues.Base.z, relativa_antes.Base.z, places=6)

        caja_despues = panel.Shape.BoundBox
        self.assertAlmostEqual(caja_despues.XLength, 565.0, places=6)
        self.assertAlmostEqual(caja_despues.YLength, 18.0, places=6)
        self.assertAlmostEqual(caja_despues.ZLength, 2250.0, places=6)
        # El desplazamiento de la caja es el del COCO (ΔX 2000, ΔY 350, ΔZ 0).
        self.assertAlmostEqual(caja_despues.XMin - caja_antes.XMin, 2000.0, places=6)
        self.assertAlmostEqual(caja_despues.YMin - caja_antes.YMin, 350.0, places=6)
        self.assertAlmostEqual(caja_despues.ZMin - caja_antes.ZMin, 0.0, places=6)


if __name__ == "__main__":
    unittest.main()
