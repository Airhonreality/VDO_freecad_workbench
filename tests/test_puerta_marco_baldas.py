"""Ronda 33 (D-37, D-24): marco común y baldas interiores de la puerta (geometría).

Configuración A: 450 x 590, marco 40, espesor 18, balda en 300, Relleno Vidrio.
Configuración B: 600 x 800, marco 40, espesor 18, baldas en 300 y 600, Relleno Vidrio.
Las cifras esperadas están calculadas a mano (ver la cabecera de cada prueba). Las pruebas
de comportamiento por defecto fijan volumen y BoundBox medidos en HEAD antes del cambio.

Basculante Horizontal con Embebida no tiene cazoletas ni fachada, así que su volumen es W*H*t
exacto y las fórmulas se comprueban sin redondeos. La conservación con cazoletas se mide
en batiente.
"""

import unittest

import FreeCAD as App

from freecad.vdo.core.aperturas import APERTURA_TIRADOR
from tests.soporte.requisitos import requiere_freecad

TOL_VOL = 1e-3  # mm^3
TOL_MM = 1e-3


def _config(tipo_sistema, montaje, W, H, sentido="Izquierda", nombre="P_marco"):
    return {"nombre": nombre, "tipo_sistema": tipo_sistema, "tipo_montaje": montaje,
            "sentido_apertura": sentido, "sistema_apertura": APERTURA_TIRADOR,
            "hardware_sku": "", "ancho": W, "alto": H, "espesor": 18,
            "pos_x": 0.0, "pos_y": 0.0, "pos_z": 0.0}


def _solidos_con_volumen(obj, volumen, tol=TOL_VOL):
    return [s for s in obj.Shape.Solids if abs(s.Volume - volumen) < tol]


@requiere_freecad
class MarcoYBaldasGeometriaTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("DocMarcoBaldas")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _puerta(self, tipo_sistema="Basculante Horizontal", montaje="Embebida", W=450.0,
                H=590.0, sentido="Izquierda"):
        from freecad.vdo.cad.puerta import make_puerta
        obj = make_puerta(self.doc, _config(tipo_sistema, montaje, W, H, sentido))
        self.doc.recompute()
        return obj

    def _con_marco(self, obj, marco=40.0, baldas="", relleno="Vidrio", espesor_balda=18.0):
        obj.AnchoMarco = marco
        obj.PosicionesBaldas = baldas
        obj.EspesorBalda = espesor_balda
        obj.Relleno = relleno
        self.doc.recompute()
        return obj

    # --- Configuración A: 450 x 590 ------------------------------------------------------

    def test_a_marco_y_balda_en_la_forma(self):
        # Basculante Embebida: cuerpo 450 x 590 x 18, sin cazoletas.
        # V_marco = (2*(450+590) - 4*40) * 40 * 18 = 1382400
        # V_balda = (450 - 80) * 18 * 18 = 119880, en Z [300, 318]
        obj = self._con_marco(self._puerta(W=450.0, H=590.0), baldas="300")
        self.assertEqual(len(obj.Shape.Solids), 4, "marco, dos tramos de relleno y una balda")
        marco = _solidos_con_volumen(obj, 1382400.0)
        self.assertEqual(len(marco), 1, "el marco es un único sólido")
        balda = _solidos_con_volumen(obj, 119880.0)
        self.assertEqual(len(balda), 1, "la balda es un único sólido")
        bb = balda[0].BoundBox
        self.assertAlmostEqual(bb.ZMin, 300.0, delta=TOL_MM)
        self.assertAlmostEqual(bb.ZLength, 18.0, delta=TOL_MM)
        self.assertAlmostEqual(bb.XMin, 40.0, delta=TOL_MM)
        self.assertAlmostEqual(bb.XLength, 370.0, delta=TOL_MM)

    def test_a_volumen_total_es_el_de_la_puerta(self):
        # Sin cazoletas: marco + relleno + balda = 450 * 590 * 18 = 4779000
        obj = self._con_marco(self._puerta(W=450.0, H=590.0), baldas="300")
        self.assertAlmostEqual(obj.Shape.Volume, 450.0 * 590.0 * 18.0, delta=TOL_VOL)

    # --- Configuración B: 600 x 800 ------------------------------------------------------

    def test_b_dos_baldas_y_marco(self):
        # V_marco = (2*(600+800) - 4*40) * 40 * 18 = 1900800
        # V_balda = (600 - 80) * 18 * 18 = 168480, en Z [300, 318] y [600, 618]
        obj = self._con_marco(self._puerta(W=600.0, H=800.0), baldas="600; 300")
        self.assertEqual(len(obj.Shape.Solids), 6, "marco, tres tramos de relleno y dos baldas")
        self.assertEqual(len(_solidos_con_volumen(obj, 1900800.0)), 1)
        baldas = _solidos_con_volumen(obj, 168480.0)
        self.assertEqual(len(baldas), 2)
        self.assertEqual(sorted(round(b.BoundBox.ZMin, 3) for b in baldas), [300.0, 600.0])

    def test_b_volumen_total_es_el_de_la_puerta(self):
        # 600 * 800 * 18 = 8640000
        obj = self._con_marco(self._puerta(W=600.0, H=800.0), baldas="600; 300")
        self.assertAlmostEqual(obj.Shape.Volume, 600.0 * 800.0 * 18.0, delta=TOL_VOL)

    # --- Propiedades del marco y del relleno ---------------------------------------------

    def test_relleno_vidrio_y_panel_dan_la_misma_geometria(self):
        panel = self._con_marco(self._puerta(W=450.0, H=590.0), baldas="300", relleno="Panel")
        vidrio = self._con_marco(self._puerta(W=450.0, H=590.0), baldas="300", relleno="Vidrio")
        self.assertAlmostEqual(panel.Shape.Volume, vidrio.Shape.Volume, delta=TOL_VOL)
        for eje in ("XMin", "XMax", "YMin", "YMax", "ZMin", "ZMax"):
            self.assertAlmostEqual(getattr(panel.Shape.BoundBox, eje),
                                   getattr(vidrio.Shape.BoundBox, eje), delta=TOL_MM)

    def test_batiente_con_cazoletas_no_quita_volumen_al_cuerpo(self):
        # Batiente con cazoletas: el marco sólido sustituye la franja exterior, así que el total
        # queda entre el cuerpo taladrado y la caja sin taladrar.
        control = self._puerta(tipo_sistema="Batiente Vertical", montaje="Embebida",
                               W=450.0, H=590.0)
        v_cuerpo = control.Shape.Volume
        obj = self._con_marco(self._puerta(tipo_sistema="Batiente Vertical",
                                           montaje="Embebida", W=450.0, H=590.0),
                              marco=40.0, baldas="300")
        self.assertGreater(v_cuerpo, 0.0)
        self.assertGreaterEqual(obj.Shape.Volume, v_cuerpo - TOL_VOL)
        self.assertLessEqual(obj.Shape.Volume, 450.0 * 590.0 * 18.0 + TOL_VOL)

    def test_dos_hojas_marco_una_vez(self):
        # Corrediza de dos hojas (600 x 800): el marco es un único anillo sobre la envolvente
        # del conjunto. El conjunto mide X 600 (= W), Z 767 y profundidad D = 40 (paso 22 + 18).
        # V_marco = (2*(600+767) - 4*40) * 40 * 40 = 2574 * 40 * 40 = 4118400
        control = self._puerta(tipo_sistema="Corrediza", montaje="Embebida", W=600.0, H=800.0)
        self.assertEqual(len(control.Shape.Solids), 2)
        bb = control.Shape.BoundBox
        D = bb.YLength
        self.assertAlmostEqual(D, 40.0, delta=TOL_MM)
        v_marco = (2 * (bb.XLength + bb.ZLength) - 4 * 40.0) * 40.0 * D

        obj = self._con_marco(self._puerta(tipo_sistema="Corrediza", montaje="Embebida",
                                           W=600.0, H=800.0), baldas="")
        marco = _solidos_con_volumen(obj, v_marco, tol=TOL_VOL)
        self.assertEqual(len(marco), 1, "el marco aparece una vez, no por hoja")
        self.assertAlmostEqual(marco[0].BoundBox.XLength, bb.XLength, delta=TOL_MM)
        self.assertAlmostEqual(marco[0].BoundBox.ZLength, bb.ZLength, delta=TOL_MM)

    # --- Control: por defecto la geometría no cambia -------------------------------------

    def test_por_defecto_la_geometria_no_cambia(self):
        # Control medido en HEAD (probe_control.py, ronda 33). Sin marco, sin baldas, Panel.
        # Corrediza: el volumen no cambió; la caja sí. Antes el desplazamiento de cada hoja se
        # aplicaba dos veces y la envolvente salía de W (882.5 y 726.7). Ahora es W exacta.
        casos = [
            ("Batiente Vertical", "Parche", 450.0, 590.0, "Izquierda",
             5334671.406746, (-15.0, 465.0, -18.0, 0.0, -15.0, 605.0), 1),
            ("Batiente Vertical", "Embebida", 600.0, 800.0, "Izquierda",
             8617871.406746, (0.0, 600.0, 0.0, 18.0, 0.0, 800.0), 1),
            ("Basculante Horizontal", "Parche", 600.0, 800.0, "Izquierda",
             9412200.0, (-15.0, 615.0, -18.0, 0.0, -15.0, 815.0), 1),
            ("Corrediza", "Parche", 600.0, 800.0, "Izquierda",
             8766810.0, (0.0, 600.0, 0.0, 40.0, 0.0, 767.0), 2),
            ("Corrediza", "Parche", 450.0, 590.0, "Doble",
             5213519.989974, (0.0, 450.0, 0.0, 62.0, 0.0, 557.0), 3),
        ]
        for tipo, montaje, W, H, sentido, vol, caja, n_solidos in casos:
            with self.subTest(tipo=tipo, montaje=montaje, W=W, H=H, sentido=sentido):
                obj = self._puerta(tipo_sistema=tipo, montaje=montaje, W=W, H=H, sentido=sentido)
                self.assertEqual(len(obj.Shape.Solids), n_solidos)
                self.assertAlmostEqual(obj.Shape.Volume, vol, delta=TOL_VOL)
                bb = obj.Shape.BoundBox
                for valor, esperado in zip((bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax),
                                           caja):
                    self.assertAlmostEqual(valor, esperado, delta=1e-4)

    def test_propiedades_por_defecto(self):
        obj = self._puerta(tipo_sistema="Batiente Vertical", montaje="Parche")
        self.assertEqual(float(obj.AnchoMarco), 0.0)
        self.assertEqual(str(obj.MaterialMarco), "melamina_standar")
        self.assertEqual(str(obj.PosicionesBaldas), "")
        self.assertEqual(float(obj.EspesorBalda), 18.0)
        self.assertEqual(str(obj.Relleno), "Panel")
        self.assertEqual(str(obj.TipoSistema), "Batiente Vertical")


@requiere_freecad
class BaldaReferenciaVanoTests(unittest.TestCase):
    """Ronda 34 (R33-01, D-39): la balda se mide desde la cara interior inferior del vano.

    El montaje Parche añade un sobresalido de la fachada. Ese sobresalido no es la referencia:
    la balda a 300 queda a 300 del vano en cualquier montaje y en cualquier medida.
    Cada caso es (montaje, W, H, PosicionesBaldas, cotas Z esperadas del vano).
    """

    CASOS = [
        ("Parche", 450.0, 590.0, "300", [300.0]),
        ("Parche", 600.0, 800.0, "600; 300", [300.0, 600.0]),
        ("Embebida", 450.0, 590.0, "300", [300.0]),
        ("Embebida", 600.0, 800.0, "600; 300", [300.0, 600.0]),
    ]
    MARCO = 40.0
    ESPESOR = 18.0

    def setUp(self):
        self.doc = App.newDocument("DocBaldaVano")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def test_balda_medida_desde_el_vano_en_cada_montaje_y_medida(self):
        from freecad.vdo.cad.puerta import make_puerta
        for montaje, W, H, baldas, esperadas in self.CASOS:
            with self.subTest(montaje=montaje, W=W, H=H, baldas=baldas):
                obj = make_puerta(self.doc, _config("Basculante Horizontal", montaje, W, H,
                                                    nombre=f"P_{montaje}_{W:.0f}"))
                obj.AnchoMarco = self.MARCO
                obj.PosicionesBaldas = baldas
                obj.Relleno = "Vidrio"
                self.doc.recompute()
                # Balda: una franja de alto e (ningún tramo de relleno mide e).
                zs = sorted(round(s.BoundBox.ZMin, 3) for s in obj.Shape.Solids
                            if abs(s.BoundBox.ZLength - self.ESPESOR) < TOL_MM)
                self.assertEqual(zs, esperadas)

    def test_embebida_no_cambia_marco_ni_contorno(self):
        # Embebida no tiene sobresalido: el marco es el de la fórmula y la caja es el vano.
        from freecad.vdo.cad.puerta import make_puerta
        obj = make_puerta(self.doc, _config("Basculante Horizontal", "Embebida", 450.0, 590.0,
                                            nombre="P_marco_embebida"))
        obj.AnchoMarco = self.MARCO
        obj.Relleno = "Vidrio"
        self.doc.recompute()
        self.assertEqual(len(_solidos_con_volumen(obj, 1382400.0)), 1)
        bb = obj.Shape.BoundBox
        for valor, esperado in zip((bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax),
                                   (0.0, 450.0, 0.0, 18.0, 0.0, 590.0)):
            self.assertAlmostEqual(valor, esperado, delta=TOL_MM)


if __name__ == "__main__":
    unittest.main()
