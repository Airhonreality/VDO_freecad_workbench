"""Ronda 10 (tarea 1): la puerta cuelga del COCO seleccionado con la misma regla que el cajón.

Antes, CmdPuerta no declaraba inserto (ES_INSERTO) y make_puerta escribía solo ParentCOCO.
La pertenencia es ParentCOCO (cad/cascada_borrado.insertos_propios), así
que la puerta no aparecía bajo su COCO ni se borraba con él. Aquí el comando se ejecuta con
Activated() real y la selección simulada; nada se escribe a mano en la pertenencia.

Se usan dos COCO y una puerta por cada uno. Ningún nombre ni medida está fijado en el código.
"""

from __future__ import annotations

import unittest
from unittest import mock

import FreeCAD as App

from tests.soporte.requisitos import requiere_freecad


class _VistaFalsa:
    """Sustituto mínimo del ViewObject: el proxy solo necesita Object y Proxy."""

    def __init__(self, obj):
        self.Object = obj
        self.Proxy = None


def _activar_puerta(seleccion):
    """Ejecuta CmdPuerta.Activated() sin GUI, con `seleccion` como selección del usuario.

    Devuelve la puerta creada por el comando.
    """
    from freecad.vdo import commands, creacion
    from freecad.vdo.commands import CmdPuerta

    real = creacion.crear_modulo_interactivo
    creados = []

    def envoltorio(clave, config=None, **kwargs):
        obj = real(clave, config, **kwargs)
        creados.append(obj)
        return obj

    with mock.patch.object(commands, "_gui_activa", return_value=False), \
            mock.patch.object(commands, "_seleccion_gui", return_value=seleccion), \
            mock.patch("freecad.vdo.creacion.crear_modulo_interactivo", envoltorio):
        CmdPuerta().Activated()
    assert len(creados) == 1, creados
    return creados[0]


@requiere_freecad
class PuertaColgadaDelCocoTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestPuertaColgadaDelCoco")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _coco(self, nombre):
        from freecad.vdo.creacion import crear_modulo_interactivo
        return crear_modulo_interactivo("coco_4c", {"nombre": nombre})

    def _reclamados(self, obj):
        from freecad.vdo.ui.view_providers import ViewProviderCoco
        proxy = ViewProviderCoco(_VistaFalsa(obj))
        return sorted(hijo.Name for hijo in proxy.claimChildren())

    def test_cada_puerta_cuelga_del_coco_que_estaba_seleccionado(self):
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        coco_a = self._coco("COCO_Puerta_Primero")
        coco_b = self._coco("COCO_Puerta_Segundo")
        pue_a = _activar_puerta([coco_a])
        pue_b = _activar_puerta([coco_b])

        self.assertEqual([h.Name for h in insertos_propios(coco_a)], [pue_a.Name])
        self.assertEqual([h.Name for h in insertos_propios(coco_b)], [pue_b.Name])
        self.assertEqual(self._reclamados(coco_a), [pue_a.Name])
        self.assertEqual(self._reclamados(coco_b), [pue_b.Name])

    def test_la_relacion_queda_escrita_en_los_dos_lados(self):
        coco = self._coco("COCO_Puerta_Lados")
        pue = _activar_puerta([coco])
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        self.assertIn(pue.Name, {h.Name for h in insertos_propios(coco)})
        self.assertEqual(pue.ParentCOCO.Name, coco.Name)

    def test_sin_coco_seleccionado_la_puerta_queda_en_la_raiz(self):
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        coco = self._coco("COCO_Puerta_Ajeno")
        suelta = _activar_puerta([])
        self.assertIsNone(suelta.ParentCOCO)
        self.assertEqual(insertos_propios(coco), [])
        self.assertEqual(self._reclamados(coco), [])
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        self.assertNotIn(suelta.Name, {h.Name for h in insertos_propios(coco)})

    def test_seleccion_sin_coco_no_asocia_la_puerta(self):
        coco = self._coco("COCO_Puerta_Sin_Seleccion")
        pue_previa = _activar_puerta([coco])
        suelta = _activar_puerta([pue_previa])  # una puerta no es contenedor
        self.assertIsNone(suelta.ParentCOCO)

    def test_colgar_la_puerta_no_cambia_la_geometria_del_coco(self):
        coco = self._coco("COCO_Puerta_Geometria")
        self.doc.recompute()
        volumen_antes = coco.Shape.Volume
        caja_antes = coco.Shape.BoundBox
        _activar_puerta([coco])
        self.doc.recompute()
        self.assertAlmostEqual(coco.Shape.Volume, volumen_antes, places=3)
        self.assertAlmostEqual(coco.Shape.BoundBox.XLength, caja_antes.XLength, places=3)
        self.assertAlmostEqual(coco.Shape.BoundBox.YLength, caja_antes.YLength, places=3)
        self.assertAlmostEqual(coco.Shape.BoundBox.ZLength, caja_antes.ZLength, places=3)


if __name__ == "__main__":
    unittest.main()
