"""R12-B: el ancla de una puerta de parche es la esquina del hueco del vano, no la de su forma.

La hoja de parche sobresale 15 mm por cada lado del vano (cad/puerta.py). El ancla se medía
sobre Shape.BoundBox, que incluye ese sobrante: al colocar la puerta en X = 800 quedaba en
X = 815. Cálculo a mano: el vano va de X = 0 a X = 400 en el marco local de la puerta y su
esquina inferior izquierda es el ancla. Colocada en X = 800, Placement.x = 800.

La prueba cubre la puerta suelta y la puerta dentro de dos COCO en posiciones distintas, y fija
que la corrediza no cambia: su ancla sigue siendo la esquina de su forma.
"""

import unittest

import FreeCAD as App

from freecad.vdo.core.aperturas import APERTURA_TIRADOR
from freecad.vdo.core.module_props import ANCLAJE_DEFAULT
from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt

EPS = 0.01  # mm

W_VANO, H_VANO, ESPESOR = 400.0, 700.0, 18.0


def _config(sistema="Batiente Vertical", **extra):
    cfg = {"nombre": "Puerta_Ancla", "tipo_sistema": sistema,
           "tipo_montaje": "Parche", "sentido_apertura": "Izquierda",
           "sistema_apertura": APERTURA_TIRADOR, "hardware_sku": "",
           "ancho": W_VANO, "alto": H_VANO, "espesor": int(ESPESOR)}
    cfg.update(extra)
    return cfg


@requiere_freecad
@requiere_qt
class PuertaAnclaHuecoTests(unittest.TestCase):

    def setUp(self):
        qapplication()
        self.doc = App.newDocument("DocAnclaHueco")
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _coco_en(self, nombre, origen):
        from freecad.vdo.cad.coco import make_coco
        coco = make_coco(self.doc, {"nombre": nombre, "ancho": 600.0, "alto": 720.0,
                                    "fondo_modulo": 580.0, "espesor": 18})
        coco.Placement = App.Placement(App.Vector(*origen), App.Rotation())
        self.doc.recompute()
        return coco

    def _puerta(self, coco=None, sistema="Batiente Vertical"):
        from freecad.vdo.cad.puerta import make_puerta
        extra = {"parent_coco": coco} if coco is not None else {}
        puerta = make_puerta(self.doc, _config(sistema, **extra))
        self.doc.recompute()
        return puerta

    def _colocar(self, puerta, destino):
        from freecad.vdo.cad.colocacion import aplicar_colocacion, preparar_colocacion
        plan = preparar_colocacion(puerta)
        aplicar_colocacion(puerta, App.Vector(*destino), plan)
        self.doc.recompute()

    def test_ancla_es_la_esquina_del_hueco_no_la_del_sobrante(self):
        from freecad.vdo.cad.colocacion import ancla_local
        puerta = self._puerta()
        ancla = ancla_local(puerta)
        self.assertAlmostEqual(ancla.x, 0.0, delta=EPS)
        self.assertAlmostEqual(ancla.z, 0.0, delta=EPS)
        # El plano exterior se mantiene: el espesor queda en Y = -18.
        self.assertAlmostEqual(ancla.y, -ESPESOR, delta=EPS)

    def test_suelta_colocada_queda_con_el_ancla_en_el_punto(self):
        for destino in ((800.0, 0.0, 0.0), (1200.0, 0.0, 0.0)):
            with self.subTest(destino=destino):
                puerta = self._puerta()
                self._colocar(puerta, destino)
                self.assertAlmostEqual(puerta.Placement.Base.x, destino[0], delta=EPS)
                self.assertAlmostEqual(puerta.Placement.Base.z, destino[2], delta=EPS)
                self.doc.removeObject(puerta.Name)
                self.doc.recompute()

    def test_dentro_de_dos_cocos_queda_con_el_ancla_en_el_punto(self):
        cocos = (self._coco_en("COCO_A", (1000.0, 0.0, 0.0)),
                 self._coco_en("COCO_B", (-300.0, 2000.0, 0.0)))
        for coco in cocos:
            for destino in ((800.0, coco.Placement.Base.y, 0.0),
                            (1200.0, coco.Placement.Base.y, 0.0)):
                with self.subTest(coco=coco.Name, destino=destino):
                    puerta = self._puerta(coco)
                    self._colocar(puerta, destino)
                    self.assertAlmostEqual(puerta.Placement.Base.x, destino[0], delta=EPS)
                    self.assertAlmostEqual(puerta.Placement.Base.z, destino[2], delta=EPS)
                    self.doc.removeObject(puerta.Name)
                    self.doc.recompute()

    def test_corrediza_conserva_los_anclajes_de_su_forma(self):
        from freecad.vdo.cad.colocacion import ancla_local
        puerta = self._puerta(sistema="Corrediza")
        bb = puerta.Shape.BoundBox
        esquinas = {
            ANCLAJE_DEFAULT: (bb.XMin, bb.ZMin),
            "superior_derecha_fondo": (bb.XMax, bb.ZMax),
        }
        for anclaje, (x, z) in esquinas.items():
            with self.subTest(anclaje=anclaje):
                ancla = ancla_local(puerta, anclaje)
                self.assertAlmostEqual(ancla.x, x, delta=EPS)
                self.assertAlmostEqual(ancla.z, z, delta=EPS)


if __name__ == "__main__":
    unittest.main()
