"""BUG-09 (ronda 7): el comando Puerta pasa un valor de la enumeración SistemaApertura.

Antes, CmdPuerta pasaba la etiqueta de UI ("Tirador Tradicional") y la factoría de puertas
lanzaba ValueError al asignar la propiedad. El comando debe declarar la clave de la tabla
de aperturas (core/aperturas.py), no el texto que se muestra. Se prueban dos valores
distintos de la enumeración.
"""

from __future__ import annotations

import unittest
from unittest import mock

import FreeCAD as App

from freecad.vdo.core.aperturas import APERTURA_45_GRADOS, APERTURA_TIRADOR
from tests.soporte.requisitos import requiere_freecad


def _activar_comando_puerta(clase_comando):
    """Ejecuta Activated() del comando sin GUI y devuelve el objeto que crea."""
    from freecad.vdo import commands, creacion

    real = creacion.crear_modulo_interactivo
    creados = []

    def envoltorio(clave, config=None, **kwargs):
        obj = real(clave, config, **kwargs)
        creados.append(obj)
        return obj

    with mock.patch.object(commands, "_gui_activa", return_value=False), \
            mock.patch("freecad.vdo.creacion.crear_modulo_interactivo", envoltorio):
        clase_comando().Activated()
    return creados


@requiere_freecad
class ComandoPuertaSistemaAperturaTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestComandoPuertaSistema")
        App.setActiveDocument(self.doc.Name)

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def test_comando_puerta_crea_con_el_valor_por_defecto_de_la_enumeracion(self):
        from freecad.vdo.commands import CmdPuerta

        creados = _activar_comando_puerta(CmdPuerta)

        self.assertEqual(len(creados), 1)
        self.assertEqual(creados[0].SistemaApertura, APERTURA_TIRADOR)

    def test_comando_con_otro_valor_de_la_enumeracion_crea_esa_apertura(self):
        from freecad.vdo.commands import CmdPuerta

        class CmdPuertaInglete(CmdPuerta):
            SISTEMA_APERTURA = APERTURA_45_GRADOS

        creados = _activar_comando_puerta(CmdPuertaInglete)

        self.assertEqual(len(creados), 1)
        self.assertEqual(creados[0].SistemaApertura, APERTURA_45_GRADOS)


if __name__ == "__main__":
    unittest.main()
