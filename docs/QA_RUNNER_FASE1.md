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
- Causa: **identificada en QA-D21** (sección siguiente). Cualquier `freecadcmd` lanzado con HOME real reescribe `user.cfg` y `system.cfg` al salir, aunque no haya cambios; por eso el contenido queda igual y solo cambia el mtime.

## Límites

- El runner no aísla HOME: FreeCAD lee su configuración al arrancar, antes de ejecutar el runner. Hay que lanzarlo con HOME temporal.
- El smoke L3 escribe en un directorio temporal (o en `VDO_TEST_SALIDA_DIR`); ya no escribe en `~/.local/share/FreeCAD/Macro`.
- El test `test_excepcion_bajo_freecadcmd` usa HOME temporal propio.
- Los conteos de nivel 1 dependen del modo de ejecución (`python3 -I` aquí; F1-2 usó `python3 -S`) y no son comparables entre sí.

## QA-D21: el runner no aísla HOME de FreeCAD

### Causa (medida)

- Variable: `HOME`, o `XDG_CONFIG_HOME` si está definida. FreeCAD fija su carpeta de usuario al arrancar. Con `HOME` temporal y sin XDG escribe en `<HOME>/.config/FreeCAD/v26-3/`. Con `XDG_CONFIG_HOME` definida, usa `$XDG_CONFIG_HOME/FreeCAD/v26-3/`.
- Escritura al salir: un `freecadcmd` de prueba que no cambia nada reescribe `user.cfg` y `system.cfg` del perfil de su HOME. Control: copia del perfil en `/tmp/vdo_plan/qa-d21/home_copia`, mtime `12:10:51` a `20:28:11`, sha256 igual (`e5ad49ac…` y `b7cade79…`).
- Lo que explica el incidente: contenido idéntico y mtime nuevo. Coincide con `drv_old.py` (`fase1/runner/exp/`, mtime 11:36:43, igual que `user.cfg`). Ese script se lanzó sin HOME aislado; es inferencia, no hay log.
- Cambiar `os.environ["HOME"]` dentro del script no redirige nada: la ruta ya está fijada (medido con `hA`/`hB`). El runner no puede fijar el perfil de FreeCAD desde dentro.
- `HOME` sin definir no escribe en el perfil real, pero FreeCAD se cae con SIGSEGV (ruta `//`). Medido.
- Lanzamientos aislados (`env -i` con HOME y XDG temporales, como `scripts/run_suite.sh`): el perfil real no cambió, ni contenido ni mtime (`12:10:51`).

### Qué hace ahora el runner

- Aborta con código 2 antes de ejecutar si HOME es el directorio home real (`_home_es_perfil_real`).
- Chequeo posterior: si `user.cfg` o `system.cfg` del perfil real cambian durante la suite, sale con 1. No ve la escritura que FreeCAD hace al salir: esa solo se evita lanzando con HOME temporal.
- `tests/test_runner_salida.py`: prueba de aborto con HOME real (roja antes del cambio) y prueba con `freecadcmd` y HOME temporal, donde FreeCAD fija su ruta dentro del HOME temporal y el perfil real no cambia (sha256 y mtime).

### Estado de los ficheros de configuración

- `system.cfg`: regenerado con `freecadcmd` con HOME y XDG vacíos (`/tmp/vdo_plan/qa-d21/limpio/`). Difiere del actual en una línea en blanco tras `<FCParameters>` (1100 frente a 1099 bytes). `diff -B` no muestra diferencias. No se ha restaurado nada.
- `user.cfg`: verificado en F0-2 (sin cambios de contenido).

### Enlace del workbench (no tocado)

- `~/.local/share/FreeCAD/v26-3/Mod/VDO` apunta hoy a `/home/javi/Proyectos/VDO_freecad_workbench`, no al repo VDO-minimalismo (`readlink -f`). Repuntarlo es decisión del usuario.

