# Clasificación de SKIP por causa

Estado: F1-2 del plan de corrección (`docs/PLAN_CORRECCION_PUNTUACION.md` §3.7).

Medición de nivel 1: 2026-12-27, HEAD `2029a06` (tras la corrección de zócalo). Antes de la corrección, en `eba6ac3`: 369 ejecutados, 0 fallos, 0 errores, 160 SKIP.
Medición de la GUI: 2026-12-27 sobre `ffa41ec` (baseline F1-1). No se ha vuelto a medir en el HEAD actual.

## Totales

| Suite | Commit | Ejecutados | Fallos | Errores | SKIP |
|---|---|---|---|---|---|
| Nivel 1 (pura, sin FreeCAD) | `2029a06` | 369 | 0 | 0 | 156 |
| GUI (freecadcmd) | `ffa41ec` | 361 | 5 | 0 | 26 |

La cifra "113 SKIP de 291" de `PLAN_CORRECCION_PUNTUACION.md` está obsoleta. La cifra vigente es la medida en el HEAD.

## SKIP por categoría

| Categoría | Significado | Nivel 1 (`2029a06`) | GUI (`ffa41ec`) |
|---|---|---|---|
| SIN_FREECAD | Requiere FreeCAD real (`requiere_freecad`, `freecadcmd` o módulo que importa FreeCAD) | 129 | 0 |
| SIN_GUI | Requiere FreeCAD con GUI (`requiere_gui`) | 26 | 26 |
| SIN_ADDON | Requiere addon o módulo externo | 0 | 0 |
| POR_DISENO | Marcado skip a propósito | 0 | 0 |
| CODIGO (pendiente) | Skip que oculta código puro; requiere refactor | 1 | 0 |
| CORREGIDO | Skip de código puro eliminado (ver abajo) | 4 (en `eba6ac3` eran SKIP) | - |

Los SKIP de nivel 1 suman 129 + 26 + 1 = 156. Todos proceden de condiciones de entorno (`tests/soporte/requisitos.py`) o de `SkipTest` explícito en `test_goldens.py`, `test_headless_core.py` y `test_comandos_workbench.py`. No hay skips incondicionales.

## CODIGO pendiente

- `test_guardian_locale.GuardianLocaleTests.test_valor_que_desborda_2_53_lanza_error`: importa FreeCAD a nivel de módulo. Requiere refactor del módulo para que la parte pura corra sin FreeCAD.

## CORREGIDO

- `test_vdo_zocalo.ZocaloGeometryTests`: `test_geometria_con_trasera`, `test_sin_trasera_y_amarres`, `test_despiece_longitudes`, `test_errores_de_configuracion`. Solo ejercen `freecad.vdo.core.zocalo_core` (puro). Se quitó el decorador de clase `@requiere_freecad` y el import de `zocalo_core` se separó del import de FreeCAD. Pasan en nivel 1. `test_make_zocalo_sin_solapes` conserva su decorador y sigue en SKIP (requiere FreeCAD real). Commit: `fix(tests): ejecutar tests puros de zócalo sin FreeCAD (QA-SKIP)`.

## Vigilancia QA-D05 (SIN_FREECAD, nivel 1)

18 SKIP prueban la parte de UI y `cad/` de QA-D05: `test_coco_dimensiones_freecad` (11) e `test_inspector_dimensiones_aviso` (7). El requisito de FreeCAD es real. La validación pura de QA-D05 corre en nivel 1 (`test_validacion_dimensiones.py`).

## Nota de ejecución de nivel 1 (medición, no comando oficial)

El comando documentado en `docs/ARQUITECTURA.md`, `python3 -I tools/run_tests.py`, salía con código 1 en `2029a06` (medido 2026-12-27). Lanza `NameError: name 'unittest' is not defined` en `_ids()` (`tools/run_tests.py` de `2029a06`, línea 21). Al descubrir tests, `import freecad` carga el paquete del sistema `/usr/lib/python3.14/site-packages/freecad` y el FreeCAD real, y el global `unittest` desaparece del `__main__`. El fallo no se reproduce en `bbca177` (ni en HEAD): con el runner corregido, `python3 -I tools/run_tests.py` sale con código 0 y da `ejecutados=376 fallos=0 errores=0 skip=36` (comprobado con `git archive` en directorio temporal, mismas variables de entorno aisladas).

Comando usado para la medición (HOME y XDG aislados en `/tmp/vdo_plan/fase1/skip/`):

    env -i PATH=/usr/bin:/bin LANG=C.UTF-8 LC_ALL=C.UTF-8 HOME=/tmp/vdo_plan/fase1/skip/home \
      XDG_CONFIG_HOME=... XDG_DATA_HOME=... XDG_CACHE_HOME=... QT_QPA_PLATFORM=offscreen \
      PYTHONPATH=/tmp/vdo_plan/fase1/skip/qtonly VDO_TEST_DIR=tests VDO_TEST_OUT=<salida> \
      python3 -S tools/run_tests.py

`qtonly/` contiene solo enlaces a `/usr/lib/python3.14/site-packages/PySide6` y `shiboken6`. Sin ese `PYTHONPATH`, `-S` deja 13 ERROR por PySide ausente.
