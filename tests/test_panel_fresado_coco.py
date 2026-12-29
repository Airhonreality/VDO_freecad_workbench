"""Ronda 26 (D-22): un panel fresado dentro de un COCO conserva su posición y su volumen.

El panel se crea como en la GUI: la factoría recibe el COCO como padre (ParentCOCO), el formulario
fija el fresado y la colocación lo deja con ΔX 0 respecto al COCO (la pose relativa, LocalPlacement,
tiene X = 0). Luego se mueve el COCO. La regla de posición es la del panel (LocalPlacement): el
panel sigue en su pose relativa y el fresado viaja con él; el volumen no cambia.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from tests.soporte.requisitos import requiere_freecad

_DOC = "TestPanelFresadoCoco"


def _pose(x, y, z=0.0):
    return App.Placement(App.Vector(x, y, z), App.Rotation())


@requiere_freecad
class PanelFresadoEnCocoTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument(_DOC)
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _coco_en(self, nombre, origen):
        from freecad.vdo.creacion import crear_modulo_interactivo
        coco = crear_modulo_interactivo("coco_4c", {"nombre": nombre})
        coco.Placement = _pose(*origen)
        self.doc.recompute()
        return coco

    def _panel_fresado_colocado(self, coco, largo, ancho, espesor, surcos, w, d, delta_y):
        """Crea el panel con su COCO como padre, fija el fresado y lo coloca con ΔX 0."""
        from freecad.vdo.cad.colocacion import escribir_pose
        from freecad.vdo.creacion import crear_modulo_interactivo

        def abrir_panel(spec, obj, on_accept, on_cancel):
            # El formulario escribe el fresado (ver test_panel_fresado_formulario); aquí se fija
            # directamente para no depender de la ventana.
            obj.VDO_Fresado_Surcos = surcos
            obj.VDO_Fresado_AnchoSurco = w
            obj.VDO_Fresado_Profundidad = d
            on_accept()

        def colocar(obj, on_done, on_cancel):
            # ΔX 0 respecto al COCO: el panel queda en el X del COCO; delta_y lo aparta en Y.
            origen = coco.Placement.Base
            escribir_pose(obj, _pose(origen.x, origen.y + delta_y, origen.z))
            on_done()

        panel = crear_modulo_interactivo(
            "panel_estandar",
            {"nombre": "Columna_En_Coco", "orientacion": "vertical",
             "largo": largo, "ancho": ancho, "espesor": espesor,
             "usar_params": False, "parent_coco": coco},
            abrir_panel=abrir_panel, colocar=colocar)
        self.doc.recompute()
        return panel

    def test_el_panel_queda_con_delta_x_cero_y_su_fresado(self):
        coco = self._coco_en("COCO_Fresado_A", (1000.0, 250.0, 0.0))
        largo, ancho, espesor = 2250.0, 565.0, 18.0
        panel = self._panel_fresado_colocado(coco, largo, ancho, espesor, 4, 6.0, 8.0, 50.0)

        self.assertEqual(panel.ParentCOCO.Name, coco.Name)
        self.assertAlmostEqual(panel.LocalPlacement.Base.x, 0.0, places=6)
        self.assertAlmostEqual(panel.LocalPlacement.Base.y, 50.0, places=6)
        self.assertAlmostEqual(panel.Shape.Volume,
                               ancho * largo * espesor - 4 * 6.0 * 8.0 * largo, delta=1.0)

    def test_al_mover_el_coco_el_panel_conserva_su_pose_relativa_y_su_volumen(self):
        coco = self._coco_en("COCO_Fresado_B", (1000.0, 250.0, 0.0))
        largo, ancho, espesor = 1590.0, 1035.0, 18.0
        surcos, w, d = 3, 10.0, 5.0
        panel = self._panel_fresado_colocado(coco, largo, ancho, espesor, surcos, w, d, 0.0)
        relativa_antes = coco.Placement.inverse().multiply(panel.Placement)
        volumen_antes = panel.Shape.Volume

        coco.Placement = _pose(3000.0, 600.0, 0.0)
        self.doc.recompute()

        relativa_despues = coco.Placement.inverse().multiply(panel.Placement)
        self.assertAlmostEqual(relativa_despues.Base.x, relativa_antes.Base.x, places=6)
        self.assertAlmostEqual(relativa_despues.Base.y, relativa_antes.Base.y, places=6)
        self.assertAlmostEqual(relativa_despues.Base.z, relativa_antes.Base.z, places=6)
        self.assertAlmostEqual(panel.Shape.Volume, volumen_antes, delta=1.0)
        self.assertAlmostEqual(panel.Shape.Volume,
                               ancho * largo * espesor - surcos * w * d * largo, delta=1.0)

        # Los surcos viajan con el panel: su centro sigue fuera del sólido en la nueva posición.
        # Vertical (D-32): surcos en X (ancho), profundidad en Y, a lo largo de Z (alto).
        paso = ancho / (surcos + 1)
        for k in range(1, surcos + 1):
            with self.subTest(surco=k):
                local = App.Vector(paso * k, espesor - d / 2.0, largo / 2.0)
                punto = panel.Placement.multVec(local)
                self.assertFalse(panel.Shape.isInside(punto, 1e-6, True))
        # Control: entre dos surcos el tablero sigue macizo (la comprobación anterior no es trivial).
        entre = panel.Placement.multVec(App.Vector(paso * 0.5, espesor / 2.0, largo / 2.0))
        self.assertTrue(panel.Shape.isInside(entre, 1e-6, True))


if __name__ == "__main__":
    unittest.main()
