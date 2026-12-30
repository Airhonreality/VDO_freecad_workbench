"""La pertenencia de una puerta al COCO se decide por el centro de su hueco declarado.

El centro de la caja de la forma no sirve cuando la forma no está centrada en el hueco: la gola
recorta la hoja por arriba y su centro baja respecto al hueco. El centro del hueco sí cae en el
COCO. La Y sale de la caja de la forma (la puerta sobresale del plano del COCO).
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from tests.soporte.requisitos import requiere_freecad

_ALTO_COCO = 780.0
_FONDO_COCO = 580.0
_Z_COCO = 100.0
_SOBRE_BORDE = 10.0  # el centro del hueco queda a 10 mm sobre el borde inferior del COCO


def _config(nombre, apertura):
    from freecad.vdo.core.aperturas import APERTURA_TIRADOR
    return {"nombre": nombre, "tipo_sistema": "Batiente Vertical",
            "tipo_montaje": "Parche", "sentido_apertura": "Izquierda",
            "sistema_apertura": apertura or APERTURA_TIRADOR, "hardware_sku": "",
            "ancho": 400.0, "alto": 700.0, "espesor": 18, "vdo_vano_id": ""}


@requiere_freecad
class PertenenciaPorHuecoTests(unittest.TestCase):

    def setUp(self):
        self.doc = App.newDocument("TestPertenenciaHueco")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _coco(self):
        from freecad.vdo.creacion import crear_modulo_interactivo
        coco = crear_modulo_interactivo("coco_4c", {"nombre": "COCO_Hueco", "ancho": 955.0,
                                                    "alto": _ALTO_COCO,
                                                    "fondo_modulo": _FONDO_COCO})
        coco.Placement = App.Placement(App.Vector(0.0, 0.0, _Z_COCO), App.Rotation())
        self.doc.recompute()
        return coco

    def _puerta(self, nombre, apertura=None):
        from freecad.vdo.cad.puerta import make_puerta
        puerta = make_puerta(self.doc, _config(nombre, apertura))
        self.doc.recompute()
        return puerta

    def _colocar_con_hueco_en(self, puerta, centro_hueco):
        """Coloca la puerta, sin giro, con el centro de su hueco en ``centro_hueco`` (mundo).

        Usa aplicar_colocacion, el camino real de colocación. La Y del centro de la forma se
        conserva: el hueco se fija en X y Z, y la Y sale de la caja de la forma.
        """
        from freecad.vdo.cad.colocacion import (
            _forma_local, _hueco_declarado, ancla_local, aplicar_colocacion, preparar_colocacion)
        hx0, hx1, hz0, hz1 = _hueco_declarado(puerta)
        cy = _forma_local(puerta).BoundBox.Center.y
        hueco_local = App.Vector((hx0 + hx1) / 2.0, cy, (hz0 + hz1) / 2.0)
        desplazamiento = centro_hueco - hueco_local
        punto = desplazamiento + ancla_local(puerta)
        aplicar_colocacion(puerta, punto, preparar_colocacion(puerta))
        self.doc.recompute()

    def _centro_forma_mundo(self, puerta):
        from freecad.vdo.cad.colocacion import _forma_local
        return puerta.Placement.multVec(_forma_local(puerta).BoundBox.Center)

    def test_puerta_gola_con_hueco_dentro_queda_asociada_aunque_su_forma_salga(self):
        from freecad.vdo.core.aperturas import APERTURA_GOLA
        coco = self._coco()
        bb = coco.Shape.BoundBox
        puerta = self._puerta("Puerta_Gola", APERTURA_GOLA)
        centro_hueco = App.Vector((bb.XMin + bb.XMax) / 2.0, (bb.YMin + bb.YMax) / 2.0,
                                  bb.ZMin + _SOBRE_BORDE)
        self._colocar_con_hueco_en(puerta, centro_hueco)
        # Precondición: el centro de la forma queda fuera del COCO y el del hueco dentro.
        centro_forma = self._centro_forma_mundo(puerta)
        self.assertLess(centro_forma.z, bb.ZMin)
        self.assertGreaterEqual(centro_hueco.z, bb.ZMin)
        self.assertIsNotNone(puerta.ParentCOCO)
        self.assertEqual(puerta.ParentCOCO.Name, coco.Name)

    def test_parche_centrada_en_su_hueco_queda_asociada(self):
        # Guarda: la forma de parche sobresale 15 mm por cada lado, pero está centrada en el hueco,
        # así que su centro en X y Z coincide con el del hueco. La decisión no cambia.
        coco = self._coco()
        bb = coco.Shape.BoundBox
        puerta = self._puerta("Puerta_Parche")
        centro_hueco = App.Vector((bb.XMin + bb.XMax) / 2.0, (bb.YMin + bb.YMax) / 2.0,
                                  bb.ZMin + _SOBRE_BORDE)
        self._colocar_con_hueco_en(puerta, centro_hueco)
        self.assertIsNotNone(puerta.ParentCOCO)
        self.assertEqual(puerta.ParentCOCO.Name, coco.Name)

    def test_puerta_totalmente_fuera_de_todo_coco_no_se_asocia(self):
        coco = self._coco()
        bb = coco.Shape.BoundBox
        puerta = self._puerta("Puerta_Suelta")
        lejos = App.Vector(bb.XMin - 9000.0, (bb.YMin + bb.YMax) / 2.0, (bb.ZMin + bb.ZMax) / 2.0)
        self._colocar_con_hueco_en(puerta, lejos)
        self.assertIsNone(puerta.ParentCOCO)


if __name__ == "__main__":
    unittest.main()
