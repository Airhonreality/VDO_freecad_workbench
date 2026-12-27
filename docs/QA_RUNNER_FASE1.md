# Resultados del runner en fase 1 (F1-5) e incidente de configuración

## Commit medido

Las cifras de la tabla son del commit indicado, no del HEAD de la rama en el momento de leer este documento.

| Commit | Qué es | GUI (freecadcmd) | Nivel 1 (python3 -I) |
|---|---|---|---|
| `65ae2cd` | HEAD de `minimalismo-ui` al medir (incluye F1-4: 6b5a656, 4bb9c69) | ejecutados=380 fallos=0 errores=0 skip=26 | ejecutados=382 fallos=0 errores=0 skip=36 |
| `bbca177` | Runner corregido (F1-5), sobre `38ae5b0` | ejecutados=374 fallos=0 errores=0 skip=26 | ejecutados=376 fallos=0 errores=0 skip=36 |
| `088352f` | Rama `fix/runner-salida` antes de integrar, base `ffa41ec` | ejecutados=368 fallos=0 errores=0 skip=26 | ejecutados=370 fallos=0 errores=0 skip=36 |

Las cifras de `088352f` son de un estado anterior y no son el estado actual. La diferencia con `bbca177` viene de los commits de `minimalismo-ui` entre `ffa41ec` y `bbca177` (`git log --oneline ffa41ec..bbca177`), que añaden tests.

## Comando

Cada suite se lanza con HOME y XDG en un directorio temporal, en un worktree del commit medido:

```
env -i PATH=/usr/bin:/bin LANG=C.UTF-8 LC_ALL=C.UTF-8 HOME=<tmp>/home \
  XDG_CONFIG_HOME=<tmp>/home/.config XDG_DATA_HOME=<tmp>/home/.local/share XDG_CACHE_HOME=<tmp>/home/.cache \
  QT_QPA_PLATFORM=offscreen VDO_TEST_DIR=tests VDO_TEST_OUT=<salida> freecadcmd tools/run_tests.py   # GUI
env -i (mismas variables sin QT_QPA_PLATFORM) VDO_TEST_DIR=tests VDO_TEST_OUT=<salida> python3 -I tools/run_tests.py   # nivel 1
```

Todas las ejecuciones terminan con código 0. Los logs están en `/tmp/vdo_plan/fase1/runner/` (`head_*`, `bbca_*`, `gui.log`, `nivel1.log`).

## Incidente de configuración

- Hecho: `~/.config/FreeCAD/v26-3/user.cfg` y `system.cfg` tienen mtime y ctime `2026-12-27 11:36:43`. Tamaños: 73027 y 1099 bytes. No se restauró nada.
- `user.cfg`: contenido verificado. El diff actual frente a `user.cfg.bak_before_vdo` y frente a `user.cfg.bak_20261029_230757` es idéntico, byte a byte, al guardado en F0-2 (`/tmp/vdo_plan/fase0/F0-2/user_cfg.diff`). Con dos referencias fijas, el contenido actual es el de F0-2.
- `system.cfg`: no hay copia de referencia. Su contenido **no está verificado**.
- Causa: **no identificada**. Ningún log registra freecadcmd con HOME real. Durante la sesión hubo invocaciones exploratorias de freecadcmd sin HOME aislado (`probe.py`, `probe2.py`, `drv_old.py`, sin log). No se puede confirmar ni descartar que sean la causa. En el momento de comprobar no había ningún proceso de FreeCAD en ejecución.

## Límites

- El runner no aísla HOME: FreeCAD lee su configuración al arrancar, antes de ejecutar el runner. Hay que lanzarlo con HOME temporal.
- El smoke L3 escribe en un directorio temporal (o en `VDO_TEST_SALIDA_DIR`); ya no escribe en `~/.local/share/FreeCAD/Macro`.
- El test `test_excepcion_bajo_freecadcmd` usa HOME temporal propio.
- Los conteos de nivel 1 dependen del modo de ejecución (`python3 -I` aquí; F1-2 usó `python3 -S`) y no son comparables entre sí.
