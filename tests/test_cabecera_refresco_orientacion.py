"""R28-03 (ronda 29): la cabecera del panel se refresca al cambiar cualquiera de sus propiedades.

Antes, el vigía del inspector (ui/universal_inspector.py, _VigiaDimensiones) solo avisaba de las
dimensiones de un COCO. Tras cambiar la orientación de un panel existente, la cabecera seguía en
"Horizontal" hasta volver a seleccionarlo.

La regla es una sola: un cambio de propiedad del objeto que el inspector muestra recarga su cabecera.
Un cambio en otro objeto no la toca.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt


@requiere_freecad
@requiere_qt
class CabeceraRefrescoOrientacionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()

    def setUp(self):
        from freecad.vdo.ui.universal_inspector import VDOUniversalInspectorWidget

        self.doc = App.newDocument("TestCabeceraRefrescoOrientacion")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name
        self.insp = VDOUniversalInspectorWidget()
        self.addCleanup(self.insp.deleteLater)

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _panel(self, nombre, orientacion="horizontal", largo=800.0, ancho=580.0):
        from freecad.vdo.creacion import crear_modulo_interactivo
        obj = crear_modulo_interactivo(
            "panel_estandar",
            {"nombre": nombre, "orientacion": orientacion, "largo": largo, "ancho": ancho,
             "espesor": 18.0, "usar_params": False})
        self.doc.recompute()
        return obj

    def test_cambiar_orientacion_actualiza_la_cabecera_sin_reseleccionar(self):
        obj = self._panel("Refresco_Orientacion")
        self.insp.mostrar_objeto(obj)
        self.assertEqual(self.insp.pagina_pieza.lbl_orientacion.text(), "Horizontal")

        obj.VDO_Orientacion = "vertical"
        self.doc.recompute()

        self.assertEqual(self.insp.pagina_pieza.lbl_orientacion.text(), "Vertical")
        self.assertEqual(self.insp.pagina_pieza.clave_largo.text(), "Alto (mm):")

    def test_cambiar_una_medida_actualiza_la_cabecera_sin_reseleccionar(self):
        obj = self._panel("Refresco_Medida", largo=800.0, ancho=580.0)
        self.insp.mostrar_objeto(obj)

        obj.Largo = 1590.0
        self.doc.recompute()

        self.assertEqual(self.insp.pagina_pieza.lbl_largo.text(), "1590.0")

    def test_cambiar_otro_panel_no_toca_la_cabecera_del_mostrado(self):
        mostrado = self._panel("Refresco_Mostrado", orientacion="horizontal")
        otro = self._panel("Refresco_Otro", orientacion="horizontal")
        self.insp.mostrar_objeto(mostrado)

        otro.VDO_Orientacion = "vertical"
        self.doc.recompute()

        self.assertEqual(self.insp.pagina_pieza.lbl_orientacion.text(), "Horizontal")
        self.assertEqual(self.insp._obj_actual.Name, mostrado.Name)


if __name__ == "__main__":
    unittest.main()
