"""D-04 (ronda 8): el flujo de creación publica el objeto de trabajo por evento.

Antes, el objeto de trabajo lo publicaba el adaptador de UI (ui/interfaz.py) y el inspector
lo recibía por esa vía. Ahora creacion.py publica el objeto al abrir el panel y al aceptarlo,
para todos los paneles de creación. El inspector se suscribe al evento y muestra el objeto.

Las pruebas usan un panel diferido (queda abierto y el usuario acepta o cancela después,
como en la GUI), dos claves de módulo distintas (COCO y Panel División) y dos valores de
Ancho distintos. El abrir_panel no toca el inspector: la regla sale de creacion.py.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt


class _PanelDiferido:
    """abrir_panel que deja el panel abierto. El usuario acepta (escribe Ancho) o cancela."""

    def __init__(self):
        self.obj = None
        self.on_accept = None
        self.on_cancel = None

    def __call__(self, spec, obj, on_accept, on_cancel):
        self.obj = obj
        self.on_accept = on_accept
        self.on_cancel = on_cancel

    def aceptar(self, ancho):
        # Como el panel en modo Directo: se quita la fórmula de Ancho y se escribe el valor.
        self.obj.clearExpression("Ancho")
        self.obj.Ancho = ancho
        self.obj.Document.recompute()
        self.on_accept()


def _crear(clave, nombre, panel):
    from freecad.vdo.creacion import crear_modulo_interactivo
    return crear_modulo_interactivo(clave, {"nombre": nombre},
                                    abrir_panel=panel,
                                    colocar=lambda obj, on_done, on_cancel: None)


@requiere_freecad
class PublicacionObjetoTrabajoTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestPublicaObjetoTrabajo")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _suscribir(self):
        from freecad.vdo.creacion import suscribir_objeto_trabajo
        recibidos = []
        suscribir_objeto_trabajo(recibidos.append)
        self.addCleanup(self._cancelar, recibidos.append)
        return recibidos

    def _cancelar(self, oyente):
        from freecad.vdo.creacion import cancelar_suscripcion_objeto_trabajo
        cancelar_suscripcion_objeto_trabajo(oyente)

    def test_coco_publica_al_abrir_y_al_aceptar(self):
        recibidos = self._suscribir()
        panel = _PanelDiferido()
        obj = _crear("coco_4c", "COCO_Evento", panel)
        self.assertEqual([o.Name for o in recibidos], [obj.Name])
        panel.aceptar(800.0)
        self.assertEqual([o.Name for o in recibidos], [obj.Name, obj.Name])

    def test_panel_division_publica_al_abrir_y_al_aceptar(self):
        recibidos = self._suscribir()
        panel = _PanelDiferido()
        obj = _crear("panel_division", "Division_Evento", panel)
        self.assertEqual([o.Name for o in recibidos], [obj.Name])
        panel.aceptar(520.0)
        self.assertEqual([o.Name for o in recibidos], [obj.Name, obj.Name])

    def test_al_aceptar_el_evento_llega_despues_de_escribir_el_panel(self):
        valores = []

        def oyente(o):
            valores.append(float(o.Ancho))

        from freecad.vdo.creacion import suscribir_objeto_trabajo
        suscribir_objeto_trabajo(oyente)
        self.addCleanup(self._cancelar, oyente)
        panel = _PanelDiferido()
        _crear("coco_4c", "COCO_Orden", panel)
        panel.aceptar(650.0)
        self.assertEqual(valores[-1], 650.0)

    def test_cancelar_no_publica_el_objeto_otra_vez(self):
        # Cancelar borra el objeto: solo cuenta la publicación de apertura.
        recibidos = self._suscribir()
        panel = _PanelDiferido()
        _crear("coco_4c", "COCO_Cancelado", panel)
        panel.on_cancel()
        self.assertEqual(len(recibidos), 1)

    def test_oyente_cancelado_no_recibe_mas_eventos(self):
        from freecad.vdo.creacion import cancelar_suscripcion_objeto_trabajo
        recibidos = self._suscribir()
        cancelar_suscripcion_objeto_trabajo(recibidos.append)
        panel = _PanelDiferido()
        _crear("panel_division", "Division_Sin_Oyente", panel)
        panel.aceptar(500.0)
        self.assertEqual(recibidos, [])


@requiere_freecad
@requiere_qt
class InspectorConsumeObjetoTrabajoTests(unittest.TestCase):
    """El inspector muestra el objeto creado tras Aceptar, sin reseleccionarlo y sin que
    el adaptador de panel lo avise."""

    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()

    def setUp(self):
        from freecad.vdo.ui.universal_inspector import VDOUniversalInspectorWidget

        self.doc = App.newDocument("TestInspectorConsumeObjeto")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name
        self.insp = VDOUniversalInspectorWidget()
        self.addCleanup(self.insp.deleteLater)

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _crear_y_aceptar(self, clave, nombre, ancho):
        panel = _PanelDiferido()
        obj = _crear(clave, nombre, panel)
        panel.aceptar(ancho)
        return obj

    def test_coco_tras_aceptar_la_cabecera_muestra_el_ancho_escrito(self):
        self._crear_y_aceptar("coco_4c", "COCO_Cabecera_800", 800.0)
        self.assertAlmostEqual(self.insp.micro_header.spin_w.value(), 800.0, places=3)

    def test_coco_otro_ancho_tambien_se_muestra(self):
        self._crear_y_aceptar("coco_4c", "COCO_Cabecera_650", 650.0)
        self.assertAlmostEqual(self.insp.micro_header.spin_w.value(), 650.0, places=3)

    def test_panel_division_tras_aceptar_el_inspector_muestra_ese_objeto(self):
        obj = self._crear_y_aceptar("panel_division", "Division_Muestra", 520.0)
        self.assertEqual(self.insp._obj_actual.Name, obj.Name)
        # D-06: la página de pieza muestra las medidas aceptadas, no las del objeto anterior
        # (la etiqueta "Pieza L1" del breadcrumb es fija y no sirve de prueba).
        self.assertEqual(self.insp.pagina_pieza.lbl_ancho.text(), "520.0")

    def test_panel_division_otro_ancho_se_muestra_en_la_pagina_de_pieza(self):
        obj = self._crear_y_aceptar("panel_division", "Division_Otro_Ancho", 610.0)
        self.assertEqual(self.insp._obj_actual.Name, obj.Name)
        self.assertEqual(self.insp.pagina_pieza.lbl_ancho.text(), "610.0")

    def test_inspector_cerrado_no_recibe_el_objeto(self):
        self.insp.cerrar_inspector()
        antes = self.insp._obj_actual
        self._crear_y_aceptar("panel_division", "Division_Tras_Cerrar", 500.0)
        self.assertIs(self.insp._obj_actual, antes)


if __name__ == "__main__":
    unittest.main()
