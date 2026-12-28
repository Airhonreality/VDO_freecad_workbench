# QA-D12: insertos Bj_* huérfanos al borrar el COCO

Fecha: 2026-12-27. Versión: FreeCAD 26.3.0 (Revision 49480). Plan: `docs/PLAN_CORRECCION_PUNTUACION.md` §3.3, decisión 7.

## Causa

`COCO.Hijos` enlaza los insertos y cada inserto apunta a su COCO con `ParentCOCO`. FreeCAD no borra los objetos enlazados al borrar el enlazador. Ningún hook del Proxy se ejecuta al borrar por API, y `ViewProvider.onDelete` solo corre en la GUI.

## Decisión (decisión 7)

Cascada, porque el deshacer restaura los hijos. No se implementa reparentar.

Medición (`probe_undo2.log`, FreeCAD 26.3.0, transacción del documento):

| Paso | Insertos `Bj_*` | Geometría |
|---|---|---|
| Antes de borrar | 2 | igual |
| Tras borrar el COCO | 0 | — |
| Tras deshacer | 2 (COCO restaurado) | igual al inicial |

Sin observador, tras borrar quedan 2 insertos huérfanos (medido, mismo log).

## Implementación

- `freecad/vdo/cad/cascada_borrado.py`: observador de documento (`slotDeletedObject`). Borra solo los insertos que están en `Hijos` y cuyo `ParentCOCO` apunta al COCO borrado.
- `freecad/vdo/commands.py`, `register_all()`: registra el observador. `InitGui` lo llama al cargar la GUI.
- `Init.py` no se toca.

## Pruebas

`tests/test_coco_borrado_insertos.py`:
- `test_borrar_coco_por_api_retira_sus_insertos`
- `test_deshacer_restaura_coco_e_insertos`
- `test_no_borra_objetos_del_usuario` y `test_inserto_de_otro_coco_no_se_borra` (guardas)
- `test_registro_tras_inicializar_gui_instala_observador` y `test_registro_es_idempotente`

El commit rojo (`test(cad): borrado de COCO deja insertos huérfanos`) falla antes de la corrección.

## Límite conocido: headless

**Estado: límite aceptado** (decisión E del usuario): borrado por API sin GUI no cascadea; registrado como límite aceptado; no es flujo de usuario.

Sin InitGui (freecadcmd, scripts, CI), `register_all` no se ejecuta, así que el observador no está instalado. El borrado por API no cascadea y los insertos quedan huérfanos, como antes de la corrección. Con FreeCADGui simulado en pruebas; el comportamiento GUI real no está automatizado.

Recomendación (opcional): un aviso en el log al borrar un COCO con insertos sin observador. Requiere un punto de registro headless (Init.py).
