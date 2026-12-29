"""R30-02 (ronda 31, D-35): la barra superior de un PANEL usa las etiquetas del bloque de abajo.

Antes, la barra escribía el Ancho y el Largo en los campos W y H (rótulos de COCO), sin importar
la orientación. En horizontal ponía "565 W × 780 H" mientras el bloque decía "Largo 780". Ahora
la barra muestra el nombre de cada medida según la orientación, tomado de core/panel_core.py.

Dos casos de panel (horizontal y vertical, con medidas distintas) y un control de COCO, que
debe seguir con W y H.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt


@requiere_freecad
@requiere_qt
class BarraRotulosPanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()

    def setUp(self):
        from freecad.vdo.ui.universal_inspector import VDOUniversalInspectorWidget

        self.doc = App.newDocument("TestBarraRotulosPanel")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name
        self.insp = VDOUniversalInspectorWidget()
        self.addCleanup(self.insp.deleteLater)

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _panel(self, nombre, orientacion, largo, ancho):
        from freecad.vdo.creacion import crear_modulo_interactivo
        return crear_modulo_interactivo(
            "panel_estandar",
            {"nombre": nombre, "orientacion": orientacion, "largo": largo,
             "ancho": ancho, "espesor": 18.0, "usar_params": False})

    def _barra(self):
        """Textos que muestra la barra superior (valor con su rótulo o sufijo)."""
        cabecera = self.insp.micro_header
        return cabecera.spin_w.text(), cabecera.spin_h.text()

    def test_panel_horizontal_muestra_largo_y_ancho(self):
        obj = self._panel("Barra_H", "horizontal", 780.0, 565.0)
        self.insp.mostrar_objeto(obj)
        self.assertEqual(self._barra(), ("Ancho 565.0", "Largo 780.0"))

    def test_panel_vertical_muestra_ancho_y_alto(self):
        obj = self._panel("Barra_V", "vertical", 2250.0, 565.0)
        self.insp.mostrar_objeto(obj)
        self.assertEqual(self._barra(), ("Ancho 565.0", "Alto 2250.0"))

    def test_control_coco_sigue_con_w_y_h(self):
        from tests.test_creacion_publica_objeto_trabajo import _crear, _PanelDiferido

        panel = _PanelDiferido()
        coco = _crear("coco_4c", "Barra_COCO", panel)
        panel.aceptar(800.0)
        self.insp.mostrar_objeto(coco)
        self.assertEqual(self.insp.micro_header.spin_w.text(), "800.0 W")
        self.assertTrue(self.insp.micro_header.spin_h.text().endswith(" H"))


if __name__ == "__main__":
    unittest.main()
