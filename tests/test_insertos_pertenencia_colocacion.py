"""R28-01 (ronda 29, D-34): la pertenencia al COCO al colocar vale para todos los insertos.

Antes (f4386e2), solo un cajón se asociaba a su COCO al colocarse. Un panel, una división o una
puerta colocados dentro de un COCO, sin tenerlo seleccionado, quedaban sin ParentCOCO y no se
movían con el COCO. Ahora la misma regla (`coco_que_contiene`) decide para cualquier inserto.

Se prueban dos COCO con anchos distintos (955 y 800). Las medidas son entradas de la prueba; el
código no fija ninguna.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from tests.soporte.requisitos import requiere_freecad

_ALTO_COCO = 780.0
_FONDO_COCO = 580.0
_Z_COCO = 100.0
_ESPESOR_PANEL = 18.0

# Dos configuraciones: el COCO de 955 con su panel, y un COCO distinto de 800 con otro panel.
_CONFIGURACIONES = (
    {"ancho_coco": 955.0, "ancho_panel": 565.0},
    {"ancho_coco": 800.0, "ancho_panel": 410.0},
)

_TIPOS = ("panel_estandar", "panel_division", "puerta", "cajon_oculta")


def _cfg_inserto(tipo, ancho_panel, nombre):
    """Configuración de creación de un inserto, sin COCO seleccionado (nunca hay parent_coco)."""
    if tipo == "puerta":
        from freecad.vdo.commands import CmdPuerta
        cfg = CmdPuerta()._configuracion_con_contenedor([])
        cfg["nombre"] = nombre
        return cfg
    if tipo == "cajon_oculta":
        from freecad.vdo.commands import CmdCajonOculta
        cfg = CmdCajonOculta()._configuracion_con_contenedor([])
        cfg["nombre"] = nombre
        return cfg
    return {"nombre": nombre, "orientacion": "vertical", "largo": _ALTO_COCO,
            "ancho": ancho_panel, "espesor": _ESPESOR_PANEL, "usar_params": False}


def _caja_z_min(obj):
    return obj.Shape.BoundBox.ZMin


@requiere_freecad
class PertenenciaInsertosAlColocarTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestPertenenciaInsertosAlColocar")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name
        self._proximo_x = 0.0

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _coco(self, nombre, ancho, x=None):
        """COCO en su propia X. Dos COCO que se solapan harían ambiguo a cuál pertenece el inserto."""
        from freecad.vdo.creacion import crear_modulo_interactivo
        if x is None:
            x = self._proximo_x
            self._proximo_x += 5000.0
        coco = crear_modulo_interactivo("coco_4c", {"nombre": nombre, "ancho": ancho,
                                                    "alto": _ALTO_COCO, "fondo_modulo": _FONDO_COCO})
        coco.Placement = App.Placement(App.Vector(x, 0.0, _Z_COCO), App.Rotation())
        self.doc.recompute()
        return coco

    def _colocar_nuevo(self, tipo, cfg, punto_de):
        """Crea el inserto y lo coloca con su anclaje en `punto_de()` (mundo), como un ΔX.

        `punto_de` se evalúa al colocar, cuando ya existe el COCO de destino.
        """
        from freecad.vdo.cad.colocacion import aplicar_colocacion, preparar_colocacion
        from freecad.vdo.creacion import crear_modulo_interactivo

        def colocar(obj, on_done, on_cancel):
            aplicar_colocacion(obj, App.Vector(punto_de()), preparar_colocacion(obj))
            on_done()

        obj = crear_modulo_interactivo(
            tipo, cfg,
            abrir_panel=lambda spec, obj, on_accept, on_cancel: on_accept(),
            colocar=colocar)
        self.doc.recompute()
        return obj

    def test_inserto_colocado_dentro_de_coco_queda_asociado(self):
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        for cfg_medidas in _CONFIGURACIONES:
            for tipo in _TIPOS:
                with self.subTest(tipo=tipo, coco=cfg_medidas["ancho_coco"]):
                    coco = self._coco(f"COCO_Pert_{tipo}_{int(cfg_medidas['ancho_coco'])}",
                                      cfg_medidas["ancho_coco"])
                    cfg = _cfg_inserto(tipo, cfg_medidas["ancho_panel"], f"Ins_{tipo}")
                    obj = self._colocar_nuevo(tipo, cfg, lambda c=coco: c.Placement.Base)
                    self.assertIsNotNone(obj.ParentCOCO,
                                         "la colocación debe asociar el inserto al COCO que lo contiene")
                    self.assertEqual(obj.ParentCOCO.Name, coco.Name)
                    self.assertIn(obj.Name, {h.Name for h in insertos_propios(coco)})

    def test_mover_el_coco_mueve_el_inserto(self):
        for cfg_medidas in _CONFIGURACIONES:
            for tipo in _TIPOS:
                with self.subTest(tipo=tipo, coco=cfg_medidas["ancho_coco"]):
                    coco = self._coco(f"COCO_Mueve_{tipo}_{int(cfg_medidas['ancho_coco'])}",
                                      cfg_medidas["ancho_coco"])
                    cfg = _cfg_inserto(tipo, cfg_medidas["ancho_panel"], f"Mueve_{tipo}")
                    obj = self._colocar_nuevo(tipo, cfg, lambda c=coco: c.Placement.Base)
                    antes = _caja_z_min(obj)
                    coco.Placement = App.Placement(App.Vector(0.0, 0.0, _Z_COCO + 200.0),
                                                   App.Rotation())
                    self.doc.recompute()
                    self.assertAlmostEqual(_caja_z_min(obj) - antes, 200.0, places=6,
                                           msg="el inserto debe moverse con su COCO")

    def test_inserto_colocado_fuera_de_todo_coco_queda_suelto(self):
        for cfg_medidas in _CONFIGURACIONES:
            for tipo in ("panel_estandar", "puerta"):
                with self.subTest(tipo=tipo, coco=cfg_medidas["ancho_coco"]):
                    self._coco(f"COCO_Suelto_{tipo}_{int(cfg_medidas['ancho_coco'])}",
                               cfg_medidas["ancho_coco"])
                    cfg = _cfg_inserto(tipo, cfg_medidas["ancho_panel"], f"Suelto_{tipo}")
                    obj = self._colocar_nuevo(tipo, cfg, lambda: App.Vector(-9000.0, 0.0, 0.0))
                    self.assertIsNone(obj.ParentCOCO)

    def test_coco_distinto_asocia_al_coco_que_contiene_el_inserto(self):
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        for cfg_medidas in _CONFIGURACIONES:
            with self.subTest(coco=cfg_medidas["ancho_coco"]):
                coco_a = self._coco(f"COCO_Otro_A_{int(cfg_medidas['ancho_coco'])}", 955.0)
                coco_b = self._coco(f"COCO_Otro_B_{int(cfg_medidas['ancho_coco'])}",
                                    cfg_medidas["ancho_coco"])
                cfg = _cfg_inserto("panel_estandar", cfg_medidas["ancho_panel"],
                                   f"Otro_{int(cfg_medidas['ancho_coco'])}")
                obj = self._colocar_nuevo("panel_estandar", cfg, lambda c=coco_b: c.Placement.Base)
                self.assertEqual(obj.ParentCOCO.Name, coco_b.Name)
                self.assertEqual(insertos_propios(coco_a), [])
                self.assertEqual([h.Name for h in insertos_propios(coco_b)], [obj.Name])


if __name__ == "__main__":
    unittest.main()
