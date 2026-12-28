# Umbrales preregistrados de QA (plan ER-01 / GUI)

**Fecha de registro:** 2026-12-28 (F0). **Responsable:** Director General.
**Regla:** los valores marcados [a medir] se fijan con la línea base de F3 y se registran aquí con fecha
antes de cualquier rediseño (F4). Después no se cambian; un cambio exige decisión registrada en
`docs/QA_DECISIONES_DG.md` con su motivo (§0.5, §0.9).

| ID | Umbral | Valor | Origen | Estado |
|---|---|---|---|---|
| DP-01 | Fallos de usuario con mensaje visible | 100 % | [heurística] | Fijado |
| DP-02 | Acciones de la ruta alcanzables por teclado con atajo visible | 100 % | [heurística] | Fijado (AT-SPI bloqueado: ver §Sustitutos) |
| DP-03 | Campos con unidad repetida | 0 | [heurística] | Fijado |
| DP-04 | Formatos numéricos por magnitud | 1 por magnitud | [heurística] | Fijado |
| DP-05 | Recortes de texto a 320, 360 y 560 px | 0 | [manifiesto] Pilar 6 | Fijado |
| DP-06 | Contraste texto ≥ 4,5:1; componentes y bordes ≥ 3:1 | 4,5 / 3,0 | [norma] WCAG 1.4.3, 1.4.11; D-J | Fijado |
| DP-07 | Términos prohibidos visibles | 0 | [manifiesto] Pilar 5 | Fijado |
| DP-08 | Decisiones por bloque de formulario | ≤ 5 con título | [heurística] | Fijado |
| DP-09 | Ediciones con deshacer | 100 % | [manifiesto] Pilar 4 | Fijado |
| DP-10 | Conmutadores con estado `:checked` | 100 % | [manifiesto] Pilares 2 y 4 | Fijado |
| DP-11 | Controles deshabilitados con motivo | 100 % | [heurística] | Fijado |
| DP-12 | Separación etiqueta-campo | ≤ [a medir] px | [a medir] | **[a medir] F3** |
| DP-13 | Respuesta de la vista previa | ≤ [a medir] ms | Nielsen 0,1 s sin verificar | **[a medir] F3** |
| P-03 | Separación etiqueta-campo constante | ≤ [a medir] px | DP-12 | **[a medir] F3** |
| P-05 | Objetivo interactivo | ≥ 24 × 24 px | WCAG 2.5.8 (versión a verificar) | Fijado |
| P-06 | Área vacía de un grupo | ≤ [a medir] % | DP-12 | **[a medir] F3** |
| P-07 | Ancho de campos numéricos del grupo | ± [a medir] px | [heurística] | **[a medir] F3** |
| P-04 | Separaciones múltiplos de 2 px; ≤ 3 valores distintos por panel | fijado | [heurística]; MJ-08 | Fijado |
| P-08 | Nada de la vista 2D fuera del marco; etiquetas legibles a tamaño mínimo | fuera del marco: 0 px; tamaño mínimo de etiqueta | MJ-11 | **[a medir] F3** (tamaño mínimo) |
| H-03 | Cajones por celda admitidos | 3 a 5 | Esperado de H-03 | Fijado |
| G-01 | Diagonales iguales de cajón o caja ("cuadrado") | < 1 mm por cara | Propuesta §0.12.6 | **Propuesto; [a medir] en F3** |
| ER-01a | Ancho total del conjunto | 6000 mm | Confirmado por el usuario | Fijado |
| ER-01b | Profundidad | 580 mm | Supuesto registrado (D-V) | Fijado como supuesto |
| ER-01c | Zócalo / espesor de tablero | ≈ 100 mm / 18 mm | Supuesto registrado (§8.5) | Fijado como supuesto |

## Anchos de prueba
320 px (mínimo del Inspector, DP-05 y P-01), 360 px (dock estrecho) y 560 px (dock ancho). El detector
`tests/test_ui_recorte_texto.py` cubría solo 360 y 560 px en la línea base de F1; el caso de 320 px lo añade
DF-06 (ronda GUI 2), que es la prueba que lo exige.

## Sustitutos documentados (§0.6, §0.14)
- **AT-SPI / pyatspi:** no aprobado (`sudo` requiere grupo D) y no instalado. DP-02 y U-05 se miden con
  pytest-qt (foco y `setShortcut`/`QShortcut` por código). Registrado como limitación en el informe.
- **pytest-qt, hypothesis, scikit-image, ruff, mypy:** se instalan en `/tmp/vdo_qa/venv` (grupo C). Si
  alguno falla, se usa el sustituto de §0.14 (ver `docs/QA_DECISIONES_DG.md`).
