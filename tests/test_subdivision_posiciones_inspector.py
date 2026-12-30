"""D-23 (ronda 31): el inspector de vanos aplica las posiciones de baldas sobre un COCO real.

La configuración llega como la entrega el formulario (modo "posiciones" y texto "300; 1200").
Dos vanos: 2250 con un divisor a 590 mm desde arriba, y 1500 con baldas a 300 y 1200 mm desde
abajo. Un conjunto no válido avisa al usuario y no cambia el COCO. El modo equitativo no cambia.
El campo del formulario va en un cambio aparte (pendiente de decisión sobre el snapshot F-UI-2).
"""

from __future__ import annotations

import unittest
from unittest import mock

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt

ESPESOR = 18.0
MODULO_AVISO = "freecad.vdo.ui.inspector_acciones.avisar_medida_invalida"


@requiere_freecad
@requiere_qt
class InspectorPosicionesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()

    def setUp(self):
        from freecad.vdo.ui.universal_inspector import VDOUniversalInspectorWidget

        self.doc = App.newDocument("TestSubdivisionPosiciones")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name
        self.insp = VDOUniversalInspectorWidget()
        self.addCleanup(self.insp.deleteLater)

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _coco(self, nombre, alto_vano):
        from freecad.vdo.cad.coco import make_coco
        from freecad.vdo.core.layout_matriz import Layout

        coco = make_coco(self.doc, {"nombre": nombre, "alto": alto_vano + 2 * ESPESOR,
                                    "ancho": 600.0, "fondo_modulo": 580.0})
        coco.VDO_Divisiones = Layout().dumps()
        self.doc.recompute()
        self.insp.mostrar_objeto(coco)
        return coco

    def _aplicar(self, texto, eje="Y", modo="posiciones"):
        from freecad.vdo.core.layout_matriz import Layout

        # El habitante lleva el id de la celda (la página lo emite así), no su etiqueta.
        celda_id = Layout.loads(self.insp._obj_actual.VDO_Divisiones).find_label("(x1, y1)").id
        cfg = {"tipo": "subdividir", "celda": celda_id, "eje": eje, "n_partes": 2,
               "modo": modo, "posiciones_texto": texto}
        self.insp._on_habitante_vano_cambiado("subdividir", cfg)

    def _posiciones(self, coco):
        from freecad.vdo.core.layout_matriz import Layout

        return Layout.loads(coco.VDO_Divisiones).find_label("(x1, y1)").posiciones

    def test_divisor_a_590_desde_arriba_en_vano_de_2250(self):
        coco = self._coco("COCO_Insp_2250", 2250.0)
        self._aplicar(str(2250.0 - 590.0 - ESPESOR))
        self.assertEqual(self._posiciones(coco), [2250.0 - 590.0 - ESPESOR])

    def test_baldas_a_300_y_1200_desde_abajo_en_vano_de_1500(self):
        coco = self._coco("COCO_Insp_1500", 1500.0)
        self._aplicar("300; 1200")
        self.assertEqual(self._posiciones(coco), [300.0, 1200.0])

    def test_conjunto_no_valido_avisa_y_no_cambia_el_coco(self):
        coco = self._coco("COCO_Insp_Malo", 1500.0)
        antes = coco.VDO_Divisiones
        with mock.patch(MODULO_AVISO) as aviso:
            self._aplicar("300; 310")
        aviso.assert_called_once()
        self.assertEqual(coco.VDO_Divisiones, antes)

    def test_modo_equitativo_no_cambia(self):
        coco = self._coco("COCO_Insp_Igual", 1500.0)
        self._aplicar("", modo="equitativo")
        self.assertIsNone(self._posiciones(coco))
        from freecad.vdo.core.layout_matriz import Layout
        # Dos partes iguales: una balda en el centro del vano (sin posiciones explícitas).
        hijos = Layout.loads(coco.VDO_Divisiones).find_label("(x1, y1)").children
        self.assertEqual(len(hijos), 2)


if __name__ == "__main__":
    unittest.main()
