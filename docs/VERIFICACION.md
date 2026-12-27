# Verificación de carga: `tools/vdo_verify.py`

Arnés que comprueba que el workbench VDO **carga y funciona dentro de FreeCAD**, no solo que los archivos existen. Complementa a `tools/auditoria/minimalismo.py` (métricas de fase) y a `tests/` (pruebas unitarias y de comportamiento). No sustituye a ninguno.

## Cómo ejecutarlo

Desde la raíz del repo:

| Comando | Niveles | FreeCAD |
|---|---|---|
| `python3 tools/vdo_verify.py --solo-estatico` | N1 | no |
| `python3 tools/vdo_verify.py` | N1 y N2 | `freecadcmd` |
| `python3 tools/vdo_verify.py --gui` | N1 a N3 | `freecad`, offscreen |
| `python3 tools/vdo_verify.py --e2e` | N1 a N5 | `freecad`, offscreen |
| `xvfb-run -a python3 tools/vdo_verify.py --e2e --ventana` | N1 a N5, con captura de canvas | `freecad` con pantalla virtual |

Opciones:

- `--home DIR`: HOME aislado para FreeCAD. Por defecto es un directorio temporal que se borra al terminar. Nunca acepta el HOME real.
- `--artefactos DIR`: `informe.json`, capturas y la demo guardada. Por defecto `.verif/` (gitignored).
- `--ventana`: usa la pantalla actual y habilita los pasos que necesitan OpenGL. Sin ventana, FreeCAD corre offscreen.

El arnés crea en el HOME temporal `.local/share/FreeCAD/Mod/<paquete>` enlazado al repo y ejecuta FreeCAD con ese HOME. No toca `~/.local/share/FreeCAD`.

**Código de salida:** 0 si no hay ningún FALLO; 1 si hay alguno. Cada comprobación imprime `OK`, `FALLO`, `AVISO` o `NO APLICA`, y `NO APLICA` siempre lleva su motivo.

## Qué comprueba

**N1 ESTÁTICO** (sin FreeCAD, siempre):

- Estructura: `Init.py`, `InitGui.py`, `package.xml`, paquete `freecad/vdo` con las capas `core`, `cad`, `ui` y `datos` (cada una con `__init__.py`). No existe `freecad/vdo/app/` (MN-01). No existe `freecad/__init__.py` (espacio de nombres compartido con los addons).
- `Init.py` e `InitGui.py` usan `__file__` solo dentro de `try/except NameError`.
- Los métodos de las clases de `InitGui.py` no usan globales del módulo (FreeCAD ejecuta ese archivo con dos espacios de nombres).
- `package.xml`: `name`, `classname` definido en `InitGui.py` e iconos existentes.
- `core/paths.py` resuelve el icono del workbench.
- MN-03: `core/` no importa `cad`, `ui`, `commands` ni `creacion`; `cad/` no importa `ui`, `commands` ni `creacion`; `ui/` no importa `commands` ni `creacion`. Los imports relativos se resuelven.
- P4: `core/` no importa FreeCAD ni Qt a nivel de módulo (las importaciones perezosas sí se permiten).
- No hay imports de módulos `vdo_*` (nombre anterior a ADR-MN09).
- Los JSON de `datos/` parsean. En `modulos.json`, cada `factory` es una función de su módulo, cada `panel` está registrado en `ui/interfaz.py` y cada `icon` existe.
- `commands.py`: cada id de `COMANDOS` tiene su clase; `BARRAS` solo referencia comandos registrados; todo comando aparece en una barra o en un menú; los iconos existen y cada `MODULE_KEY` está en `modulos.json`.
- Los goldens de `tests/golden/*.json` parsean.
- AVISO: copias de VDO distintas en `Mod/` del sistema o del usuario (no bloquea).

**N2 CONSOLA** (`freecadcmd`): `Init.py` arranca sin errores de inicialización y carga el repo verificado (no otra copia); el paquete `freecad.vdo` se importa desde ese mismo repo; todos los módulos de `freecad/vdo` importan. Un módulo con addon opcional (`nesting_workflow`, que necesita el Nesting Workbench) queda como `NO APLICA` si falla solo por ese addon.

**N3 GUI** (`freecad`): el paquete `freecad.vdo` que carga FreeCAD es el repo verificado; `VDOWorkbench` está registrado y se activa; todos los comandos de `COMANDOS` quedan registrados en FreeCAD; el icono del workbench existe.

**N4 END-TO-END** (`freecad`):

- Cada comando de creación de la barra abre su panel, crea un módulo y, cancelado con Escape, no deja objetos del módulo. Las hojas `Params` y `Params_Melamina` son infraestructura y no cuentan.
- Cada módulo de `modulos.json` produce geometría al crearse.
- COCO y panel por API tienen volumen; el documento se guarda, se reabre y el contenido y el workbench siguen ahí.
- Captura del canvas: solo con `--ventana`.

**N5 INSERTOS** (`freecad`, COCO con tres cajones):

- Los cajones se materializan como hijos del COCO y tienen volumen propio.
- Quedan escalonados en altura.
- Quedan dentro del mueble en X, Z e Y (tolerancia de 1 mm; la fachada puede sobresalir por delante).
- La lista de corte no duplica piezas y tiene al menos 5 + 6 por cajón.
- Vaciar el vano no deja cajones huérfanos.
- Borrar el COCO con `Std_Delete`, confirmando el diálogo de dependencias, no deja insertos huérfanos.

Cada paso de una sonda vuelca el informe antes de ejecutarse. Si FreeCAD se cuelga, el informe indica el paso en curso.

## Qué NO comprueba

- **La suite de pruebas** (`tests/`): se ejecuta con `tools/run_tests.py`.
- **El aspecto visual**: la captura se genera, pero no se compara con un golden visual. La revisión visual (M10) es humana.
- **La instalación real del usuario** (`~/.local/share/FreeCAD`): el arnés usa un HOME aislado. La instalación limpia se verifica con `tools/build_zip.py` en un HOME temporal (M10).
- **Otros entornos**: Flatpak, Windows y macOS.
- **El árbol de objetos** (`claimChildren` del COCO): no se comprueba.
- **Los valores de los goldens**: N1 solo valida que son JSON. Los compara `tests/test_goldens.py`.
- **Lint y tipos** (ruff, mypy): fuera del arnés.

## Limitaciones medidas

- Offscreen no tiene contexto OpenGL: `saveImage` se cuelga. Por eso la captura exige `--ventana`. Con `xvfb-run -a` sí funciona.
- Borrar un COCO con insertos abre el diálogo "Dependencias de objetos". La sonda lo confirma como lo haría una persona y comprueba el resultado. El botón "Sí" se busca por su rol Qt (`YesRole`), no por el texto: FreeCAD lo traduce ("&Sí" en español, "&Yes" en inglés) y una búsqueda por texto rechazaba el diálogo sin avisar.

## Carpintería: comprobaciones que no aplican a minimalismo

El arnés original de la línea carpintería (`carpinteria-parametrica`) se adaptó a esta estructura. Estas comprobaciones no aplican, y el informe las lista como `NO APLICA` con su motivo:

| Comprobación de carpintería | Motivo |
|---|---|
| `VDO/shared/` presente | No hay capa `shared`: MN-02 fija `core`, `cad`, `ui` y `datos`. |
| `VDO/vdo_manifest.json` presente | El manifiesto es `datos/manifest.json`, que se valida como JSON. |
| Despliegue `Macro/` → `Mod/` (`--deploy`) | El repo es el propio módulo; la instalación de prueba es un enlace en un HOME aislado. |
| Muro BIM de Arch en el E2E | No es un módulo VDO de minimalismo. |
| Carcasa del COCO como hijos (T4/T6) | La carcasa es geometría del propio COCO; `Hijos` guarda solo insertos. |

La clase del workbench está en `InitGui.py` y no en `VDO/vdo_initgui.py`; el arnés comprueba la misma condición con el `classname` de `package.xml`.

## Añadir una comprobación

- **Estática (N1):** una función que llame a `veredicto(...)`.
- **Con FreeCAD:** un cuerpo `CUERPO_*` con llamadas a `paso(...)`. Cada paso aparece en el informe sin más código.
- **En ambos casos**, añade en `tests/test_vdo_verify.py` un defecto de prueba que la comprobación deba detectar.
