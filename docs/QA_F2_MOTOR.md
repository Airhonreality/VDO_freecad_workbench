# QA F2 (motor): confirmación de H-03, H-09, H-10, H-12, H-13 y H-14

Fecha: 2026-12-28 · Rama: qa/er01-2026-12-27 · Sin cambios de producto (solo lectura de `core/`, `cad/` y `ui/`). Sin commits.

Ejecución: `freecadcmd` vía `/tmp/vdo_qa/run-20261228/F2M/run_f2m.sh <script>`, que fija HOME y XDG temporales dentro de `/tmp/vdo_qa/run-20261228/F2M/home.*` y `QT_QPA_PLATFORM=offscreen`. Sin ventanas. Scripts en `/tmp/vdo_qa/run-20261228/F2M/`, no en el repo.

## Resultados

| ID | Estado | Comando | Métrica reproducible | Límite |
|---|---|---|---|---|
| H-03 | NO_REPRODUCIDA (motor) | `run_f2m.sh h03_motor.py` | N = 1…6 cajones en una celda: geometría válida y cabe en la cavidad en todos los casos (6 sólidos por cajón). `core/` y `cad/` no fijan cantidad máxima. | Solo motor. El límite de la página Vano es GUI: ver F2-GUI. |
| H-09 | CONFIRMADA → **DF-09** (B) | `run_f2m.sh h09_cajon_dos_rutas.py` | Mismo cajón por dos rutas: 12 piezas en la lista (6 + 6), sin aviso de duplicado. Lateral 550×120 frente a 550×90; piso 550×503 frente a 550×515; fachada 545×221 frente a 557×218. | La ruta B replica los valores de `ui/coco_unified_task.py:292-297`; no ejecuta el panel. |
| H-10 | REFUTADA | `run_f2m.sh h10_zocalo.py` | Estrategia zócalo del chasis sin objeto zócalo: 0 piezas de zócalo. Objeto zócalo: 4 piezas (`Zocalo_Frente`, `Zocalo_Lat_Der`, `Zocalo_Lat_Izq`, `Zocalo_Trasero`), cada una ×1. | Sin GUI. Observación para F2-GUI: el COCO no tiene `AltoZocalo` ni `DistanciaFrente`, así que la altura del chasis no llega al motor (`ui/coco_unified_construccion.py:203-205`, `hasattr(self.obj, "AltoZocalo")`; cita corregida en la revisión D, RD-25). No es DF sin reproducción GUI. |
| H-12 | REFUTADA (L2) | `run_f2m.sh h12_lista_vacia.py` | Documento vacío: 0 piezas en `todo` y en `grupo`; 0 piezas con un `Part::Box` ajeno. CSV con lista vacía: 3 filas (cabecera, TOTAL), `ok=True`. | `seleccion` lanza `AttributeError` solo porque `freecadcmd` no tiene `FreeCADGui.Selection`; no es fallo de producto. El estado vacío de la GUI queda para F2-GUI. La guarda QA-D20 (`ui/cutting_list_preview.py`) está en HEAD (22faf5e). |
| H-13 | REFUTADA (L2 + C5) | `run_f2m.sh h13_lista_tv.py` | Centro de TV de §8.1 por API: 31 piezas, 31 nombres distintos, 0 repetidas. Laterales de cajón 6/6, fondos 3/3, frentes 3/3, zócalo 4/4. CSV frente a lista: faltan 0, sobran 0; suma de cantidades 31 = 31. | Escena construida con `cad/` y `core/` replicando la colocación del panel (no la ruta GUI). Colateral: ciclo `Hijos`/`ParentCOCO` → **DF-10**. |
| H-14 | REFUTADA en motor (flujo normal); la parte de GUI está CONFIRMADA en docs/QA_F2_GUI.md; estado combinado PENDIENTE (DG-18) | `run_f2m.sh h14_optimizador.py` | CSV actual: 31 unidades = 31 de la lista; faltan 0, sobran 0. `optimize`: 31 colocadas + 0 no colocadas. | Sin GUI. Observación: un CSV antiguo (30 unidades) se acepta sin aviso; la fuente del optimizador es la ruta del CSV (Interpretación, no DF). |

Artefactos: `/tmp/vdo_qa/run-20261228/F2M/<ID>.json` (uno por hipótesis) y `<ID>_pasos.txt`.

## Defectos registrados

- **DF-09** (B, H-09): el mismo cajón creado como objeto propio y como inserto sale con piezas distintas (AltoCaja 120 frente a 90, ProfLibre 560 frente a 580), y la lista suma ambas sin aviso. Origen propuesto: GUI (`ui/coco_unified_task.py:292-297`) y Motor (`cad/lista_corte.py:134-148`, sin comprobación de duplicados).
- **DF-10** (B, colateral de H-13): `COCO.Hijos` y `ParentCOCO` forman un ciclo. FreeCAD escribe "The graph must be a DAG" en cada recompute y los hijos quedan en `Touched` (4 objetos en la escena de referencia; control sin `Hijos`: 0). La pose se propaga bien y la lista es correcta. Origen propuesto: Motor (`cad/coco.py:170-171`, `cad/cajon.py:333`, `cad/puerta.py:377`).

DF-08 ya existía en el registro (GUI_R3, pestañas que escriben al pulsarlas); los nuevos empiezan en DF-09.

## Hipótesis no confirmadas o que pasan a F2-GUI

- **H-03 (GUI):** la página Vano limita el spin a 1–4 en HEAD (`ui/inspector_pagina_vano.py:142`, `setRange(1, 4)`). En el árbol de trabajo está en `:158` con `setRange(1, 6)`. El panel de Divisiones admite 1–6 (`ui/coco_construccion_widgets.py:253`). Reproducir en pantalla: F2-GUI.
- **H-12 (GUI):** comprobar el mensaje visible del estado vacío y que "Aceptar" queda deshabilitado (`tests/test_lista_corte_vacia.py` existe y no se ha ejecutado aquí).
- **H-14 (GUI):** el diálogo modal del optimizador (`ui/optimizer_dialog.py:152-186`). Su ruta por defecto es `~/Desktop/vdo_cutting_list.csv` (`:56-57`), y la de exportación es `~/vdo_cutting_list.csv` (`ui/cutting_list_preview.py:193`). Si no coinciden, el diálogo puede abrir otro CSV.
- **H-10 (GUI):** la altura de zócalo del chasis no llega al motor (ver tabla).

## Límites generales

- Solo `freecadcmd` sin GUI: `FreeCADGui.Selection` no existe, `ViewObject` es nulo y no hay pantalla.
- La escena de referencia usa `cad/` y `core/` replicando la colocación del panel. La ruta real del panel (`CocoUnifiedTaskPanel`) no se ejecuta aquí.
- Las dimensiones de la escena de referencia (1800 × 720 × 580, espesor 18) son de prueba. §8.1 no las fija.
