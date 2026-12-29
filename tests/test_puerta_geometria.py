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

import json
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
        # LocalPlacement es la posición del objeto (el vano). El sobrante de la cara es geometría:
        # en el marco del vano, posición del objeto + mínimo de la forma = la hoja calculada a mano.
        self.assertAlmostEqual(puerta.LocalPlacement.Base.x, X_VANO, delta=EPS)
        self.assertAlmostEqual(puerta.LocalPlacement.Base.y, 0.0, delta=EPS)
        self.assertAlmostEqual(puerta.LocalPlacement.Base.z, Z_VANO, delta=EPS)
        # Caja de la forma en su marco local: Shape.BoundBox ya incluye el Placement del objeto.
        forma_local = puerta.Shape.copy()
        forma_local.Placement = App.Placement()
        caja = forma_local.BoundBox
        self.assertAlmostEqual(puerta.LocalPlacement.Base.x + caja.XMin, X_HOJA, delta=EPS)
        self.assertAlmostEqual(puerta.LocalPlacement.Base.y + caja.YMin, Y_HOJA, delta=EPS)
        self.assertAlmostEqual(puerta.LocalPlacement.Base.z + caja.ZMin, Z_HOJA, delta=EPS)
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


    def test_hoja_con_el_material_del_cuerpo_del_mueble(self):
        # QA-D14 (decisión del usuario): la hoja lleva el mismo material que el cuerpo del COCO.
        from freecad.vdo.cad.coco import make_coco
        from freecad.vdo.datos.valores import MELAMINA_ESTANDAR
        coco = make_coco(self.doc, {"nombre": "COCO_D19", "ancho": 600.0, "alto": 720.0,
                                    "fondo_modulo": 580.0, "espesor": 18})
        puerta = self._puerta("Parche")
        self.assertEqual(str(coco.VDO_Material_Ref), MELAMINA_ESTANDAR)
        self.assertEqual(str(puerta.VDO_Material_Ref), MELAMINA_ESTANDAR)
        self.assertNotIn("PENDIENTE", str(puerta.VDO_Paneles_JSON))
        pieza = json.loads(puerta.VDO_Paneles_JSON)[0]
        self.assertEqual(pieza["material_ref"], MELAMINA_ESTANDAR)

    def test_hoja_con_canto_en_los_cuatro_lados(self):
        # Convención de la puerta (core/facade_contract.cantos_por_sistema_apertura):
        # Tirador -> FX en norte, sur, este y oeste. FX = canto oculto (cad/finish). Ningún lado NONE.
        puerta = self._puerta("Parche")
        pieza = json.loads(puerta.VDO_Paneles_JSON)[0]
        self.assertEqual(pieza["cantos"], {"norte": "FX", "sur": "FX",
                                           "este": "FX", "oeste": "FX"})

    def test_csv_de_la_lista_lleva_material_y_cantos_de_la_hoja(self):
        import csv
        import os
        import tempfile
        from freecad.vdo.cad import lista_corte
        from freecad.vdo.cad.coco import make_coco
        make_coco(self.doc, {"nombre": "COCO_D19", "ancho": 600.0, "alto": 720.0,
                             "fondo_modulo": 580.0, "espesor": 18})
        self._puerta("Parche")
        self.doc.recompute()
        App.setActiveDocument(self.doc.Name)
        piezas = lista_corte.extraer_piezas_del_documento("todo")
        hojas = [p for p in piezas if p["nombre"] == "Puerta_D19_Hoja"]
        self.assertEqual(len(hojas), 1, "la hoja no está en la lista de corte")
        with tempfile.TemporaryDirectory() as tmp:
            ruta = os.path.join(tmp, "lista.csv")
            self.assertTrue(lista_corte.generar_csv_opencutlist(hojas, ruta))
            with open(ruta, encoding="utf-8", newline="") as fh:
                filas = list(csv.reader(fh))
        cabecera = filas[0]
        fila = next(f for f in filas[1:] if f and f[cabecera.index("Name")] == "Puerta_D19_Hoja")
        # Formato de _escribir_piezas_csv: "<espesor>mm_<referencia>_<tipo>" con el espesor flotante
        # del JSON (18.0), igual que las demás piezas del COCO.
        self.assertEqual(fila[cabecera.index("Material")], "18.0mm_melamina_standar")
        self.assertEqual(fila[cabecera.index("Edge N")], "FX")
        self.assertEqual(fila[cabecera.index("Edge S")], "FX")
        self.assertEqual(fila[cabecera.index("Edge E")], "FX")
        self.assertEqual(fila[cabecera.index("Edge W")], "FX")
        self.assertAlmostEqual(float(fila[cabecera.index("Length")]), W_HOJA, delta=EPS)
        self.assertAlmostEqual(float(fila[cabecera.index("Width")]), H_HOJA, delta=EPS)


if __name__ == "__main__":
    unittest.main()
