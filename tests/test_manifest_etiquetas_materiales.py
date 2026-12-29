"""Ronda 34 (R33-02, baja): el desplegable de material muestra etiquetas, no claves internas.

Una sola fuente: el nombre del catálogo (datos/manifest.json, materiales.*.nombre), leído por
core/manifest.etiquetas_materiales. La clave sigue siendo el valor que se guarda.
"""

import unittest

from freecad.vdo.core.manifest import etiquetas_materiales, listar_materiales


def _campo_de_formulario(bloques, clave):
    for _id, _titulo, campos in bloques:
        for campo in campos:
            if campo.get("clave") == clave:
                return campo
    raise AssertionError(f"Falta el campo {clave!r} en el formulario de puerta")


class EtiquetasMaterialesTests(unittest.TestCase):
    def test_cada_clave_del_catalogo_tiene_etiqueta_no_vacia_y_distinta(self):
        etiquetas = {clave: nombre for nombre, clave in etiquetas_materiales()}
        self.assertEqual(set(etiquetas), set(listar_materiales()))
        for clave in listar_materiales():
            with self.subTest(clave=clave):
                self.assertTrue(etiquetas[clave].strip(), "la etiqueta no puede estar vacía")
                self.assertNotEqual(etiquetas[clave], clave, "no debe mostrar la clave")

    def test_desplegable_del_marco_muestra_etiquetas_y_guarda_la_clave(self):
        from freecad.vdo.datos.formularios import PUERTA_BLOQUES
        campo = _campo_de_formulario(PUERTA_BLOQUES, "material_marco")
        self.assertEqual(campo["items"], etiquetas_materiales())
        etiqueta, dato = campo["items"][0]
        self.assertEqual((etiqueta, dato), ("Melamina Estándar", "melamina_standar"))
        self.assertIn(("Roble RH", "roble_rh"), campo["items"])
        self.assertIn(("MDF", "mdf"), campo["items"])


if __name__ == "__main__":
    unittest.main()
