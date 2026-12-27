"""Pruebas del arnés tools/vdo_verify.py.

Cada comprobación del arnés debe fallar cuando el defecto que vigila aparece. Estas
pruebas copian el repo a un directorio temporal, introducen un defecto en la copia
y comprueban que el arnés sale con código 1 y que la comprobación aparece en FALLO.

- Las comprobaciones de N1 (estáticas) corren siempre: son rápidas.
- Las de N2 a N5 necesitan FreeCAD y son lentas. Se activan con VDO_VERIFY_FREECAD=1.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
HAY_FREECAD = bool(shutil.which("freecad") and shutil.which("freecadcmd"))
SOLO_CON_FREECAD = unittest.skipUnless(
    HAY_FREECAD and os.environ.get("VDO_VERIFY_FREECAD") == "1",
    "pruebas con FreeCAD: requieren freecad y freecadcmd y VDO_VERIFY_FREECAD=1")
PYTHON = shutil.which("python3") or sys.executable


def _copiar_repo(destino: Path) -> Path:
    """Copia del worktree (sin .git, artefactos ni cachés) para introducir defectos."""
    copia = destino / "repo"
    shutil.copytree(RAIZ, copia, ignore=shutil.ignore_patterns(
        ".git", ".verif", "__pycache__", "*.pyc"))
    return copia


def _reemplazar(ruta: Path, viejo: str, nuevo: str) -> None:
    texto = ruta.read_text(encoding="utf-8")
    assert texto.count(viejo) >= 1, f"ancla no encontrada en {ruta.name}: {viejo[:60]!r}"
    ruta.write_text(texto.replace(viejo, nuevo), encoding="utf-8")


def _anexar(ruta: Path, bloque: str) -> None:
    ruta.write_text(ruta.read_text(encoding="utf-8") + bloque, encoding="utf-8")


def _arnés(copia: Path, salida: Path, *args: str, timeout: int = 900) -> tuple[int, str]:
    """Ejecuta el arnés de la copia; devuelve (código, salida)."""
    r = subprocess.run([PYTHON, str(copia / "tools" / "vdo_verify.py"), *args,
                        "--artefactos", str(salida)],
                       capture_output=True, text=True, timeout=timeout)
    return r.returncode, r.stdout + r.stderr


def _hay_fallo(salida: str, nombre: str) -> bool:
    """True si alguna línea FALLO contiene el nombre de la comprobación esperada."""
    return any(linea.lstrip().startswith("FALLO") and nombre in linea
               for linea in salida.splitlines())


class TestN1RepoLimpio(unittest.TestCase):
    """El repo sin defectos debe pasar N1 con código 0."""

    def test_repo_limpio_pasa_n1(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc, salida = _arnés(RAIZ, Path(tmp), "--solo-estatico")
        self.assertEqual(rc, 0, salida)
        self.assertNotRegex(salida, r"(?m)^  FALLO")


class TestN1Defectos(unittest.TestCase):
    """Cada comprobación de N1 detecta el defecto que vigila."""

    def _caso(self, mutar, comprobacion: str, *args: str) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            copia = _copiar_repo(Path(tmp))
            mutar(copia)
            rc, salida = _arnés(copia, Path(tmp), "--solo-estatico", *args)
        self.assertEqual(rc, 1, salida)
        self.assertTrue(_hay_fallo(salida, comprobacion),
                        f"no aparece FALLO '{comprobacion}':\n{salida}")

    def test_init_usa_file_sin_proteccion(self):
        self._caso(lambda c: _anexar(c / "Init.py", "\n_RUTA = __file__\n"),
                   "Init.py: __file__")

    def test_initgui_metodo_usa_global(self):
        def mutar(c):
            _reemplazar(c / "InitGui.py", 'return "Gui::PythonWorkbench"', "return _ICON")
        self._caso(mutar, "InitGui.py: métodos sin globales")

    def test_classname_no_definida_en_initgui(self):
        def mutar(c):
            _reemplazar(c / "package.xml", "<classname>VDOWorkbench</classname>",
                        "<classname>VDOWorkbenchX</classname>")
        self._caso(mutar, "package.xml: name, classname e iconos")

    def test_icono_de_package_inexistente(self):
        def mutar(c):
            _reemplazar(c / "package.xml", "<icon>Resources/icons/vdo_workbench.svg</icon>",
                        "<icon>Resources/icons/no_existe.svg</icon>")
        self._caso(mutar, "package.xml: name, classname e iconos")

    def test_mn03_core_importa_ui(self):
        self._caso(lambda c: _anexar(c / "freecad/vdo/core/defaults.py",
                                     "\nfrom freecad.vdo.ui import placement  # defecto\n"),
                   "MN-03: core/ no importa capas superiores")

    def test_mn03_cad_importa_ui(self):
        self._caso(lambda c: _anexar(c / "freecad/vdo/cad/panel.py",
                                     "\nfrom freecad.vdo.ui import placement  # defecto\n"),
                   "MN-03: cad/ no importa capas superiores")

    def test_p4_core_importa_freecad_a_nivel_de_modulo(self):
        self._caso(lambda c: _anexar(c / "freecad/vdo/core/defaults.py",
                                     "\nimport FreeCAD  # defecto\n"),
                   "P4: core/ sin FreeCAD ni Qt")

    def test_factory_inexistente(self):
        self._caso(lambda c: _reemplazar(c / "freecad/vdo/datos/modulos.json",
                                         '"make_coco"', '"make_coco_no"'),
                   "modulos.json: factory resuelve")

    def test_panel_no_registrado(self):
        self._caso(lambda c: _reemplazar(c / "freecad/vdo/datos/modulos.json",
                                         '"panel": "panel.coco"', '"panel": "panel.fantasma"'),
                   "modulos.json: panel registrado")

    def test_icono_de_modulo_inexistente(self):
        self._caso(lambda c: _reemplazar(c / "freecad/vdo/datos/modulos.json",
                                         '"icon": "vdo_coco.svg"', '"icon": "no_existe.svg"'),
                   "modulos.json: iconos existen")

    def test_json_de_datos_corrupto(self):
        self._caso(lambda c: (c / "freecad/vdo/datos/anclajes.json").write_text(
            "{ roto", encoding="utf-8"), "JSON de datos/")

    def test_comando_sin_clase(self):
        self._caso(lambda c: _reemplazar(c / "freecad/vdo/commands.py",
                                         '"VDO_AbrirVDO": CmdAbrirVDO,',
                                         '"VDO_AbrirVDO": CmdNoExiste,'),
                   "COMANDOS: cada id tiene su clase")

    def test_comando_inalcanzable(self):
        self._caso(lambda c: _reemplazar(c / "freecad/vdo/commands.py",
                                         '"VDO_AbrirVDO": CmdAbrirVDO,',
                                         '"VDO_AbrirVDO": CmdAbrirVDO,\n'
                                         '    "VDO_Huerfano": CmdCrearHoja,'),
                   "todo comando es alcanzable")

    def test_module_key_desconocido(self):
        self._caso(lambda c: _reemplazar(c / "freecad/vdo/commands.py",
                                         'MODULE_KEY = "coco_4c"', 'MODULE_KEY = "coco_xx"'),
                   "comandos: iconos y MODULE_KEY")

    def test_freecad_con_init_rompe_namespace(self):
        self._caso(lambda c: (c / "freecad" / "__init__.py").write_text(
            "# defecto\n", encoding="utf-8"), "freecad/ sin __init__.py")

    def test_app_reaparece(self):
        def mutar(c):
            (c / "freecad" / "vdo" / "app").mkdir()
            (c / "freecad" / "vdo" / "app" / "__init__.py").write_text("", encoding="utf-8")
        self._caso(mutar, "MN-01: app/ eliminado")

    def test_import_legado_vdo(self):
        self._caso(lambda c: _anexar(c / "freecad/vdo/core/defaults.py",
                                     "\nimport vdo_legado  # defecto\n"),
                   "sin imports de módulos vdo_*")

    def test_paths_roto(self):
        self._caso(lambda c: _reemplazar(c / "freecad/vdo/core/paths.py",
                                         "parents[3]", "parents[2]"),
                   "core/paths.py resuelve el icono")

    def test_golden_corrupto(self):
        self._caso(lambda c: (c / "tests/golden/finish.json").write_text(
            "{", encoding="utf-8"), "goldens JSON válidos")


@SOLO_CON_FREECAD
class TestFreeCADDefectos(unittest.TestCase):
    """Defectos que solo se ven con FreeCAD real: N2, N3, N4 y N5."""

    def _caso(self, mutar, comprobacion: str, *args: str) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            copia = _copiar_repo(Path(tmp))
            mutar(copia)
            rc, salida = _arnés(copia, Path(tmp), *args)
        self.assertEqual(rc, 1, salida[-4000:])
        self.assertTrue(_hay_fallo(salida, comprobacion),
                        f"no aparece FALLO '{comprobacion}':\n{salida[-4000:]}")

    def test_n2_modulo_que_no_importa(self):
        self._caso(lambda c: _anexar(c / "freecad/vdo/core/defaults.py",
                                     '\nraise ImportError("defecto de prueba")\n'),
                   "importación de todos los módulos")

    def test_n3_comando_que_no_se_registra(self):
        self._caso(lambda c: _reemplazar(
            c / "freecad/vdo/commands.py",
            "    for nombre, clase in COMANDOS.items():",
            '    for nombre, clase in COMANDOS.items():\n'
            '        if nombre == "VDO_Coco4C":\n'
            '            continue'),
            "comandos registrados", "--gui")

    def test_n4_cancelar_no_deja_restos(self):
        # Cancelar deja de avisar al flujo: el módulo creado con el comando queda.
        self._caso(lambda c: _reemplazar(
            c / "freecad/vdo/ui/task_base.py",
            'self._vdo_cerrar("abort")\n        self._vdo_call_cancel()',
            'self._vdo_cerrar("abort")'),
            "crear: comando VDO_Coco4C", "--e2e")

    def test_n4_pieza_no_se_crea(self):
        self._caso(lambda c: _reemplazar(
            c / "freecad/vdo/cad/panel.py",
            "    orientacion = _validar_orientacion(configuracion)",
            '    if configuracion.get("nombre") == "Panel_Demo":\n'
            '        return None\n'
            '    orientacion = _validar_orientacion(configuracion)'),
            "api_y_guardado", "--e2e")

    def test_n5_insertos_huerfanos_al_retirar(self):
        self._caso(lambda c: _reemplazar(
            c / "freecad/vdo/ui/coco_unified_task.py",
            "        self._eliminar_huerfanos(doc, coco_obj, hijos_nuevos)",
            "        pass"),
            "retirar_insertos_sin_huerfanos", "--e2e")


if __name__ == "__main__":
    unittest.main()
