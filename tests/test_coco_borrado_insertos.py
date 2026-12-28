"""
tests/test_coco_borrado_insertos.py
Regresión del defecto QA-D12: borrar un COCO con insertos (Bj_*) dejaba los insertos
huérfanos en el documento. FreeCAD no borra los objetos enlazados (la pertenencia es ParentCOCO) y ningún
hook del Proxy se ejecuta al borrar por API. La corrección es un observador de documento
(freecad/vdo/cad/cascada_borrado.py) registrado por el mismo punto que al cargar la GUI
(commands.register_all). Los tests usan ese punto de registro, no lo instalan a mano.
"""

import contextlib
import sys
import unittest
from unittest import mock

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad

_DOC = "DocBorradoInsertosVDO"


class _GuiFalsa:
    """Sustituto mínimo de FreeCADGui: solo registra comandos (no hay GUI en freecadcmd)."""

    @staticmethod
    def addCommand(nombre, comando):  # noqa: N802 - API de FreeCADGui
        return None


def _registrar_como_la_gui():
    """Ejecuta el mismo registro que hace InitGui al cargar la GUI."""
    from freecad.vdo import commands as C
    # Importar fuera del patch: mock.patch.dict elimina de sys.modules los módulos nuevos al salir,
    # y un re-import crearía otro observador (estado global de cascada_borrado perdido).
    from freecad.vdo.cad import cascada_borrado  # noqa: F401
    with mock.patch.dict(sys.modules, {"FreeCADGui": _GuiFalsa}):
        C.register_all()


@requiere_freecad
class TestRegistroObservadorBorrado(unittest.TestCase):
    def test_registro_tras_inicializar_gui_instala_observador(self):
        from freecad.vdo.cad import cascada_borrado as cb
        # Sesión nueva: ningún observador instalado todavía.
        with mock.patch.object(cb, "_OBSERVADOR", None), \
                mock.patch.object(App, "addDocumentObserver", create=True) as registrar:
            _registrar_como_la_gui()
        registrar.assert_called_once()
        self.assertEqual(type(registrar.call_args.args[0]).__name__, "_ObservadorCascadaBorrado")

    def test_registro_es_idempotente(self):
        _registrar_como_la_gui()
        with mock.patch.object(App, "addDocumentObserver", create=True) as registrar:
            _registrar_como_la_gui()
        registrar.assert_not_called()


@requiere_freecad
class TestBorradoInsertosCOCO(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        qapplication()
        _registrar_como_la_gui()

    def setUp(self):
        with contextlib.suppress(BaseException):
            App.closeDocument(_DOC)
        self.doc = App.newDocument(_DOC)
        App.setActiveDocument(self.doc.Name)

    def tearDown(self):
        with contextlib.suppress(BaseException):
            App.closeDocument(_DOC)

    def _coco_con_insertos(self, nombre, n):
        from freecad.vdo.cad.cajon import make_cajon
        from freecad.vdo.cad.coco import make_coco
        coco = make_coco(self.doc, {"nombre": nombre, "alto": 720.0,
                                    "ancho": 600.0, "fondo_modulo": 580.0})
        hijos = [make_cajon(self.doc, {"nombre": f"{nombre}_Bj_{i:02d}",
                                       "parent_coco": coco})
                 for i in range(1, n + 1)]
        self.doc.recompute()
        return coco, [h.Name for h in hijos]

    def test_borrar_coco_por_api_retira_sus_insertos(self):
        coco, hijos = self._coco_con_insertos("COCO_A", 2)
        self.doc.removeObject(coco.Name)
        restos = [n for n in hijos if self.doc.getObject(n) is not None]
        self.assertEqual(restos, [], "insertos huérfanos tras borrar el COCO")

    def test_no_borra_objetos_del_usuario(self):
        from freecad.vdo.cad.cajon import make_cajon
        coco, _hijos = self._coco_con_insertos("COCO_B", 1)
        ajeno = make_cajon(self.doc, {"nombre": "Cajon_Usuario"})  # sin ParentCOCO
        caja = self.doc.addObject("Part::Box", "Caja_Usuario")
        self.doc.removeObject(coco.Name)
        self.assertIsNotNone(self.doc.getObject(ajeno.Name))
        self.assertIsNotNone(self.doc.getObject(caja.Name))

    def test_inserto_de_otro_coco_no_se_borra(self):
        coco_a, _ = self._coco_con_insertos("COCO_C", 1)
        _coco_b, hijos_b = self._coco_con_insertos("COCO_D", 1)
        # El inserto de D tiene ParentCOCO == D: C no lo reclama y borrar C no debe tocarlo.
        self.doc.removeObject(coco_a.Name)
        self.assertIsNotNone(self.doc.getObject(hijos_b[0]))

    def test_deshacer_restaura_coco_e_insertos(self):
        coco, hijos = self._coco_con_insertos("COCO_E", 2)
        nombre_coco = coco.Name
        self.doc.openTransaction("Borrar COCO")
        self.doc.removeObject(nombre_coco)
        self.doc.commitTransaction()
        self.assertTrue(all(self.doc.getObject(n) is None for n in [nombre_coco, *hijos]))
        self.doc.undo()
        restaurado = self.doc.getObject(nombre_coco)
        self.assertIsNotNone(restaurado)
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        self.assertEqual(sorted(h.Name for h in insertos_propios(restaurado)), sorted(hijos))
        for nombre in hijos:
            inserto = self.doc.getObject(nombre)
            self.assertIsNotNone(inserto, f"el deshacer no restauró {nombre}")
            self.assertEqual(inserto.ParentCOCO.Name, nombre_coco)


if __name__ == "__main__":
    unittest.main()
