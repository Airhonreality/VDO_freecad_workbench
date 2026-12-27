# Revisión visual preparada (fase 4, capturas V1)

**Pendiente de revisión humana (V4). No aprobado.**

Este documento prepara la revisión de `docs/REVISION_VISUAL.md`. Contiene capturas V1 (offscreen, sin pantalla) y observaciones descriptivas. No aprueba ningún panel. Las columnas de aprobación quedan en blanco hasta que el usuario revise cada panel.

**Código capturado:** commit `9d3ef0d` (`minimalismo-ui`), fecha de captura `2026-12-27`.
**Capturas:** `/tmp/vdo_plan/fase4/v1/` (fuera del repo; no son golden).
**Observaciones detalladas:** `/tmp/vdo_plan/fase4/v1/observaciones.md`.

---

## Comando

```
env -i HOME=/tmp/vdo_plan/fase4/home XDG_CONFIG_HOME=/tmp/vdo_plan/fase4/home/.config \
  XDG_DATA_HOME=/tmp/vdo_plan/fase4/home/.local/share XDG_CACHE_HOME=/tmp/vdo_plan/fase4/home/.cache \
  PATH=/usr/local/bin:/usr/bin:/bin QT_QPA_PLATFORM=offscreen \
  VDO_REPO=/tmp/vdo_plan/wt/f4 VDO_V1_OUT=/tmp/vdo_plan/fase4/v1 \
  timeout 300 freecadcmd /tmp/vdo_plan/fase4/scripts/capturar_v1.py
```

El script fija `freecad.vdo` a `VDO_REPO` y lo comprueba al inicio (log: `FIJADO freecad.vdo -> /tmp/vdo_plan/wt/f4/freecad/vdo/__init__.py`). Log: `/tmp/vdo_plan/fase4/v1_run.log`.

---

## Lista de paneles y capturas

| # | Panel (`docs/REVISION_VISUAL.md`) | Capturas | Estado de captura | Aprobado por | Fecha de aprobación |
|---|---|---|---|---|---|
| 1 | Nesting - pestaña "Tablero" | `01_nesting_tablero.png` | OK (el diálogo no tiene pestañas; ver nota) | | |
| 2 | Nesting - "Algoritmo de Optimización" | `02_nesting_algoritmo.png` | OK (idéntica a la 1; ver nota) | | |
| 3 | Box - panel de medidas | `03_box_panel_medidas.png` | OK | | |
| 4 | Inspector cabecera - micro-header | `04_inspector_cabecera_microheader.png` | OK (374x30 px, poca resolución) | | |
| 5 | Inspector vano - panel de subdivisión | `05_inspector_vano_subdivision.png` | OK | | |
| 6 | Coco - visor 2D | `06_coco_preview2d.png` | OK | | |
| 7 | Coco - editor de divisiones | `07_coco_editor_divisiones.png`, `07b_coco_task_completo.png` | OK | | |
| 8 | Task panels restantes | `08a_cajon_task.png`, `08b_puerta_task.png`, `08c_zocalo_task.png`, `08d_chassis.png`, `08e_optimizador.png`, `08g_inspector_universal.png` | OK, excepto lista de corte (08f) | | |
| 8f | Lista de corte (dentro de panel 8) | ninguna | NO CAPTURADO: falla sin piezas reales (`'NoneType' object has no attribute 'ShapeColor'`) | | |

**Totales:** 8 paneles de la lista; 14 capturas generadas (`01`, `02`, `03`, `04`, `05`, `06`, `07`, `07b`, `08a`, `08b`, `08c`, `08d`, `08e`, `08g`); 1 captura no generada: 8f (lista de corte), por fallo sin piezas reales (`'NoneType' object has no attribute 'ShapeColor'`).

**Nota sobre 1 y 2:** el diálogo de Nesting muestra los tres grupos en una sola página. La captura 02 es idéntica a la 01 y no aporta un panel distinto.

**Nota sobre 7:** la captura `07_coco_editor_divisiones.png` es el editor aislado; `07b` es el task panel completo del COCO, que contiene el editor.

---

## Observaciones V1 (descriptivas, no aprobatorias)

Estas observaciones describen lo visible en cada captura. Son un punto de partida para V4, no un veredicto.

- **1-2 Nesting:** títulos de grupo cortados por el borde derecho ("Modo de Selecci...", "Configuración de Tabler...", "Algoritmo de Optimizaci..."). Formato de decimales distinto entre campos ("2440" frente a "15.00").
- **3 Box:** botones laterales con texto cortado ("70mm mm (ra") y sufijo duplicado ("70mm mm").
- **4 Micro-header:** el primer dígito del campo W está en el borde; a esta resolución no se puede leer con seguridad.
- **5 Vano / subdivisión:** etiquetas en gris oscuro sobre fondo oscuro (legibilidad baja en la captura); hueco horizontal grande entre etiqueta y campo.
- **6 Visor 2D:** el rectángulo interior discontinuo sobrepasa el marco exterior por abajo.
- **7 Editor de divisiones:** columna "Y libre" cortada en el borde del árbol; vista previa muy pequeña.
- **7b COCO completo:** espesor con formato distinto ("18 mm" frente a "720.0 mm"); grupos con mucho espacio vertical.
- **8a Cajón:** unidad duplicada en etiqueta y valor ("Grosor caja (mm): 16 mm").
- **8c Zócalo:** "Tiene trasera" aparece dos veces (etiqueta de fila y texto de la casilla).
- **8d Chassis:** dos decimales en "Altura zócalo" y "Separación", sin decimales en otros campos.
- **8e Optimizador:** "Kerf sierra" y "Margen" con dos decimales; "Ancho" y "Alto" sin decimales.
- **8g Inspector universal:** página de chasis cortada a la derecha con barra de desplazamiento; "Arquetipos:" cortado.

Sin campos vacíos ni solapamientos graves visibles en las capturas, salvo los indicados.

---

## Pendiente (no cubierto por V1)

- **V2 (Xvfb):** Xvfb ya estaba instalado desde 2026-12-24 (comprobado por el revisor). No se usó para V1 y no se considera V2 aprobado. V2 sigue siendo decisión del usuario.
- **V3 (control de pantalla):** no ejecutado.
- **V4 (revisión humana):** pendiente del usuario, panel por panel. Ningún panel está aprobado.
- **Golden de capturas:** no creado. Requiere aprobación del usuario por panel (`tests/golden/ui/`).
- **Captura 8f:** pendiente de una lista de corte con piezas reales.
