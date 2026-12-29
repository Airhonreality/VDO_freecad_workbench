"""R21-01 (ronda 22): Esc cierra solo el desplegable abierto; sin desplegable, cancela el comando.

FreeCAD llama `reject()` del panel al pulsar Esc. Antes, `reject()` cancelaba siempre, aunque
el usuario solo quisiera cerrar la lista de un desplegable: se perdía el COCO ya medido.

La regla está en la base común de los paneles (ui/task_base.py), así que se prueban dos
paneles distintos (COCO con desplegables y Panel División con campo de fórmula). El popup
abierto se simula: la prueba no depende de la plataforma Qt ni de una ventana real.
"""

from __future__ import annotations

import unittest
from unittest import mock

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt


@requiere_freecad
@requiere_qt
class EscCierraDesplegableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()

    def setUp(self):
        self.doc = App.newDocument("TestEscDesplegable")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _paneles(self):
        from freecad.vdo.cad.coco import make_coco
        from freecad.vdo.creacion import crear_modulo_interactivo
        from freecad.vdo.ui.coco_unified_task import CocoUnifiedTaskPanel
        from freecad.vdo.ui.panel_task import PanelTaskPanel

        coco = make_coco(self.doc, {"nombre": "COCO_Esc", "ancho": 600.0,
                                    "alto": 720.0, "fondo_modulo": 580.0, "espesor": 18})
        division = crear_modulo_interactivo("panel_division", {"nombre": "Division_Esc"})
        self.doc.recompute()
        paneles = [
            CocoUnifiedTaskPanel(coco, on_accept=None, on_cancel=None, auto_transaction=False),
            PanelTaskPanel(division, on_accept=None, on_cancel=None, auto_transaction=False),
        ]
        for panel in paneles:
            self.addCleanup(panel.form.deleteLater)
        return paneles

    def test_esc_con_desplegable_abierto_cierra_solo_el_desplegable(self):
        from freecad.vdo.qt_compat import QtWidgets

        for panel in self._paneles():
            with self.subTest(panel=type(panel).__name__):
                cancelar = mock.Mock()
                panel._vdo_on_cancel = cancelar
                popup = mock.Mock()
                with mock.patch.object(QtWidgets.QApplication, "activePopupWidget",
                                       return_value=popup):
                    resultado = panel.reject()

                popup.close.assert_called_once_with()
                self.assertFalse(resultado,
                                 "con desplegable abierto el panel no debe cerrarse")
                cancelar.assert_not_called()

    def test_esc_sin_desplegable_cancela_el_comando(self):
        from freecad.vdo.qt_compat import QtWidgets

        for panel in self._paneles():
            with self.subTest(panel=type(panel).__name__):
                cancelar = mock.Mock()
                panel._vdo_on_cancel = cancelar
                with mock.patch.object(QtWidgets.QApplication, "activePopupWidget",
                                       return_value=None):
                    resultado = panel.reject()

                self.assertTrue(resultado)
                # El cancel del flujo se programa con singleShot(0): se fuerza la entrega.
                self._qapp.processEvents()
                cancelar.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
