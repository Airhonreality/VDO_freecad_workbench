"""Regresión BUG-03 (U): la cabecera del inspector refleja las medidas del COCO
que cambian por otro escritor (panel de creación, deshacer, recálculo).

Antes, la cabecera se cargaba solo al cambiar la selección: tras Aceptar el panel
seguía mostrando el valor de la carga anterior (600 W), aunque el modelo tuviera 800.
"""

import unittest

try:
    import FreeCAD as App
except ImportError:  # sin FreeCAD la clase se omite (requiere_freecad)
    App = None

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt


@requiere_freecad
@requiere_qt
class InspectorRefrescaCabeceraTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()

    def setUp(self):
        from freecad.vdo.cad.coco import make_coco
        from freecad.vdo.ui.universal_inspector import VDOUniversalInspectorWidget

        self.doc = App.newDocument("TestInspectorRefresco")
        self.nombre_doc = self.doc.Name
        self.obj = make_coco(self.doc, {"nombre": "COCO_R", "ancho": 600.0,
                                        "alto": 720.0, "fondo_modulo": 580.0,
                                        "espesor": 18})
        self.doc.recompute()
        self.insp = VDOUniversalInspectorWidget()
        self.addCleanup(self.insp.deleteLater)
        self.insp.cargar_coco(self.obj)

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def test_cambio_de_ancho_en_el_modelo_llega_a_la_cabecera(self):
        from freecad.vdo.cad.coco import asignar_dimensiones_coco
        asignar_dimensiones_coco(self.obj, {"ancho": 800.0})
        self.doc.recompute()
        self.assertAlmostEqual(self.insp.micro_header.spin_w.value(), 800.0, places=3)

    def test_cambio_de_alto_con_otro_valor_llega_a_la_cabecera(self):
        from freecad.vdo.cad.coco import asignar_dimensiones_coco
        asignar_dimensiones_coco(self.obj, {"alto": 950.0})
        self.doc.recompute()
        self.assertAlmostEqual(self.insp.micro_header.spin_h.value(), 950.0, places=3)

    def test_aceptar_panel_con_ancho_800_actualiza_la_cabecera(self):
        # Camino real de U: el panel COCO escribe Ancho al aceptar y la cabecera debe
        # mostrar ese valor sin volver a seleccionar el objeto.
        from freecad.vdo.ui.coco_unified_task import CocoUnifiedTaskPanel
        panel = CocoUnifiedTaskPanel(self.obj, on_accept=None, on_cancel=None,
                                     auto_transaction=False)
        panel.spin_ancho.setValue(800.0)
        self.assertTrue(panel.accept())
        self.assertAlmostEqual(float(self.obj.Ancho), 800.0, places=3)
        self.assertAlmostEqual(self.insp.micro_header.spin_w.value(), 800.0, places=3)

    def test_aceptar_panel_con_otro_ancho_actualiza_la_cabecera(self):
        # Caso distinto de la referencia: la corrección no depende del ancho 800.
        from freecad.vdo.ui.coco_unified_task import CocoUnifiedTaskPanel
        panel = CocoUnifiedTaskPanel(self.obj, on_accept=None, on_cancel=None,
                                     auto_transaction=False)
        panel.spin_ancho.setValue(650.0)
        self.assertTrue(panel.accept())
        self.assertAlmostEqual(self.insp.micro_header.spin_w.value(), 650.0, places=3)


if __name__ == "__main__":
    unittest.main()
