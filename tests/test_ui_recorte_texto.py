"""QA visual automático: ningún control de una línea recorta su texto en los paneles VDO.

Sustituye a la comprobación a ojo de la revisión visual V1 para el caso de texto cortado.
Anchos de 360 px (dock estrecho) y 560 px (dock ancho). Ver tests/soporte/recorte.py.
"""

from __future__ import annotations

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.recorte import buscar_recortes
from tests.soporte.requisitos import requiere_freecad, requiere_qt

ANCHOS = (360, 560)


def _vista(panel):
    """Un task panel de FreeCAD no es un widget: su contenido Qt está en ``form``."""
    return panel if hasattr(panel, "resize") else panel.form


@requiere_freecad
@requiere_qt
class RecorteTextoPanelesTests(unittest.TestCase):
    """Ningún QLabel, QPushButton ni QCheckBox de una línea recorta su texto."""

    @classmethod
    def setUpClass(cls):
        cls._app = qapplication()

    def setUp(self):
        from freecad.vdo.cad.cajon import make_cajon
        from freecad.vdo.cad.coco import make_coco
        from freecad.vdo.cad.puerta import make_puerta
        from freecad.vdo.cad.zocalo import make_zocalo
        self.doc = App.newDocument("TestRecorteTexto")
        self.coco = make_coco(self.doc, {"nombre": "COCO_RT", "ancho": 600.0, "alto": 720.0,
                                         "fondo_modulo": 580.0, "espesor": 18})
        self.zocalo = make_zocalo(self.doc, {"nombre": "ZOC_RT"})
        self.puerta = make_puerta(self.doc, {"nombre": "PUE_RT"})
        self.cajon = make_cajon(self.doc, {"nombre": "CAJ_RT"})
        self.doc.recompute()

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def _comprobar(self, panel, nombre):
        for ancho in ANCHOS:
            with self.subTest(panel=nombre, ancho=ancho):
                vista = _vista(panel)
                vista.resize(ancho, 900)
                vista.show()
                for _ in range(3):
                    self._app.processEvents()
                recortes = buscar_recortes(vista)
                vista.hide()
                self.assertEqual(recortes, [], "\n".join(str(r) for r in recortes))

    def test_panel_coco(self):
        from freecad.vdo.ui.coco_unified_task import CocoUnifiedTaskPanel
        self._comprobar(CocoUnifiedTaskPanel(obj=self.coco, auto_transaction=False), "coco")

    def test_panel_zocalo(self):
        from freecad.vdo.ui.zocalo_task import ZocaloTaskPanel
        self._comprobar(ZocaloTaskPanel(obj=self.zocalo, auto_transaction=False), "zocalo")

    def test_panel_puerta(self):
        from freecad.vdo.ui.puerta_task import PuertaTaskPanel
        self._comprobar(PuertaTaskPanel(obj=self.puerta, auto_transaction=False), "puerta")

    def test_panel_cajon(self):
        from freecad.vdo.ui.cajon_task import CajonTaskPanel
        self._comprobar(CajonTaskPanel(obj=self.cajon, auto_transaction=False), "cajon")

    def test_inspector_con_coco_cargado(self):
        from freecad.vdo.ui.universal_inspector import VDOUniversalInspectorWidget
        insp = VDOUniversalInspectorWidget()
        insp.cargar_coco(self.coco)
        self.addCleanup(insp.deleteLater)
        self._comprobar(insp, "inspector")


if __name__ == "__main__":
    unittest.main()
