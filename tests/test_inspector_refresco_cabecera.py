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


@requiere_freecad
@requiere_qt
class InspectorFlujoCrearModuloTests(unittest.TestCase):
    """Camino real de U (BUG-03 y BUG-CAB, ronda 2).

    Crear el COCO por el comando (crear_modulo_interactivo con el adaptador real
    ui/interfaz.abrir_panel), escribir Ancho en su panel, Aceptar, y comprobar la
    cabecera SIN reseleccionar el objeto. Solo se sustituyen FreeCADGui (sin GUI) y
    el dock del inspector (lookup de la ventana principal).
    """

    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()

    def setUp(self):
        import FreeCAD as App
        from freecad.vdo.cad.coco import make_coco
        from freecad.vdo.ui.universal_inspector import VDOUniversalInspectorWidget

        self.doc = App.newDocument("TestInspectorFlujoCrear")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name
        self.insp = VDOUniversalInspectorWidget()
        self.addCleanup(self.insp.deleteLater)
        # Estado previo: otro COCO era el mostrado (la cabecera lee 720 W).
        previo = make_coco(self.doc, {"nombre": "COCO_PREVIO", "ancho": 720.0,
                                      "alto": 720.0, "fondo_modulo": 580.0, "espesor": 18})
        self.doc.recompute()
        self.insp.cargar_coco(previo)

    def tearDown(self):
        import FreeCAD as App
        App.closeDocument(self.nombre_doc)

    def _crear_y_aceptar(self, ancho):
        import sys
        import types
        from unittest import mock

        from freecad.vdo.creacion import crear_modulo_interactivo
        from freecad.vdo.ui import interfaz

        mostrado = {}
        gui_falsa = types.SimpleNamespace(Control=types.SimpleNamespace(
            activeDialog=lambda: None,
            closeDialog=lambda: None,
            showDialog=lambda panel: mostrado.__setitem__("panel", panel)))
        dock = types.SimpleNamespace(inspector=self.insp)
        with mock.patch.dict(sys.modules, {"FreeCADGui": gui_falsa}), \
                mock.patch("freecad.vdo.ui.inspector_dock.obtener_o_crear_dock_inspector",
                           return_value=dock):
            crear_modulo_interactivo("coco_4c", {"nombre": "COCO_4C"},
                                     abrir_panel=interfaz.abrir_panel,
                                     colocar=lambda obj, on_done, on_cancel: None)
        panel = mostrado["panel"]
        panel.spin_ancho.setValue(ancho)
        self.assertTrue(panel.accept())

    def test_crear_coco_y_aceptar_800_muestra_800_sin_reseleccionar(self):
        self._crear_y_aceptar(800.0)
        self.assertAlmostEqual(self.insp.micro_header.spin_w.value(), 800.0, places=3)

    def test_crear_coco_y_aceptar_650_muestra_650_sin_reseleccionar(self):
        self._crear_y_aceptar(650.0)
        self.assertAlmostEqual(self.insp.micro_header.spin_w.value(), 650.0, places=3)


if __name__ == "__main__":
    unittest.main()
