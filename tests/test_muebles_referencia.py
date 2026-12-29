"""Tres muebles de referencia de extremo a extremo (F3-2, PLAN_CORRECCION_PUNTUACION.md 4 y 6).

Cada mueble se construye por la vía del proyecto (make_coco, make_cajon, make_zocalo,
crear_pieza y la inserción del panel COCO) y se compara con las cifras calculadas A MANO en
docs/MUEBLES_REFERENCIA.md. Los valores esperados no se ajustan al código: si una prueba falla,
la discrepancia es el resultado y se registra en ese documento.

Tolerancia: 0,01 mm (resolución de cota de taller; cubre el error de coma flotante).

Discrepancias registradas en docs/MUEBLES_REFERENCIA.md (sección 6):
- D1 (fachada del cajón sin holgura inferior): corregida en código (QA-D13).
- D2 (la hoja de puerta no entra en la lista de corte): corregida con QA-D14. La hoja sale en la
  lista con el material del cuerpo (melamina_standar) y cantos FX en los cuatro lados.
"""

import unittest

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt

EPS = 0.01  # mm
ESPESOR = 18


def _lista_corte(doc):
    """Piezas que exporta el proyecto: lista de corte del documento activo."""
    from freecad.vdo.cad import lista_corte
    App.setActiveDocument(doc.Name)
    return lista_corte.extraer_piezas_del_documento("todo")


def _sin_hoja(piezas):
    """Quita la hoja de puerta (QA-D14) para comparar solo COCO, cajón y estantes."""
    return [p for p in piezas if not p["nombre"].endswith("_Hoja")]


def _tupla(pieza):
    return (float(pieza["largo"]), float(pieza["ancho"]), float(pieza["espesor"]))


def _afirmar_piezas(caso, esperadas, obtenidas):
    """Compara número y dimensiones (largo, ancho, espesor) con tolerancia EPS."""
    obtenidas_t = sorted(_tupla(p) for p in obtenidas)
    esperadas_t = sorted(esperadas)
    caso.assertEqual(
        len(obtenidas_t), len(esperadas_t),
        f"número de piezas: esperado {len(esperadas_t)}, obtenido {len(obtenidas_t)}\n"
        f"esperadas={esperadas_t}\nobtenidas={obtenidas_t}")
    for e, o in zip(esperadas_t, obtenidas_t):
        for ve, vo in zip(e, o):
            caso.assertAlmostEqual(
                vo, ve, delta=EPS,
                msg=f"pieza esperada {e}, obtenida {o}")


def _panel_puerta(panel_ui_cls):
    """Clase sustituta del panel COCO: presta solo los métodos de inserción de hijos."""
    class _PanelFalso:
        _insertar_hijos_vanos = panel_ui_cls._insertar_hijos_vanos
        _construir_cajones = panel_ui_cls._construir_cajones
        _construir_puerta = panel_ui_cls._construir_puerta
        _asignar_propiedades_cajon = panel_ui_cls._asignar_propiedades_cajon
    return _PanelFalso


# Lista de corte esperada por mueble (ver docs/MUEBLES_REFERENCIA.md, secciones 2.2, 2.3, 3.1, 3.2, 4.1, 4.2).
COCO_FONDO_580 = [
    (580.0, 702.0, 18.0), (580.0, 702.0, 18.0),   # laterales
    (564.0, 580.0, 18.0),                          # base
    (600.0, 580.0, 18.0),                          # techo
    (570.0, 690.0, 6.0),                           # fondo
]
CAJON_A = [
    (550.0, 90.0, 16.0), (550.0, 90.0, 16.0),      # laterales
    (483.0, 72.5, 16.0),                           # contrafrente
    (483.0, 72.5, 16.0),                           # frente interior
    (550.0, 503.0, 6.0),                           # piso
    (596.0, 146.0, 18.0),                          # fachada: módulo 600 − 2 holguras (D-20, R20-01)
]
COCO_FONDO_320 = [
    (320.0, 702.0, 18.0), (320.0, 702.0, 18.0),
    (564.0, 320.0, 18.0),
    (600.0, 320.0, 18.0),
    (570.0, 690.0, 6.0),
]
ESTANTES_B = [(564.0, 300.0, 18.0), (564.0, 300.0, 18.0)]
ZOCALO_C = [
    (564.0, 100.0, 18.0),                          # frente
    (510.0, 100.0, 18.0),                          # lateral izquierdo
    (510.0, 100.0, 18.0),                          # lateral derecho
    (564.0, 100.0, 18.0),                          # trasero
]
LISTA_A = COCO_FONDO_580 + CAJON_A                 # 11 piezas
LISTA_B = COCO_FONDO_320 + ESTANTES_B              # 7 piezas
LISTA_C = COCO_FONDO_580 + ZOCALO_C                # 9 piezas
HOJA_A = [(594.0, 546.0, 18.0)]                    # hoja de puerta, hueco 564 x 516
HOJA_B = [(594.0, 714.0, 18.0)]                    # hoja de puerta, hueco 564 x 684


@requiere_freecad
@requiere_qt
class MueblesReferenciaTests(unittest.TestCase):

    def setUp(self):
        qapplication()
        from freecad.vdo.cad.coco import make_coco
        self.make_coco = make_coco
        self.docs = []

    def tearDown(self):
        for doc in self.docs:
            App.closeDocument(doc.Name)

    def _doc(self, nombre):
        doc = App.newDocument(nombre)
        self.docs.append(doc)
        return doc

    def _coco(self, doc, nombre, fondo):
        coco = self.make_coco(doc, {"nombre": nombre, "ancho": 600.0, "alto": 720.0,
                                    "fondo_modulo": fondo, "espesor": ESPESOR})
        doc.recompute()
        return coco

    def _insertar(self, doc, coco, contenido, layout):
        from freecad.vdo.core.layout_resolucion import resolve_layout
        from freecad.vdo.ui.coco_unified_task import CocoUnifiedTaskPanel
        resuelto = resolve_layout(layout, 564.0, 684.0, 18.0)
        resolved_map = {c.label: c for c in resuelto.walk_cells()}
        hijos = []
        _panel_puerta(CocoUnifiedTaskPanel)()._insertar_hijos_vanos(
            doc, coco, contenido, layout, resolved_map, set(), hijos)
        doc.recompute()
        return hijos

    # ------------------------------------------------------------------ A
    def _construir_a(self):
        from freecad.vdo.core.layout_matriz import Layout
        doc = self._doc("MR_A")
        coco = self._coco(doc, "COCO_A", 580.0)
        layout = Layout()             # una columna y una fila por defecto
        layout.set_row_fixed(0, 150.0)  # fila superior: cajón (frente de 150)
        layout.add_row()                # fila inferior libre: puerta (516)
        hijos = self._insertar(doc, coco, {
            (0, 0): {"tipo": "cajon", "config": {"nombre": "Cajon_A", "cantidad": 1,
                                                 "corredera": "Oculta",
                                                 "apertura": "Tirador"}},
            (0, 1): {"tipo": "puerta", "config": {"nombre": "Puerta_A", "ancho": 0.0,
                                                  "alto": 0.0, "espesor": 18,
                                                  "pos_x": 0.0, "pos_y": 0.0,
                                                  "pos_z": 0.0, "tipo_montaje": "Parche",
                                                  "tipo_sistema": "Batiente Vertical"}},
        }, layout)
        return doc, coco, hijos

    def test_a_lista_de_corte_coco_y_cajon(self):
        doc, _, _ = self._construir_a()
        _afirmar_piezas(self, LISTA_A, _sin_hoja(_lista_corte(doc)))

    def test_a_lista_de_corte_incluye_hoja_de_puerta(self):
        # Expectativa de docs/MUEBLES_REFERENCIA.md, sección 5: la hoja es pieza física del mueble.
        doc, _, _ = self._construir_a()
        _afirmar_piezas(self, LISTA_A + HOJA_A, _lista_corte(doc))

    def test_a_hoja_de_puerta_geometria(self):
        doc, _, _ = self._construir_a()
        puerta = doc.getObject("Puerta_A")
        self.assertIsNotNone(puerta)
        self.assertAlmostEqual(float(puerta.Ancho), 564.0, delta=EPS)
        self.assertAlmostEqual(float(puerta.Alto), 516.0, delta=EPS)
        self.assertAlmostEqual(float(puerta.Espesor), 18.0, delta=EPS)
        self.assertAlmostEqual(puerta.Shape.BoundBox.XLength, 594.0, delta=EPS)
        self.assertAlmostEqual(puerta.Shape.BoundBox.ZLength, 546.0, delta=EPS)
        # LocalPlacement es la posición del objeto (el vano). La cara sobresale 15 mm en X y Z:
        # en el mundo, x = 18 - 15 = 3 ; z = (18 + 150 + 18) - 15 = 171.
        self.assertAlmostEqual(puerta.LocalPlacement.Base.x, 18.0, delta=EPS)
        self.assertAlmostEqual(puerta.LocalPlacement.Base.z, 186.0, delta=EPS)
        self.assertAlmostEqual(puerta.Shape.BoundBox.XMin, 3.0, delta=EPS)
        self.assertAlmostEqual(puerta.Shape.BoundBox.ZMin, 171.0, delta=EPS)

    def test_a_cajon_posicion_y_fachada(self):
        doc, _, _ = self._construir_a()
        cajon = doc.getObject("Cajon_A_01")
        self.assertIsNotNone(cajon, "el cajón no se creó con el nombre esperado")
        # Caja centrada: x = 18 + 49/2 = 42,5 ; z = 18.
        self.assertAlmostEqual(cajon.LocalPlacement.Base.x, 42.5, delta=EPS)
        self.assertAlmostEqual(cajon.LocalPlacement.Base.z, 18.0, delta=EPS)
        # Holgura inferior de la fachada: 2 mm sobre el fondo de la caja.
        solidos = list(cajon.Shape.Solids)
        fachada = next(s for s in solidos if abs(s.BoundBox.XLength - 596.0) < EPS)
        lateral = next(s for s in solidos if abs(s.BoundBox.ZLength - 90.0) < EPS
                       and abs(s.BoundBox.YLength - 550.0) < EPS)
        self.assertAlmostEqual(fachada.BoundBox.ZMin - lateral.BoundBox.ZMin, 2.0,
                               delta=EPS)

    def test_a_cajon_de_cuadricula_toma_el_ancho_del_modulo(self):
        # R20-01 (D-20): AnchoModulo es el ancho del COCO; el vano (interior) va en AnchoLibre.
        doc, coco, _ = self._construir_a()
        cajon = doc.getObject("Cajon_A_01")
        self.assertAlmostEqual(float(cajon.AnchoModulo), float(coco.Ancho), delta=EPS)
        self.assertAlmostEqual(float(cajon.AnchoLibre), float(coco.Ancho) - 2.0 * ESPESOR,
                               delta=EPS)

    # ------------------------------------------------------------------ B
    def _construir_b(self):
        from freecad.vdo.cad.panel import crear_pieza
        from freecad.vdo.core.layout_matriz import Layout
        doc = self._doc("MR_B")
        coco = self._coco(doc, "COCO_B", 320.0)
        layout = Layout()   # una celda completa: 564 x 684
        self._insertar(doc, coco, {
            (0, 0): {"tipo": "puerta", "config": {"nombre": "Puerta_B", "ancho": 0.0,
                                                  "alto": 0.0, "espesor": 18,
                                                  "pos_x": 0.0, "pos_y": 0.0,
                                                  "pos_z": 0.0, "tipo_montaje": "Parche",
                                                  "tipo_sistema": "Batiente Vertical"}},
        }, layout)
        for i in (1, 2):
            crear_pieza(doc, {"nombre": f"Estante_B_{i:02d}", "etiqueta": "estante",
                              "orientacion": "horizontal", "cantos": {},
                              "largo": 564.0, "ancho": 300.0, "espesor": 18.0})
        doc.recompute()
        return doc

    def test_b_lista_de_corte_coco_y_estantes(self):
        doc = self._construir_b()
        _afirmar_piezas(self, LISTA_B, _sin_hoja(_lista_corte(doc)))

    def test_b_lista_de_corte_incluye_hoja_de_puerta(self):
        doc = self._construir_b()
        _afirmar_piezas(self, LISTA_B + HOJA_B, _lista_corte(doc))

    def test_b_hoja_de_puerta_geometria(self):
        doc = self._construir_b()
        puerta = doc.getObject("Puerta_B")
        self.assertIsNotNone(puerta)
        self.assertAlmostEqual(puerta.Shape.BoundBox.XLength, 594.0, delta=EPS)
        self.assertAlmostEqual(puerta.Shape.BoundBox.ZLength, 714.0, delta=EPS)
        # LocalPlacement es la posición del objeto (el vano, 18). La cara queda en el mundo en
        # 18 - 15 = 3 en X y en Z.
        self.assertAlmostEqual(puerta.LocalPlacement.Base.x, 18.0, delta=EPS)
        self.assertAlmostEqual(puerta.LocalPlacement.Base.z, 18.0, delta=EPS)
        self.assertAlmostEqual(puerta.Shape.BoundBox.XMin, 3.0, delta=EPS)
        self.assertAlmostEqual(puerta.Shape.BoundBox.ZMin, 3.0, delta=EPS)

    # ------------------------------------------------------------------ C
    def _construir_c(self):
        from freecad.vdo.cad.zocalo import make_zocalo
        doc = self._doc("MR_C")
        self._coco(doc, "COCO_C", 580.0)
        make_zocalo(doc, {"nombre": "Zocalo_C", "ancho": 600.0, "fondo": 580.0,
                          "alto_zocalo": 100.0, "espesor_tablero": 18,
                          "distancia_frente": 50.0, "distancia_costados": 0.0,
                          "distancia_trasera": 20.0, "tiene_trasera": True,
                          "amarres_intermedios": 0})
        doc.recompute()
        return doc

    def test_c_lista_de_corte_coco_y_zocalo(self):
        doc = self._construir_c()
        _afirmar_piezas(self, LISTA_C, _lista_corte(doc))


if __name__ == "__main__":
    unittest.main()
