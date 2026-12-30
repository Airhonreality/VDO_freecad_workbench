"""Solape a nivel de sólido entre insertos de un COCO y los sólidos del propio COCO.

Las cajas no ven los sólidos internos del COCO (laterales, base, divisiones). Por eso el chequeo
mide la intersección real de sólidos. Un solape solo cuenta si supera UMBRAL_VOLUMEN_MM3.

Escenarios (COCO 1070 x 580 x 780, espesor 18, una división central):
  A. Embebida ajustada: la puerta ocupa exactamente su columna libre. No toca nada con volumen.
  C. Media anchura embebida: la puerta cruza el lateral izquierdo, o la base, con volumen real.
  Sin contacto: la puerta lejos del COCO no solapa.
  Marco: el mismo caso C con el COCO desplazado, para comprobar que puerta y COCO comparten marco.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from tests.soporte.requisitos import requiere_freecad

from freecad.vdo.cad.colocacion import aplicar_colocacion, preparar_colocacion
from freecad.vdo.cad.puerta import make_puerta
from freecad.vdo.cad.solapes_coco import detectar_solapes_coco
from freecad.vdo.core.layout_matriz import Layout
from freecad.vdo.creacion import crear_modulo_interactivo

ESPESOR = 18.0
ANCHO_COCO = 1070.0
ALTO_COCO = 780.0
FONDO_COCO = 580.0
TOL = 0.5


def _coco(doc):
    coco = crear_modulo_interactivo("coco_4c", {"nombre": "COCO_Solapes", "ancho": ANCHO_COCO,
                                               "alto": ALTO_COCO, "fondo_modulo": FONDO_COCO})
    lay = Layout()
    lay.add_column()
    coco.VDO_Divisiones = lay.dumps()
    doc.recompute()
    return coco


def _puerta(doc, nombre, ancho, alto, montaje="Embebida"):
    p = make_puerta(doc, {"nombre": nombre, "tipo_sistema": "Batiente Vertical", "ancho": ancho,
                          "alto": alto, "espesor": int(ESPESOR), "sentido_apertura": "Izquierda",
                          "tipo_montaje": montaje})
    doc.recompute()
    return p


def _colocar_en(obj, doc, xmin, ymin, zmin):
    """Sitúa la caja de la puerta con su esquina mínima en (xmin, ymin, zmin), en mundo."""
    aplicar_colocacion(obj, App.Vector(0.0, 0.0, 0.0), preparar_colocacion(obj))
    doc.recompute()
    bb = obj.Shape.BoundBox
    aplicar_colocacion(obj, App.Vector(xmin - bb.XMin, ymin - bb.YMin, zmin - bb.ZMin),
                       preparar_colocacion(obj))
    doc.recompute()


def _indices_solidos(coco, es_buscado):
    """Índices de los sólidos del COCO que cumplen ``es_buscado(caja_solido, caja_coco)``."""
    cb = coco.Shape.BoundBox
    return {k for k, s in enumerate(coco.Shape.Solids) if es_buscado(s.BoundBox, cb)}


def _indices_laterales_y_base(coco):
    """Sólidos del COCO que son laterales (espesor en X) o base (espesor en Z)."""
    def lateral(b, cb):
        return (abs(b.XLength - ESPESOR) < TOL
                and (abs(b.XMin - cb.XMin) < TOL or abs(b.XMax - cb.XMax) < TOL))

    def base(b, cb):
        return abs(b.ZLength - ESPESOR) < TOL and abs(b.ZMin - cb.ZMin) < TOL

    return _indices_solidos(coco, lambda b, cb: lateral(b, cb) or base(b, cb))


def _indices_base(coco):
    """Sólidos del COCO que son la base (espesor en Z, apoyada en el suelo del COCO)."""
    return _indices_solidos(
        coco, lambda b, cb: abs(b.ZLength - ESPESOR) < TOL and abs(b.ZMin - cb.ZMin) < TOL
        and b.XLength > 500.0)


@requiere_freecad
class SolapesSolidosCocoTests(unittest.TestCase):

    def setUp(self):
        self.doc = App.newDocument("TestSolapesSolidosCoco")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def test_embebida_ajustada_no_solapa(self):
        coco = _coco(self.doc)
        # Columna libre izquierda: de la cara interior del lateral (18) a la división (526).
        p = _puerta(self.doc, "Batiente_A", 508.0, ALTO_COCO - 2 * ESPESOR)
        _colocar_en(p, self.doc, ESPESOR, 0.0, ESPESOR)
        self.assertEqual(detectar_solapes_coco(coco), [])

    def test_media_anchura_atraviesa_el_lateral(self):
        coco = _coco(self.doc)
        # Mitad de la envolvente exterior (0..535): cruza el lateral izquierdo (0..18).
        p = _puerta(self.doc, "Batiente_C", ANCHO_COCO / 2.0, ALTO_COCO - 2 * ESPESOR)
        _colocar_en(p, self.doc, 0.0, 0.0, ESPESOR)
        solapes = detectar_solapes_coco(coco)
        self.assertTrue(solapes, "la puerta que cruza el lateral debe marcarse")
        self.assertTrue(all(s.inserto == "Batiente_C" for s in solapes))
        indices = {s.solido_coco for s in solapes}
        self.assertTrue(indices & _indices_laterales_y_base(coco),
                        f"los solapes {indices} no tocan lateral ni base")
        self.assertTrue(all(s.volumen_mm3 > 1.0 for s in solapes))

    def test_media_anchura_atraviesa_la_base(self):
        coco = _coco(self.doc)
        # Misma hoja, pero a la altura de la base (Z 0..18): cruza la base.
        p = _puerta(self.doc, "Batiente_B", ANCHO_COCO / 2.0, ALTO_COCO - 2 * ESPESOR)
        _colocar_en(p, self.doc, 0.0, 0.0, 0.0)
        solapes = detectar_solapes_coco(coco)
        self.assertTrue(solapes, "la puerta que cruza la base debe marcarse")
        indices = {s.solido_coco for s in solapes}
        self.assertTrue(indices & _indices_base(coco),
                        f"los solapes {indices} no tocan la base {_indices_base(coco)}")

    def test_puerta_lejos_del_coco_no_solapa(self):
        coco = _coco(self.doc)
        p = _puerta(self.doc, "Batiente_L", 400.0, 600.0, montaje="Parche")
        _colocar_en(p, self.doc, 5000.0, 5000.0, 5000.0)
        self.assertEqual(detectar_solapes_coco(coco), [])

    def test_marco_comun_con_coco_desplazado(self):
        coco = _coco(self.doc)
        desplazamiento = App.Vector(2000.0, 300.0, 150.0)
        aplicar_colocacion(coco, desplazamiento, preparar_colocacion(coco))
        self.doc.recompute()
        cb = coco.Shape.BoundBox
        # El COCO queda en mundo, en el sitio pedido.
        self.assertAlmostEqual(cb.XMin, desplazamiento.x, delta=TOL)
        # La puerta se coloca con coordenadas de mundo, igual que en el caso C sin desplazar.
        p = _puerta(self.doc, "Batiente_D", ANCHO_COCO / 2.0, ALTO_COCO - 2 * ESPESOR)
        _colocar_en(p, self.doc, cb.XMin, cb.YMin, cb.ZMin + ESPESOR)
        self.assertAlmostEqual(p.Shape.BoundBox.XMin, cb.XMin, delta=TOL)
        solapes = detectar_solapes_coco(coco)
        self.assertTrue(solapes, "si el frame no es común, la puerta no solapa el lateral")
        indices = {s.solido_coco for s in solapes}
        self.assertTrue(indices & _indices_laterales_y_base(coco))


if __name__ == "__main__":
    unittest.main()
