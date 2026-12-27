# Porte: lista de corte y optimizador de corte (item 8a)

Estado: porte de lógica completado en la rama `feat/porte-lista-corte-optimizador`.
Pendiente de GUI (ver al final).

## Origen

- Línea de origen: `carpinteria-parametrica`, cabecera `1f4ccd1`.
- Código de `VDO/cam/` y `VDO/shared/vdo_shared_optimizer_preview.py`: último cambio en `c55a57a`.
- Las dos líneas no tienen ancestro común; el porte es por contenido, no por `cherry-pick`.

## Hallazgo previo

Minimalismo ya contenía el optimizador y la lista de corte, portados en una fase
anterior (`core/optimizer_core.py`, `core/optimizer_lista_corte.py`,
`core/optimizer_core_resumen.py`, `cad/lista_corte.py`, `ui/cutting_list_*`,
`ui/optimizer_*`, `tools/vdo_optimizador_cli.py`). Todas las funciones de UI de
carpintería tienen equivalente con el mismo nombre. Por eso el trabajo de este
porte es cerrar las diferencias de comportamiento, no copiar archivos.

## Qué se portó o corrigió

| Cambio | Dónde | Motivo |
|---|---|---|
| Corrección de rotación en los placements (ya en la base, commit `2744082` de QA) | `core/optimizer_core.py`, `_placements_tablero` | Una pieza rotada se guardaba con sus medidas sin girar. En un tablero 100x60 la pieza 50x100 marcada como rotada acababa en y=100, fuera del tablero. La base usa `pl["w"]`/`pl["h"]`. Este porte no añade código propio para ello; la prueba `TestRotacionRegresion` de `tests/test_lista_corte_optimizador.py` cubre el mismo caso desde la lista de corte. |
| Reglas puras de extracción | `core/optimizer_lista_corte.py`: `paneles_desde_json`, `contenedor_materializado`, `grupo_de_entradas` | Testeables sin FreeCAD. El JSON inválido ya no se trata como lista vacía en silencio: lanza `ValueError`. |
| Recorrido único con deduplicación | `cad/lista_corte.py`: `_piezas_de_objeto` | Sustituye las ramas `todo`, `seleccion` y `grupo`. Un contenedor con hijos panel aporta sus hijos y descarta su JSON, en los tres modos (en carpintería solo en "todo"). Se deduplica por nombre de objeto. |
| Grupo de fabricación heredado del padre | `cad/lista_corte.py`: `_grupo_desde_padre` | Como en carpintería: el hijo toma `grupo` y `operacion` de la entrada de su contenedor. |

El mismo fallo de rotación existe en `VDO/cam/vdo_cam_optimizer_engine.py` de
carpintería (líneas 344-348). Esa rama no se ha tocado; queda como pendiente de
portar la corrección hacia atrás si se mantiene.

## Qué no se portó y por qué

- **Encastre D2 (`VDO_Encastre_mm`) y mecanizados de ranura (`VDO_Mecanizados_JSON`).**
  Dependen de una ranura de encastre en el COCO que minimalismo no modela. Ningún
  objeto de minimalismo produce esos campos. Portarlos sería código muerto. Pendiente
  si se añade la ranura al modelo.
- **Preview DXF y presets de carpintería.** Ya estaban en minimalismo, o no se han
  verificado (la exportación DXF no está comprobada en este porte).

## Decisiones

- **Canteado.** `descontar_cantos` se mantiene en `False` por defecto (flujo proveedor).
  El ADR (sección 3, canteado propio frente a proveedor) pide el flujo de taller con
  cotas netas. Se conserva el valor por defecto actual de minimalismo y se deja el
  canteado propio disponible en la CLI. La UI no lo expone, igual que en carpintería.
- **Un tablero por grupo (material, espesor).** Las piezas de 18 mm y de 6 mm no
  comparten tablero, como ya hace minimalismo.
- **Mueble de referencia.** COCO_4C 600 x 720 x 580, espesor 18 mm, una división
  vertical. Cálculo a mano en la cabecera de `tests/test_lista_corte_optimizador.py`.
  Contrastado con el COCO real en `tests/test_lista_corte_coco_ejemplo.py`.

## Verificación

- Pruebas puras: `tests/test_lista_corte_optimizador.py`, 14 pruebas, todas OK.
- Pruebas con FreeCAD: `tests/test_lista_corte_coco_ejemplo.py`, 3 pruebas, todas OK.
- Suite completa en FreeCAD headless: pendiente de re-ejecutar tras el rebase
  sobre `minimalismo/ui-diseno` (la cifra anterior era de antes del rebase).
- Mutaciones: con el motor de rotación anterior fallan 2 pruebas; con el
  `cad/lista_corte.py` anterior, la prueba de materialización da `7 != 1`.

Nota sobre el runner: `tools/run_tests.py` en modo Python puro falla con
`NameError: unittest` (anterior a este porte). Por eso la verificación se hace en
FreeCAD headless o con `python3 -m unittest`.

## Pendiente de GUI (QA)

- Abrir la lista de corte y el optimizador con un COCO real. Comprobar que las
  piezas rotadas se dibujan con sus medidas giradas en el preview.
- Comprobar el menú de lista de corte en los modos TODO, SELECCIÓN y GRUPO.
- Decidir si la UI expone el canteado propio (`descontar_cantos`).
