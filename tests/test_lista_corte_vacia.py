"""QA-D20: la lista de corte sin piezas muestra un estado vacío y no falla.

Panel 08f (CuttingListPreviewPanel) con lista vacía y un documento que tiene
objetos VDO: no debe colorear nada, debe mostrar el texto de estado vacío y
el botón Aceptar debe estar deshabilitado.
"""

from __future__ import annotations

import importlib
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt

TEXTO_VACIO = "Sin piezas: añade un mueble o un COCO"


@requiere_freecad
@requiere_qt
class ListaCorteVaciaTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()

    def setUp(self):
        from freecad.vdo.cad.coco import make_coco
        self.doc = App.newDocument("TestListaCorteVacia")
        App.setActiveDocument(self.doc.Name)
        make_coco(self.doc, {"nombre": "COCO_LV", "ancho": 600.0, "alto": 720.0,
                             "fondo_modulo": 580.0, "espesor": 18})
        self.doc.recompute()

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def test_lista_vacia_muestra_estado_vacio_sin_fallar(self):
        from freecad.vdo.qt_compat import QtWidgets
        clp = importlib.import_module("freecad.vdo.ui.cutting_list_preview")
        panel = clp.CuttingListPreviewPanel([], "todo")
        textos = [e.text() for e in panel.form.findChildren(QtWidgets.QLabel)]
        self.assertTrue(any(TEXTO_VACIO in t for t in textos), textos)
        self.assertEqual(panel.piezas_coloreadas, [])

    def test_lista_vacia_deshabilita_aceptar(self):
        from freecad.vdo.qt_compat import QtWidgets
        clp = importlib.import_module("freecad.vdo.ui.cutting_list_preview")
        panel = clp.CuttingListPreviewPanel([], "todo")
        aceptar = [b for b in panel.form.findChildren(QtWidgets.QPushButton)
                   if "Aceptar" in b.text()]
        self.assertEqual(len(aceptar), 1)
        self.assertFalse(aceptar[0].isEnabled())

    def test_cancelar_con_lista_vacia_no_falla(self):
        clp = importlib.import_module("freecad.vdo.ui.cutting_list_preview")
        panel = clp.CuttingListPreviewPanel([], "todo")
        panel._restaurar_colores()  # lo que hace Cancelar antes de cerrar


if __name__ == "__main__":
    unittest.main()
