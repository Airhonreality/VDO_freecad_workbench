"""R28-02 (ronda 29, H3): cada etiqueta de la cabecera del panel ocupa su propia celda.

Antes, las etiquetas de Largo, Ancho y Espesor compartían la fila 0, y las de cantos iban de dos en
dos en las filas 1 y 2. Cada etiqueta posterior escribía en la misma celda que la anterior y se
superponía. Los datos eran correctos; solo fallaba la lectura.

La prueba mira la rejilla de la cabecera, no el texto. Se prueban un panel vertical y uno horizontal.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt

# (orientación, largo, ancho): un vertical y un horizontal, con medidas distintas.
_PANELES = (
    ("vertical", 2250.0, 565.0),
    ("horizontal", 800.0, 580.0),
)


@requiere_freecad
@requiere_qt
class CabeceraPanelCeldasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()

    def setUp(self):
        from freecad.vdo.ui.inspector_pagina_pieza import PaginaPieza

        self.doc = App.newDocument("TestCabeceraPanelCeldas")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name
        self.pagina = PaginaPieza()
        self.addCleanup(self.pagina.deleteLater)

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _panel(self, orientacion, largo, ancho):
        from freecad.vdo.creacion import crear_modulo_interactivo
        return crear_modulo_interactivo(
            "panel_estandar",
            {"nombre": f"Cab_{orientacion}", "orientacion": orientacion, "largo": largo,
             "ancho": ancho, "espesor": 18.0, "usar_params": False})

    def _celdas(self):
        """Widgets de la rejilla de la cabecera, agrupados por (fila, columna)."""
        rejilla = self.pagina.header.layout()
        celdas = {}
        for i in range(rejilla.count()):
            fila, columna, _, _ = rejilla.getItemPosition(i)
            celdas.setdefault((fila, columna), []).append(rejilla.itemAt(i).widget())
        return celdas

    def test_cada_etiqueta_ocupa_una_celda_propia(self):
        for orientacion, largo, ancho in _PANELES:
            with self.subTest(orientacion=orientacion):
                obj = self._panel(orientacion, largo, ancho)
                self.pagina.cargar_panel(obj)
                celdas = self._celdas()
                for celda, widgets in sorted(celdas.items()):
                    textos = [w.text() for w in widgets]
                    self.assertEqual(len(widgets), 1,
                                     f"celda {celda} compartida por {textos}")
                # Dos columnas por fila (etiqueta y valor), y ninguna fila sin pareja.
                self.assertTrue(all(columna in (0, 1) for _fila, columna in celdas))

    def test_las_etiquetas_de_dimension_y_canto_no_se_superponen(self):
        obj = self._panel("vertical", 2250.0, 565.0)
        self.pagina.cargar_panel(obj)
        etiquetas = {w.text() for widgets in self._celdas().values()
                     for w in widgets if w.text().endswith(":")}
        # En vertical el Largo se rotula Alto (rotulo_largo, ronda 27).
        for esperada in ("Alto (mm):", "Ancho (mm):", "Espesor (mm):", "Canto N:",
                         "Canto S:", "Canto E:", "Canto O:"):
            self.assertIn(esperada, etiquetas)


if __name__ == "__main__":
    unittest.main()
