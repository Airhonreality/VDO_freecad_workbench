"""D-04 (ronda 9): la cabecera del inspector muestra el PANEL que es objeto de trabajo.

Antes, ArbolInspectorMixin._on_selection_changed actualizaba la página de pieza para un PANEL
pero dejaba la cabecera (micro_header) con las medidas del último COCO mostrado. Ahora la
cabecera de un PANEL muestra sus medidas propias (Ancho, Largo, Espesor) y es de solo lectura,
porque escribir en ella cambiaría medidas de un COCO.

Se prueban dos parejas COCO/panel con Ancho distinto (800/310 y 650/240), para que ningún
valor quede fijado en el código.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt
from tests.test_creacion_publica_objeto_trabajo import _crear, _PanelDiferido


@requiere_freecad
@requiere_qt
class CabeceraPanelObjetoTrabajoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()

    def setUp(self):
        from freecad.vdo.ui.universal_inspector import VDOUniversalInspectorWidget

        self.doc = App.newDocument("TestCabeceraPanelObjetoTrabajo")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name
        self.insp = VDOUniversalInspectorWidget()
        self.addCleanup(self.insp.deleteLater)

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _crear_y_aceptar(self, clave, nombre, valor):
        panel = _PanelDiferido()
        obj = _crear(clave, nombre, panel)
        panel.aceptar(valor)
        return obj

    def _pareja(self, ancho_coco, ancho_panel, sufijo):
        """COCO aceptado y luego un Panel División aceptado: el caso del fallo 1."""
        coco = self._crear_y_aceptar("coco_4c", f"COCO_Cab_{sufijo}", ancho_coco)
        self.assertAlmostEqual(self.insp.micro_header.spin_w.value(), ancho_coco, places=3)
        panel = self._crear_y_aceptar("panel_division", f"Division_Cab_{sufijo}", ancho_panel)
        return coco, panel

    def test_panel_division_tras_aceptar_la_cabecera_muestra_su_ancho(self):
        _coco, panel = self._pareja(800.0, 310.0, "A")
        self.assertEqual(self.insp._obj_actual.Name, panel.Name)
        self.assertAlmostEqual(self.insp.micro_header.spin_w.value(), 310.0, places=3)

    def test_otra_pareja_de_anchos_tambien_se_muestra(self):
        _coco, panel = self._pareja(650.0, 240.0, "B")
        self.assertEqual(self.insp._obj_actual.Name, panel.Name)
        self.assertAlmostEqual(self.insp.micro_header.spin_w.value(), 240.0, places=3)

    def test_cabecera_de_panel_es_de_solo_lectura(self):
        self._pareja(800.0, 310.0, "C")
        cabecera = self.insp.micro_header
        for spin in (cabecera.spin_w, cabecera.spin_h, cabecera.spin_d, cabecera.spin_e):
            self.assertFalse(spin.isEnabled())

    def test_profundidad_no_aplica_al_panel(self):
        self._pareja(800.0, 310.0, "D")
        spin_d = self.insp.micro_header.spin_d
        # El panel no tiene profundidad propia: el campo queda en su valor especial, no en 580.
        self.assertEqual(spin_d.value(), spin_d.minimum())

    def test_volver_al_coco_restaura_sus_medidas_editables(self):
        coco, _panel = self._pareja(650.0, 240.0, "E")
        self.insp.mostrar_objeto(coco)
        cabecera = self.insp.micro_header
        self.assertAlmostEqual(cabecera.spin_w.value(), 650.0, places=3)
        self.assertTrue(cabecera.spin_w.isEnabled())


if __name__ == "__main__":
    unittest.main()
