"""R12-C / D-10 (ronda 14): LocalPlacement es la única pose escrita; Placement se deriva.

Placement de un inserto = Placement de su COCO x LocalPlacement (sin COCO, la base es la identidad).
La colocación escribe LocalPlacement, también en una puerta suelta. Antes, la colocación escribía
Placement y una puerta sin COCO dejaba LocalPlacement en identidad (dos fuentes de posición).

Se usan dos COCO con placements distintos y dos posiciones de colocación (800 y 1200). La prueba no
fija el valor exacto de X de Placement (eso es la tarea 3); comprueba la derivación y la coherencia.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from tests.soporte.requisitos import requiere_freecad

_DOC = "DocPosicionDerivadaR14"


def _mismo_placement(p, q, tol=1e-6):
    """True si dos Placement tienen la misma base y la misma rotación (ángulo relativo)."""
    base_ok = all(abs(a - b) <= tol for a, b in zip(
        (p.Base.x, p.Base.y, p.Base.z), (q.Base.x, q.Base.y, q.Base.z)))
    return base_ok and (p.Rotation.inverted().multiply(q.Rotation)).Angle <= tol


@requiere_freecad
class PosicionDerivadaInsertoTests(unittest.TestCase):
    def setUp(self):
        from freecad.vdo.cad.coco import make_coco
        self.doc = App.newDocument(_DOC)
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name
        self.coco_a = make_coco(self.doc, {"nombre": "COCO_Der_A", "ancho": 600.0,
                                           "alto": 720.0, "fondo_modulo": 580.0, "espesor": 18})
        self.coco_b = make_coco(self.doc, {"nombre": "COCO_Der_B", "ancho": 500.0,
                                           "alto": 700.0, "fondo_modulo": 560.0, "espesor": 16})
        self.coco_a.Placement = App.Placement(App.Vector(1000.0, 0.0, 0.0), App.Rotation())
        self.coco_b.Placement = App.Placement(App.Vector(2500.0, 0.0, 300.0), App.Rotation())
        self.doc.recompute()

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _puerta(self, nombre, coco=None):
        from freecad.vdo.cad.puerta import make_puerta
        cfg = {"nombre": nombre, "ancho": 400.0, "alto": 700.0, "espesor": 18,
               "tipo_montaje": "Parche", "tipo_sistema": "Batiente Vertical"}
        if coco is not None:
            cfg["parent_coco"] = coco
        obj = make_puerta(self.doc, cfg)
        self.doc.recompute()
        return obj

    def _colocar(self, obj, punto):
        from freecad.vdo.cad.colocacion import aplicar_colocacion, preparar_colocacion
        aplicar_colocacion(obj, App.Vector(*punto), preparar_colocacion(obj))
        self.doc.recompute()

    def _base(self, obj):
        coco = getattr(obj, "ParentCOCO", None)
        return coco.Placement if coco is not None else App.Placement()

    def _assert_derivada(self, obj):
        esperado = self._base(obj).multiply(obj.LocalPlacement)
        self.assertTrue(_mismo_placement(obj.Placement, esperado),
                        f"{obj.Name}: Placement {obj.Placement} != COCO x LocalPlacement {esperado}")

    def test_puerta_suelta_colocada_deja_la_pose_en_local_placement(self):
        # Ronda 29 (D-34): una puerta colocada dentro de un COCO ya se asocia a él. Esta prueba
        # mide una puerta suelta, así que las posiciones quedan fuera de los volúmenes de ambos COCO.
        for x in (-1500.0, -3000.0):
            puerta = self._puerta(f"Puerta_Suelta_{int(abs(x))}")
            self._colocar(puerta, (x, 0.0, 0.0))
            self.assertAlmostEqual(puerta.LocalPlacement.Base.x, puerta.Placement.Base.x, 6,
                                   f"pedido {x}: LocalPlacement y Placement difieren")
            self._assert_derivada(puerta)

    def test_puerta_en_coco_colocada_se_deriva_del_coco(self):
        for coco, dx in ((self.coco_a, 800.0), (self.coco_b, 1200.0)):
            puerta = self._puerta(f"Puerta_{coco.Name}", coco)
            self._colocar(puerta, (coco.Placement.Base.x + dx, 0.0, coco.Placement.Base.z))
            self._assert_derivada(puerta)

    def test_cambiar_local_placement_se_refleja_tras_recalcular(self):
        suelta = self._puerta("Puerta_Cambio_Suelta")
        en_coco = self._puerta("Puerta_Cambio_Coco", self.coco_a)
        for puerta, nueva_x in ((suelta, 300.0), (en_coco, 450.0)):
            puerta.LocalPlacement = App.Placement(App.Vector(nueva_x, 0.0, 0.0), App.Rotation())
            self.doc.recompute()
            self._assert_derivada(puerta)

    def test_mover_el_coco_mueve_sus_insertos_tras_recalcular(self):
        puerta = self._puerta("Puerta_Sigue_Coco", self.coco_b)
        self._colocar(puerta, (2500.0 + 900.0, 0.0, 300.0))
        self.coco_b.Placement = App.Placement(App.Vector(4000.0, 0.0, 150.0), App.Rotation())
        self.coco_b.touch()
        self.doc.recompute()
        self._assert_derivada(puerta)

    def test_colocar_una_puerta_no_mueve_a_la_otra(self):
        primera = self._puerta("Puerta_Ind_1", self.coco_a)
        segunda = self._puerta("Puerta_Ind_2", self.coco_a)
        self._colocar(primera, (1000.0 + 800.0, 0.0, 0.0))
        local_segunda = App.Placement(segunda.LocalPlacement.Base, segunda.LocalPlacement.Rotation)
        self._colocar(primera, (1000.0 + 1200.0, 0.0, 0.0))
        self.assertTrue(_mismo_placement(segunda.LocalPlacement, local_segunda))
        self._assert_derivada(segunda)


if __name__ == "__main__":
    unittest.main()
