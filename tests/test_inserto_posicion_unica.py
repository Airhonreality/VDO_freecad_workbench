"""Ronda 13 (D-09): LocalPlacement es la única fuente de la posición relativa de un inserto.

Antes, `PosX/PosY/PosZ` eran una segunda copia de esa posición: la colocación escribía
`LocalPlacement` y dejaba `PosX` en el valor viejo, y el formulario de la puerta y el panel COCO
escribían ambos. Un formulario con valores viejos podía volver a mover el inserto al aceptarlo.

Este archivo fija tres cosas:
- el formulario lee la posición de `LocalPlacement` y solo escribe los ejes que el usuario cambió
  (un formulario con valores viejos no mueve el inserto);
- el panel COCO no escribe `PosX/PosY/PosZ`.

Se usan una puerta y un cajón, y dos posiciones distintas (1200 y 800). Ningún nombre ni medida
de la referencia aparece en la lógica.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt

_DOC = "DocInsertoPosicionUnica"
POSICIONES = (1200.0, 800.0)


def _pose(x, y=0.0, z=0.0):
    return App.Placement(App.Vector(x, y, z), App.Rotation())


def _panel_coco_falso():
    """Clase sustituta del panel COCO: presta solo la construcción de la puerta."""
    from freecad.vdo.ui.coco_unified_task import CocoUnifiedTaskPanel as P

    class _PanelFalso:
        _construir_puerta = P._construir_puerta

    return _PanelFalso()


@requiere_freecad
@requiere_qt
class InsertoPosicionUnicaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        qapplication()

    def setUp(self):
        self.doc = App.newDocument(_DOC)
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    # -----------------------------------------------------------------
    # Ayudas: caminos reales de creación, sin fijar LocalPlacement a mano
    # -----------------------------------------------------------------
    def _coco(self, nombre, origen=(0.0, 0.0, 0.0)):
        from freecad.vdo.creacion import crear_modulo_interactivo
        coco = crear_modulo_interactivo("coco_4c", {"nombre": nombre})
        coco.Placement = _pose(*origen)
        self.doc.recompute()
        return coco

    def _insertar(self, coco, comando, destino, nombre):
        """Crea el inserto como en la GUI: el comando toma el COCO de la selección y la
        colocación lo deja en `destino` (mundo) y lo confirma."""
        from freecad.vdo.creacion import crear_modulo_interactivo

        cfg = comando._configuracion_con_contenedor([coco])
        cfg["nombre"] = nombre

        def abrir_panel(spec, obj, on_accept, on_cancel):
            on_accept()

        def colocar(obj, on_done, on_cancel):
            from freecad.vdo.cad.colocacion import escribir_pose
            escribir_pose(obj, _pose(*destino))
            on_done()

        inserto = crear_modulo_interactivo(
            comando.MODULE_KEY, cfg, abrir_panel=abrir_panel, colocar=colocar)
        self.doc.recompute()
        return inserto

    def _puerta(self, coco, x, nombre="Puerta_Pos"):
        from freecad.vdo.commands import CmdPuerta
        return self._insertar(coco, CmdPuerta(), (x, 0.0, 0.0), nombre)

    def _cajon(self, coco, x, nombre="Cajon_Pos"):
        from freecad.vdo.commands import CmdCajonOculta
        return self._insertar(coco, CmdCajonOculta(), (x, 0.0, 0.0), nombre)

    def _recolocar(self, inserto, x):
        """Movimiento de la colocación: cambia la pose relativa al COCO (LocalPlacement)."""
        from freecad.vdo.cad.colocacion import escribir_pose
        escribir_pose(inserto, _pose(x))
        self.doc.recompute()

    def _panel_puerta(self, puerta):
        from freecad.vdo.ui.puerta_task import PuertaTaskPanel
        return PuertaTaskPanel(puerta, auto_transaction=False)

    # -----------------------------------------------------------------
    # Formulario de la puerta
    # -----------------------------------------------------------------
    def test_formulario_muestra_local_placement_tras_recolocar(self):
        for x in POSICIONES:
            with self.subTest(x=x):
                coco = self._coco(f"COCO_F_{x:.0f}")
                puerta = self._puerta(coco, 1200.0, nombre=f"Puerta_F_{x:.0f}")
                self._recolocar(puerta, x)
                panel = self._panel_puerta(puerta)
                self.assertAlmostEqual(panel.spin_pos_x.value(), x, places=3)

    def test_formulario_con_valores_viejos_no_mueve_la_puerta(self):
        for x in POSICIONES:
            with self.subTest(x=x):
                coco = self._coco(f"COCO_V_{x:.0f}")
                puerta = self._puerta(coco, 1200.0, nombre=f"Puerta_V_{x:.0f}")
                panel = self._panel_puerta(puerta)  # el formulario se abre con 1200
                self._recolocar(puerta, x)           # la colocación mueve la puerta
                self.assertTrue(panel.accept())      # se acepta sin tocar la posición
                self.assertAlmostEqual(puerta.LocalPlacement.Base.x, x, places=6)

    def test_formulario_editado_escribe_local_placement(self):
        for x in POSICIONES:
            with self.subTest(x=x):
                coco = self._coco(f"COCO_E_{x:.0f}")
                puerta = self._puerta(coco, 1200.0, nombre=f"Puerta_E_{x:.0f}")
                panel = self._panel_puerta(puerta)
                self._recolocar(puerta, 1200.0 - 100.0)
                nuevo = x + 50.0
                panel.spin_pos_x.setValue(nuevo)
                self.assertTrue(panel.accept())
                self.assertAlmostEqual(puerta.LocalPlacement.Base.x, nuevo, places=6)
                # Los ejes no tocados (Y y Z) conservan su valor de LocalPlacement.
                self.assertAlmostEqual(puerta.LocalPlacement.Base.y, 0.0, places=6)
                self.assertAlmostEqual(puerta.LocalPlacement.Base.z, 0.0, places=6)

    def test_editar_un_inserto_no_mueve_otro_ni_al_coco(self):
        for x in POSICIONES:
            with self.subTest(x=x):
                coco = self._coco(f"COCO_I_{x:.0f}")
                cajon = self._cajon(coco, 800.0, nombre=f"Cajon_I_{x:.0f}")
                puerta = self._puerta(coco, 1200.0, nombre=f"Puerta_I_{x:.0f}")
                caja_coco = coco.Shape.BoundBox
                antes_cajon = cajon.LocalPlacement.Base.x
                panel = self._panel_puerta(puerta)
                panel.spin_pos_x.setValue(x)
                self.assertTrue(panel.accept())
                self.assertAlmostEqual(cajon.LocalPlacement.Base.x, antes_cajon, places=6)
                self.assertAlmostEqual(coco.Shape.BoundBox.XLength, caja_coco.XLength, places=6)
                self.assertAlmostEqual(coco.Shape.BoundBox.YLength, caja_coco.YLength, places=6)
                self.assertAlmostEqual(coco.Shape.BoundBox.ZLength, caja_coco.ZLength, places=6)

    # -----------------------------------------------------------------
    # Panel del COCO
    # -----------------------------------------------------------------
    def test_panel_coco_fija_la_puerta_solo_en_local_placement(self):
        """El panel COCO crea la puerta con la pose del hueco en LocalPlacement y sin PosX."""
        from freecad.vdo.cad.colocacion_insertos import posicion_insertos_en_coco
        for x_celda in (0.0, 300.0):
            with self.subTest(x_celda=x_celda):
                coco = self._coco(f"COCO_P_{x_celda:.0f}")
                cfg = {"nombre": f"Puerta_P_{x_celda:.0f}", "ancho": 0.0, "alto": 0.0,
                       "espesor": 18, "pos_y": 0.0, "tipo_montaje": "Parche",
                       "tipo_sistema": "Batiente Vertical"}
                hijos = []
                _panel_coco_falso()._construir_puerta(
                    self.doc, coco, cfg, x_celda, 0.0,
                    float(coco.Ancho), float(coco.Alto), hijos)
                self.doc.recompute()
                puerta = hijos[0]
                px, pz = posicion_insertos_en_coco(
                    float(coco.Alto), float(coco.Ancho), float(coco.Espesor), x_celda, 0.0)
                self.assertAlmostEqual(puerta.LocalPlacement.Base.x, px, places=6)
                self.assertAlmostEqual(puerta.LocalPlacement.Base.z, pz, places=6)
                self.assertFalse(hasattr(puerta, "PosX"))

    # -----------------------------------------------------------------
    # Sin segunda fuente de posición
    # -----------------------------------------------------------------
    def test_inserto_no_tiene_propiedades_de_posicion_duplicadas(self):
        """PosX/PosY/PosZ no existen: no hay copia que pueda quedar vieja ni escritor extra."""
        for x in POSICIONES:
            with self.subTest(x=x):
                coco = self._coco(f"COCO_N_{x:.0f}")
                for nombre, inserto in (
                        ("puerta", self._puerta(coco, x, nombre=f"Puerta_N_{x:.0f}")),
                        ("cajon", self._cajon(coco, x, nombre=f"Cajon_N_{x:.0f}"))):
                    with self.subTest(inserto=nombre):
                        for eje in ("PosX", "PosY", "PosZ"):
                            self.assertFalse(hasattr(inserto, eje))
                            with self.assertRaises(AttributeError):
                                setattr(inserto, eje, x)
                        self.assertAlmostEqual(inserto.LocalPlacement.Base.x, x, places=6)

    def test_configuracion_de_puerta_fija_local_placement(self):
        """La factoría toma la posición de la configuración y la guarda solo en LocalPlacement."""
        from freecad.vdo.cad.puerta import make_puerta
        for x in POSICIONES:
            with self.subTest(x=x):
                puerta = make_puerta(self.doc, {"nombre": f"Puerta_C_{x:.0f}", "pos_x": x,
                                                "pos_y": 0.0, "pos_z": 0.0})
                self.assertAlmostEqual(puerta.LocalPlacement.Base.x, x, places=6)
                self.assertFalse(hasattr(puerta, "PosX"))


if __name__ == "__main__":
    unittest.main()
