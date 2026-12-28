"""QA-D19 (parte 2): geometría de la puerta independiente (PuertaFeature).

La puerta independiente la crea el panel de puerta (ui/puerta_task) con el formulario, que
guarda la ETIQUETA de montaje ("Parche"), no el valor ("parche"). Esta prueba fija:

- La hoja de parche con medida de vano W x H = 400 x 700 y espesor 18, por cálculo a mano:
    * Parche: fachada = W + 2*solape - holgura = 400 + 32 - 2 = 430
              alto    = H + 2*solape - holgura = 700 + 32 - 2 = 730
      (solape 16, holgura 2: facade_contract).
    * Centrada en el vano: sobresale (430 - 400) / 2 = 15 mm por cada lado.
    * El panel se apoya en el plano exterior: Y = -18 (espesor).
- La etiqueta "Parche", que es la que guarda el formulario, se conserva en TipoMontaje.
- La pieza que exporta la lista de corte lleva largo 430 y ancho 730, espesor 18.
"""

import unittest

import FreeCAD as App

from freecad.vdo.core.aperturas import APERTURA_TIRADOR
from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt

EPS = 0.01  # mm

# Vano del caso: origen (100, 50) en el COCO, medida W x H = 400 x 700, espesor 18.
X_VANO, Z_VANO = 100.0, 50.0
W_VANO, H_VANO, ESPESOR = 400.0, 700.0, 18.0

# Cálculo a mano (ver cabecera).
SOLAPE, HOLGURA = 16.0, 2.0
W_HOJA = W_VANO + 2 * SOLAPE - HOLGURA       # 430
H_HOJA = H_VANO + 2 * SOLAPE - HOLGURA       # 730
SOBRE_LADO = (W_HOJA - W_VANO) / 2           # 15
X_HOJA = X_VANO - SOBRE_LADO                 # 85
Z_HOJA = Z_VANO - (H_HOJA - H_VANO) / 2      # 35
Y_HOJA = -ESPESOR                            # -18, plano exterior


def _config(montaje):
    return {"nombre": "Puerta_D19", "tipo_sistema": "Batiente Vertical",
            "tipo_montaje": montaje, "sentido_apertura": "Izquierda",
            "sistema_apertura": APERTURA_TIRADOR, "hardware_sku": "",
            "ancho": W_VANO, "alto": H_VANO, "espesor": int(ESPESOR),
            "pos_x": X_VANO, "pos_y": 0.0, "pos_z": Z_VANO}


@requiere_freecad
@requiere_qt
class PuertaIndependienteGeometriaTests(unittest.TestCase):

    def setUp(self):
        qapplication()
        self.doc = App.newDocument("DocPuertaD19")

    def tearDown(self):
        App.closeDocument("DocPuertaD19")

    def _puerta(self, montaje):
        from freecad.vdo.cad.puerta import make_puerta
        obj = make_puerta(self.doc, _config(montaje))
        self.doc.recompute()
        return obj

    def test_hoja_parche_centrada_en_el_vano(self):
        puerta = self._puerta("Parche")
        self.assertIsNotNone(puerta)
        # El formulario guarda la etiqueta; el enumerado no admite el valor "parche".
        self.assertEqual(str(puerta.TipoMontaje), "Parche")
        self.assertAlmostEqual(puerta.Shape.BoundBox.XLength, W_HOJA, delta=EPS)
        self.assertAlmostEqual(puerta.Shape.BoundBox.ZLength, H_HOJA, delta=EPS)
        self.assertAlmostEqual(puerta.Shape.BoundBox.YLength, ESPESOR, delta=EPS)
        self.assertAlmostEqual(puerta.LocalPlacement.Base.x, X_HOJA, delta=EPS)
        self.assertAlmostEqual(puerta.LocalPlacement.Base.y, Y_HOJA, delta=EPS)
        self.assertAlmostEqual(puerta.LocalPlacement.Base.z, Z_HOJA, delta=EPS)
        # Centro de la hoja = centro del vano en X y en Z.
        self.assertAlmostEqual(X_HOJA + W_HOJA / 2, X_VANO + W_VANO / 2, delta=EPS)
        self.assertAlmostEqual(Z_HOJA + H_HOJA / 2, Z_VANO + H_VANO / 2, delta=EPS)
        # Sobresale 15 mm por lado en X: la hoja cubre el vano con solape.
        self.assertAlmostEqual(X_VANO - X_HOJA, SOBRE_LADO, delta=EPS)
        self.assertAlmostEqual((X_HOJA + W_HOJA) - (X_VANO + W_VANO), SOBRE_LADO, delta=EPS)

    def test_pieza_de_la_lista_de_corte_con_las_medidas_de_la_hoja(self):
        import json
        puerta = self._puerta("Parche")
        piezas = json.loads(puerta.VDO_Paneles_JSON)
        self.assertEqual(len(piezas), 1)
        pieza = piezas[0]
        self.assertAlmostEqual(float(pieza["largo"]), W_HOJA, delta=EPS)
        self.assertAlmostEqual(float(pieza["ancho"]), H_HOJA, delta=EPS)
        self.assertAlmostEqual(float(pieza["espesor"]), ESPESOR, delta=EPS)


if __name__ == "__main__":
    unittest.main()
