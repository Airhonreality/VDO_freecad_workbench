"""El vano manda: medidas de la puerta vinculada y posición de las hojas de la corrediza.

- Puerta ligada a vano (VDO_Vano_ID no vacío): Ancho y Alto solo lectura en el editor.
- Puerta suelta (sin vano): Ancho y Alto editables.
- Corrediza: cada hoja queda dentro de la envolvente W x H del vano. Antes el desplazamiento
  se aplicaba dos veces (Placement + transformShape) y la segunda hoja salía fuera.
"""

import unittest

import FreeCAD as App

from freecad.vdo.core.aperturas import APERTURA_TIRADOR
from freecad.vdo.cad.puerta import make_puerta
from tests.soporte.requisitos import requiere_freecad

TOL = 1e-3


def _config(**extra):
    base = {"nombre": "Puerta_Vano", "tipo_sistema": "Batiente Vertical",
            "tipo_montaje": "Parche", "sentido_apertura": "Izquierda",
            "sistema_apertura": APERTURA_TIRADOR, "hardware_sku": "",
            "ancho": 400.0, "alto": 700.0, "espesor": 18}
    base.update(extra)
    return base


def _solo_lectura(obj, propiedad):
    return "ReadOnly" in obj.getEditorMode(propiedad)


@requiere_freecad
class MedidasVinculadasTests(unittest.TestCase):

    def setUp(self):
        self.doc = App.newDocument("MedidasVano")

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def test_puerta_con_vano_bloquea_ancho_y_alto(self):
        p = make_puerta(self.doc, _config(vdo_vano_id="(0,0)"))
        self.doc.recompute()
        self.assertTrue(_solo_lectura(p, "Ancho"))
        self.assertTrue(_solo_lectura(p, "Alto"))

    def test_puerta_suelta_deja_ancho_y_alto_editables(self):
        p = make_puerta(self.doc, _config(vdo_vano_id=""))
        self.doc.recompute()
        self.assertFalse(_solo_lectura(p, "Ancho"))
        self.assertFalse(_solo_lectura(p, "Alto"))

    def test_corrediza_hojas_dentro_de_la_envolvente_del_vano(self):
        W, H = 1034.0, 744.0
        p = make_puerta(self.doc, _config(nombre="Corr_Vano", tipo_sistema="Corrediza",
                                          ancho=W, alto=H, tipo_montaje="Embebida"))
        self.doc.recompute()
        caja = p.Shape.BoundBox
        self.assertGreaterEqual(caja.XMin, -TOL)
        self.assertLessEqual(caja.XMax, W + TOL)
        self.assertLessEqual(caja.ZMax, H + TOL)


if __name__ == "__main__":
    unittest.main()
