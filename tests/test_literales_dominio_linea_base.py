"""Línea base de pares nombre-valor de dominio por fichero (modo puro).

tests/soporte/baseline_literales.json guarda cuántos pares de dominio (ver
tests/soporte/literales_dominio.py) tiene cada fichero de freecad/vdo. El conteo solo puede
bajar: si un fichero sube, el test falla. Si baja, también falla hasta que se actualice el JSON,
así la línea base siempre refleja el estado real.

Para regenerar tras bajar el conteo (decisión revisada, no por comodidad):
    python3 -m tests.test_literales_dominio_linea_base --regenerar
"""

import json
import os
import sys
import unittest

from tests.soporte.literales_dominio import pares_dominio

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VDO = os.path.join(RAIZ, "freecad", "vdo")
BASELINE = os.path.join(RAIZ, "tests", "soporte", "baseline_literales.json")


def contar_por_fichero():
    """{ruta relativa a freecad/vdo: nº de pares de dominio}, solo ficheros con pares."""
    conteos = {}
    for base, dirs, ficheros in os.walk(VDO):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for nombre in ficheros:
            if not nombre.endswith(".py"):
                continue
            ruta = os.path.join(base, nombre)
            with open(ruta, encoding="utf-8") as f:
                n = len(pares_dominio(f.read(), ruta))
            if n:
                conteos[os.path.relpath(ruta, VDO).replace(os.sep, "/")] = n
    return dict(sorted(conteos.items()))


def cargar_baseline():
    with open(BASELINE, encoding="utf-8") as f:
        return json.load(f)


class LineaBaseLiteralesTests(unittest.TestCase):

    def test_conteo_no_sube_y_la_linea_base_esta_al_dia(self):
        base = cargar_baseline()
        actual = contar_por_fichero()
        subidas = [f"{f}: {base.get(f, 0)} -> {n}" for f, n in actual.items()
                   if n > base.get(f, 0)]
        bajadas = [f"{f}: {base[f]} -> {actual.get(f, 0)}" for f in base
                   if actual.get(f, 0) < base[f]]
        self.assertEqual(subidas, [],
                         "Sube el conteo de pares de dominio. Usar datos/valores.py o "
                         "core/defaults.py en vez de literales:\n" + "\n".join(subidas))
        self.assertEqual(bajadas, [],
                         "El conteo baja: actualizar tests/soporte/baseline_literales.json "
                         "(python3 -m tests.test_literales_dominio_linea_base --regenerar):\n"
                         + "\n".join(bajadas))


if __name__ == "__main__":
    if "--regenerar" in sys.argv:
        with open(BASELINE, "w", encoding="utf-8") as f:
            json.dump(contar_por_fichero(), f, ensure_ascii=False, indent=2, sort_keys=True)
            f.write("\n")
        print("Línea base regenerada:", BASELINE)
    else:
        unittest.main()
