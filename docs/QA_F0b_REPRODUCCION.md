# QA F0b: reproducción de H-01, H-02 y H-17

Fecha: 2026-12-28 · Rama: qa/er01-2026-12-27 (base 30918f4) · Sin cambios de producto.

## Resultados

| ID | Estado | Métrica reproducible | Artefacto |
|---|---|---|---|
| H-01 | CONFIRMADA (DF-01, A) | Tras reabrir y aceptar el panel, `VDO_Contenido_JSON` queda `{}` (cantidad 3 / "Push" perdidas); tras el Inspector hay 2 entradas de cajón en la celda | `/tmp/vdo_qa/run-20261228/F0b/H-01.json` |
| H-02 | CONFIRMADA (DF-02, A) | Subdivisión del Inspector con el panel abierto: 2 vanos hoja → 1 tras Aceptar; cajón del Inspector → `{}` tras Aceptar | `/tmp/vdo_qa/run-20261228/F0b/H-02.json` |
| H-17 | CONFIRMADA en parte: **DF-07** (B, origen GUI). Subdividir: pulsar la pestaña y "Aplicar" crean 2 entradas de deshacer; un Ctrl+Z deja 2 hojas en eje Y, no el original (hacen falta 2). Quitar (Restaurar Vacío): REFUTADA para ese caso (1 entrada; un deshacer restaura) | `/tmp/vdo_qa/run-20261228/F0b/H-17.json` (reemplaza a la v1 REFUTADA, conservada como `H-17_v1_REFUTADA_superseded.json`); reproducción `/tmp/vdo_qa/run-20261228/REV_F0F1/h17/` |

Detalle de defectos: `/tmp/vdo_qa/DEFECTOS.md` (DF-01, DF-02 y, tras la revisión RV-04, DF-07).

## Actualización del registro de H-17 (D2)

`docs/NO_PROBADO_FASE3.md` (D2) marca "Los cambios de vano no dejan entrada de deshacer" como defecto. Ese registro es anterior a la corrección **QA-D16** (`4de7998`, "cada cambio de vano en una transacción"), que ya está en la rama: `ui/inspector_acciones.py:147` abre la transacción "Editar vano COCO". Con QA-D16 desaparece la ausencia total de entrada de deshacer, pero **no** que un deshacer baste: ver la sección siguiente. La prueba `tests/test_no_probado_params_vanos_nesting.py::VanosTests::test_subdividir_deja_entrada_de_deshacer` solo comprueba que hay una entrada.

Estado de D2 a fecha de F0b: **parcialmente corregido (QA-D16)**; el caso subdividir sigue en DF-07. El fichero `docs/NO_PROBADO_FASE3.md` no se ha editado porque queda fuera del alcance de escritura de F0b; lo actualiza el DG.

## H-17 tras la revisión RV-04 (un deshacer por acción)

La primera versión de esta reproducción aplicaba `doc.undo()` en bucle hasta vaciar la pila, así que no medía un deshacer. La reproducción corregida (`/tmp/vdo_qa/run-20261228/REV_F0F1/h17/h17_una_accion.py`, copia en `F0b/h17_reproduccion.py`) hace una acción del usuario, cuenta las entradas creadas (`doc.UndoCount`, `doc.UndoNames`) y aplica **un** `doc.undo()`.

- **Subdividir (3 partes, eje X):** pulsar la pestaña "Subdividir" ya escribe una subdivisión por defecto (eje Y, 2 partes) con su entrada "Editar vano COCO" (`ui/inspector_pagina_vano.py:195-207`: `_on_dock_clicked` emite el habitante con la configuración por defecto). "Aplicar Subdivisión" añade otra entrada. Un `doc.undo()` deja 2 hojas en eje Y (`(x1, y1.1)`, `(x1, y1.2)`): no es el original (1 hoja) ni el estado elegido. Un segundo `doc.undo()` restaura el original. **Veredicto: CONFIRMADA, DF-07, severidad B, origen GUI** (incumple DP-09).
- **Quitar (Restaurar Vacío):** 1 entrada; un `doc.undo()` restaura el estado previo. **REFUTADA** para ese caso.
- Resultado idéntico en la copia de HEAD `30918f4` y en el árbol de trabajo (`REV_F0F1/h17/head_pasos.txt`, `worktree_pasos.txt`).
- La prueba `test_h17_quitar_vano_se_deshace_con_una_entrada` solo cubre "quitar" y está en verde. No hay prueba de regresión para DF-07 en este documento: la corrección es del subdirector de GUI (§0.12.5).

## Limitaciones

- Ctrl+Z no se pulsa en `freecadcmd`. La prueba usa `doc.undo()`, que es el método que ejecuta Std_Undo. Falta confirmar el atajo en una GUI viva.
- La regla "un deshacer por acción" se mide con `doc.undo()` sobre la pila de transacciones; no se ha comprobado con el pulsado físico de Ctrl+Z ni con el orden de pestañas en una GUI viva.
- La coexistencia del panel y del Inspector (H-02) se confirma en código, no en una sesión gráfica.

## Caracterización

`tests/test_qa_f0b_caracterizacion.py`: tres casos. `test_h01...df01` y `test_h02...df02` (DF-01, DF-02) y `test_h17_quitar_vano_se_deshace_con_una_entrada` (solo el caso quitar).

- Los decoradores `expectedFailure` de DF-01 y DF-02 se retiraron en la ronda GUI, con las aserciones intactas. Prueba antes/después (RV-12): sobre HEAD sin decorador las dos fallan con su mensaje DF (`/tmp/vdo_qa/run-20261228/REV_F0F1/f0b/antes_HEAD_freecad.txt`); en el árbol de trabajo las tres pasan, en modo puro y FreeCAD (`REV_F0F1/f0b/caract_puro.txt`, `caract_freecad.txt`). Los cambios de DF-01/DF-02 no están en commit.
- En modo puro el módulo `FreeCAD.so` es importable con `/usr/bin/python3` (tras `fijar_paquete_freecad`), así que las tres pruebas también corren en modo puro en este equipo.
- Corrección RV-07: `list(...)[0]` sustituido por `next(iter(...))` (RUF015); sin cambios de aserciones ni nombres. `ruff check` sobre el archivo: sin avisos.
- Pendiente: el docstring del módulo afirma que H-17 "funciona en la rama actual" para subdividir; con DF-07 eso no es cierto para subdividir. No se ha editado aquí.
