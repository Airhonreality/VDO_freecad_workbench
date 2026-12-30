"""cad/insertos_celda.py: único camino para escribir puertas, cajones y fachadas de panel en una
celda del COCO. Lo usan la GUI (ui/coco_unified_task.py) y el script.

Aritmética a mano, COCO 1070 x 580 x 780 (ancho x fondo x alto) con espesor 18:
- Cavidad interior: x0 = 18, z0 = 18, ancho = 1034, alto = 744.
- Celda en origen: nominal_x = nominal_z = 0.
Las cajas se miden con BoundBox del objeto (coordenadas del COCO: el COCO queda en el origen).
"""

import os
import unittest

from tests.soporte.freecad_repo import fijar_paquete_freecad

fijar_paquete_freecad(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import FreeCAD as App  # noqa: E402

from tests.soporte.requisitos import requiere_freecad  # noqa: E402

_DOC = "TestInsertosCelda"
ALTO, ANCHO, ESPESOR, FONDO = 780.0, 1070.0, 18.0, 580.0


def _coco(nombre, ancho=ANCHO, alto=ALTO, fondo=FONDO):
    from freecad.vdo.creacion import crear_modulo_interactivo
    return crear_modulo_interactivo("coco_4c", {
        "nombre": nombre, "ancho": ancho, "alto": alto, "fondo_modulo": fondo,
        "espesor": int(ESPESOR), "divisiones": "",
    })


@requiere_freecad
class InsertosCeldaTests(unittest.TestCase):

    def setUp(self):
        self.doc = App.newDocument(_DOC)
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def test_a_puerta_508x744_en_celda_de_origen_ocupa_la_cavidad(self):
        from freecad.vdo.cad.insertos_celda import construir_puerta_en_celda
        coco = _coco("COCO_A")
        cfg = {"nombre": "Puerta_A", "tipo_montaje": "Embebida",
               "sentido_apertura": "Izquierda", "sistema_apertura": "tirador"}
        puerta = construir_puerta_en_celda(coco, cfg, 0.0, 0.0, 508.0, 744.0)
        self.doc.recompute()
        bb = puerta.Shape.BoundBox
        # Cavidad: X 18 a 18 + 508 = 526; Z 18 a 18 + 744 = 762 (en el COCO de origen).
        self.assertAlmostEqual(bb.XMin, 18.0, places=2)
        self.assertAlmostEqual(bb.XMax, 526.0, places=2)
        self.assertAlmostEqual(bb.ZMin, 18.0, places=2)
        self.assertAlmostEqual(bb.ZMax, 762.0, places=2)
        self.assertAlmostEqual(puerta.LocalPlacement.Base.x, 18.0, places=2)
        self.assertAlmostEqual(puerta.LocalPlacement.Base.z, 18.0, places=2)
        self.assertEqual(puerta.ParentCOCO.Name, coco.Name)

    def test_b_cajon_oculto_blum_tandem_en_celda_1034_centrado_con_delta(self):
        from freecad.vdo.cad.insertos_celda import construir_cajones_en_celda
        from freecad.vdo.datos.valores import BLUM_TANDEM
        coco = _coco("COCO_B")
        cfg = {"nombre": "Cajon_B", "corredera": "Oculta", "apertura": "Tirador",
               "marca": BLUM_TANDEM, "cantidad": 1}
        cajones = construir_cajones_en_celda(coco, cfg, 0.0, 0.0, 1034.0, 744.0)
        self.doc.recompute()
        self.assertEqual(len(cajones), 1)
        pl = cajones[0].LocalPlacement.Base
        # Origen X = 18 + 0 + delta/2 con delta 49 (Blum Tandem oculta); Y = 0; Z = 18.
        self.assertAlmostEqual(pl.x, 18.0 + 49.0 / 2.0, places=3)
        self.assertAlmostEqual(pl.y, 0.0, places=3)
        self.assertAlmostEqual(pl.z, 18.0, places=3)

    def test_c_torre_de_dos_cajones_apila_a_frente_mas_calle(self):
        from freecad.vdo.cad.insertos_celda import construir_cajones_en_celda
        from freecad.vdo.core.posicion_insertos import CALLE_ENTRE_FRENTES
        from freecad.vdo.datos.valores import BLUM_TANDEM
        coco = _coco("COCO_C")
        cfg = {"nombre": "Torre_C", "corredera": "Oculta", "marca": BLUM_TANDEM,
               "cantidad": 2}
        cajones = construir_cajones_en_celda(coco, cfg, 0.0, 0.0, 1034.0, 744.0)
        self.doc.recompute()
        self.assertEqual(len(cajones), 2)
        alto_frente = float(cajones[0].AltoFrente)
        # Dos frentes y una calle en 744: (744 - 2.5) / 2.
        self.assertAlmostEqual(alto_frente, (744.0 - CALLE_ENTRE_FRENTES) / 2.0, places=3)
        z1 = cajones[0].LocalPlacement.Base.z
        z2 = cajones[1].LocalPlacement.Base.z
        self.assertAlmostEqual(z2 - z1, alto_frente + CALLE_ENTRE_FRENTES, places=3)

    def test_d_fachada_panel_1035x1590_va_de_y_menos_espesor_a_cero(self):
        from freecad.vdo.cad.insertos_celda import construir_fachada_panel_en_celda
        # Cavidad de 1035 x 1590: COCO de 1071 x 1626 con espesor 18.
        coco = _coco("COCO_D", ancho=1071.0, alto=1626.0)
        cfg = {"nombre": "Fachada_D", "orientacion": "vertical"}
        fachada = construir_fachada_panel_en_celda(coco, cfg, 0.0, 0.0, 1035.0, 1590.0)
        self.doc.recompute()
        bb = fachada.Shape.BoundBox
        # Delante del COCO: Y de -18 (espesor) a 0.
        self.assertAlmostEqual(bb.YMin, -18.0, places=2)
        self.assertAlmostEqual(bb.YMax, 0.0, places=2)
        self.assertAlmostEqual(bb.XMin, 18.0, places=2)
        self.assertAlmostEqual(bb.XMax, 18.0 + 1035.0, places=2)
        self.assertAlmostEqual(bb.ZMin, 18.0, places=2)
        self.assertAlmostEqual(bb.ZMax, 18.0 + 1590.0, places=2)
        self.assertEqual(fachada.ParentCOCO.Name, coco.Name)

    def test_f_recortes_parche_llegan_al_objeto_y_el_vano_manda(self):
        from freecad.vdo.cad.insertos_celda import construir_puerta_en_celda
        coco = _coco("COCO_F")
        cfg = {"nombre": "Puerta_F", "tipo_montaje": "Parche", "sentido_apertura": "Izquierda",
               "sistema_apertura": "tirador", "ancho": 999.0}
        sin_vecino = construir_puerta_en_celda(coco, cfg, 0.0, 0.0, 508.0, 744.0)
        self.doc.recompute()
        self.assertAlmostEqual(float(sin_vecino.RecorteIzq), 0.0, places=3)
        self.assertAlmostEqual(float(sin_vecino.RecorteDer), 0.0, places=3)
        # La medida la manda el vano resuelto, no la de cfg.
        self.assertAlmostEqual(float(sin_vecino.Ancho), 508.0, places=3)

        con_vecino = construir_puerta_en_celda(coco, dict(cfg, nombre="Puerta_F2"),
                                               0.0, 0.0, 508.0, 744.0,
                                               recorte_izq=12.0, recorte_der=0.0)
        self.doc.recompute()
        self.assertAlmostEqual(float(con_vecino.RecorteIzq), 12.0, places=3)
        self.assertAlmostEqual(float(con_vecino.RecorteDer), 0.0, places=3)

    def test_e_prof_libre_por_defecto_y_explicita_desde_cfg(self):
        from freecad.vdo.cad.insertos_celda import construir_cajones_en_celda
        from freecad.vdo.datos.valores import BLUM_TANDEM
        coco = _coco("COCO_E")
        base = {"corredera": "Oculta", "marca": BLUM_TANDEM, "cantidad": 1}
        # Sin ProfLibre en cfg: el default de la GUI es el FondoModulo del COCO (580).
        sin_cfg = construir_cajones_en_celda(coco, dict(base, nombre="Cajon_E1"),
                                             0.0, 0.0, 1034.0, 744.0)
        self.doc.recompute()
        self.assertAlmostEqual(float(sin_cfg[0].ProfLibre), FONDO, places=3)
        # Con ProfLibre 560 en cfg: se respeta.
        con_cfg = construir_cajones_en_celda(coco, dict(base, nombre="Cajon_E2", prof_libre=560.0),
                                             0.0, 0.0, 1034.0, 744.0)
        self.doc.recompute()
        self.assertAlmostEqual(float(con_cfg[0].ProfLibre), 560.0, places=3)
        # AltoCaja sin cfg: ALTO_CAJA_COCO = 90 (default de la GUI, sin depender del espesor).
        self.assertAlmostEqual(float(sin_cfg[0].AltoCaja), 90.0, places=3)


if __name__ == "__main__":
    unittest.main()
