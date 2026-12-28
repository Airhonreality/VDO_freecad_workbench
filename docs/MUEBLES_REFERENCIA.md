# Muebles de referencia: cálculo manual previo (F3-2)

Propósito: tres muebles de extremo a extremo (criterio de salida del plan, sección 6). El valor
esperado de cada pieza se calcula a mano aquí, antes de ejecutar el código. La prueba
`tests/test_muebles_referencia.py` construye cada mueble por la vía del proyecto y compara con
estas cifras. Si no coinciden, el valor esperado no se modifica: la discrepancia se registra en
la sección "Resultado del código".

Unidades: mm. Tolerancia de comparación: 0,01 mm. Justificación: las cifras de este documento son
enteros o décimas exactas (p. ej. 72,5); 0,01 mm es la resolución de cota de taller, y cubre el
error de coma flotante de FreeCAD (del orden de 1e-9 mm) con margen amplio.

## 1. Cifras de partida

Todas salen de código del proyecto (no son supuestos nuevos), salvo donde se indica "decisión".

| Dato | Valor | Origen |
|---|---|---|
| Espesor del tablero (`Espesor`) | 18 | `datos/manifest.json`, `espesor_default` |
| Calibre del fondo (`CalibreFondo`) | 6 | `core/defaults.py`, `FONDO_CALIBRE` |
| Profundidad de ranura del fondo | 3 | `core/defaults.py`, `FONDO_PROFUNDIDAD_RANURA` |
| Tapa / base | externo / interno | `core/defaults.py` |
| Tiene fondo | sí | `core/defaults.py`, `FONDO_HABILITADO` |
| COCO: alto x ancho | 720 x 600 | decisión (valores por defecto) |
| COCO: fondo mueble A y C | 580 | decisión (valor por defecto) |
| COCO: fondo mueble B | 320 | decisión (mueble alto) |
| Cavidad interior (ancho x alto) | 564 x 684 | 600 - 2·18 ; 720 - 2·18 |
| Separador entre filas de celdas | 18 | espesor del tablero |
| Cajón: marca | Blum Tandem (oculta) | `UI _asignar_propiedades_cajon` |
| Cajón: delta de ancho | 49 | catálogo `hardware_catalog.json`, BLUM-TANDEM |
| Cajón: guías comerciales | 300…550 (catálogo) | catálogo `BLUM-TANDEM` |
| Cajón: alto de caja (`AltoCaja`) | 90 = 18·5 | `UI _asignar_propiedades_cajon` |
| Cajón: grosor caja / fondo / fachada | 16 / 6 / 18 | `UI` y `make_cajon` |
| Cajón: eje ranura piso / penetración | 11,5 / 10 | `manifest.json`, `parametros_cajon` |
| Cajón: holguras fachada (lat / sup / inf) | 2 / 2 / 2 | `manifest.json`, `parametros_cajon` |
| Cajón: montaje trasera | entre laterales | `UI` |
| Cajón: montaje fachada | Parche | `make_cajon` por defecto |
| Cajón: apertura | tirador (altura sin descuento) | `UI` |
| Puerta: montaje | Parche, solape nominal 16 | `core/facade_contract.py` |
| Puerta: holgura perimetral | 2 (total, en cada dimensión) | `core/facade_contract.py`, `HOLGURA_PERIMETRAL_DEFAULT` |
| Zócalo: solape/ancho de tira | 18 (= espesor) | decisión (valor típico de tablero) |

Fórmula de la puerta (Parche), `calcular_fachada_base`:
- ancho de hoja = W_hueco + 2·16 - 2 = W_hueco + 30
- alto de hoja = H_hueco + 2·16 - 2 = H_hueco + 30
- sobresale 15 mm por lado respecto al hueco (16 de solape - 1 de holgura por lado).

Fórmula del cajón (`core/cajon_calculo_bloques.py`):
- ancho exterior de caja = LI - delta, con LI = ancho de la celda
- guía LG = mayor comercial ≤ ProfLibre
- entre laterales: contrafrente = ancho_ext - 2·16; piso = ancho_contra + 2·10 de largo (y LG de fondo)
- alto de contrafrente = alto_caja - (eje_ranura + grosor_fondo)
- fachada: ancho = ancho_ext + 2·16 - 2 ; alto = alto_frente - 2 - 2

Fórmula de la caja del COCO (`cad/coco_carcasa.py`, `cad/coco_propiedades.py`):
- laterales: largo = fondo, ancho = alto - espesor (tapa externo), espesor 18
- base interna: largo = ancho - 2·18, ancho = fondo
- tapa externa: largo = ancho, ancho = fondo
- fondo delgado (calibre ≤ 8): largo = (ancho - 2·18) + 2·3 ; ancho = (alto - 2·18) + 2·3 ; espesor 6

Lista de corte (`cad/lista_corte.py`, `extraer_piezas_del_documento("todo")`): solo entran los
objetos con `VDO_Tipo` "panel" (piezas de `crear_pieza`) y "contenedor" (COCO, cajón, zócalo),
usando su `VDO_Paneles_JSON`. La puerta (`PuertaFeature`, QA-D14) define `VDO_Tipo` "contenedor"
y `VDO_Paneles_JSON` con una pieza, la hoja (`<Label>_Hoja`, largo = ancho de la fachada, ancho =
alto de la hoja, espesor 18, las mismas dimensiones que la caja que se construye). Solo para
batiente; la corrediza todavía no genera piezas. Material y cantos de la hoja (QA-D14, decisión del
usuario): material `melamina_standar`, el mismo que el cuerpo del COCO y el cajón; cantos `FX` en
norte, sur, este y oeste (convención de la puerta para tirador, `cantos_por_sistema_apertura`). La
prueba `tests/test_puerta_geometria.py` fija material, cantos y la fila del CSV de la hoja.

## 2. Mueble A: base de 600 con cajón y puerta

Composición:
- COCO 600 x 720 x 18, fondo 580, sin divisiones.
- Una columna, dos filas. Fila superior fija de 150 (cajón). Fila inferior libre (puerta).
- Cajón en la celda superior (LI = 564, ProfLibre = 580, AltoFrente = 150).
- Puerta en la celda inferior (W = 564, H = la de la celda).

### 2.1 Celdas

- Altura libre de la cavidad: 684. Separadores: 1 · 18 = 18.
- Disponible para filas: 684 - 18 = 666.
- Fila superior: fija en 150.
- Fila inferior: libre = 666 - 150 = 516.
- Comprobación: 150 + 18 + 516 = 684 ✓.

### 2.2 Piezas del COCO (lista de corte)

| Pieza | Largo | Ancho | Espesor | Cálculo |
|---|---|---|---|---|
| Lateral izquierdo | 580 | 702 | 18 | fondo 580; alto 720 - 18 = 702 |
| Lateral derecho | 580 | 702 | 18 | igual |
| Base | 564 | 580 | 18 | 600 - 2·18 = 564; fondo 580 |
| Techo | 600 | 580 | 18 | tapa externa: ancho 600 |
| Fondo (trasero) | 570 | 690 | 6 | (564 + 6) ; (684 + 6) |

### 2.3 Piezas del cajón

LI = 564 ; delta = 49 ; ancho_ext = 564 - 49 = 515.
ProfLibre = 580 ; LG = mayor comercial ≤ 580 = 550.
AltoCaja = 90 ; AltoFrente = 150.

| Pieza | Largo | Ancho | Espesor | Cálculo |
|---|---|---|---|---|
| Lateral izquierdo | 550 | 90 | 16 | LG ; AltoCaja |
| Lateral derecho | 550 | 90 | 16 | igual |
| Contrafrente | 483 | 72,5 | 16 | ancho_ext - 2·16 = 483 ; 90 - (11,5 + 6) = 72,5 |
| Frente interior | 483 | 72,5 | 16 | igual que contrafrente |
| Piso | 550 | 503 | 6 | largo = LG = 550 ; ancho = 483 + 2·10 = 503 |
| Fachada | 545 | 146 | 18 | ancho = 515 + 32 - 2 = 545 ; alto = 150 - 2 - 2 = 146 ; tirador sin descuento |

### 2.4 Puerta (hoja, fila inferior)

- Hueco W = 564 ; H = 516.
- Hoja: ancho = 564 + 30 = 594 ; alto = 516 + 30 = 546 ; espesor 18.

### 2.5 Holguras y posiciones (coordenadas del COCO, origen en la esquina exterior inferior-izquierda)

Cavidad: x0 = 18, z0 = 18.

Cajón:
- Caja: x = 18 + delta/2 = 18 + 24,5 = 42,5 ; z = 18 + 0 = 18 (fila superior en la base de la cavidad).
- Holgura lateral de la caja: 24,5 a cada lado (49 / 2).
- Fachada, x: centrada sobre el hueco: x = 18 + (564 - 545)/2 = 27,5 a 572,5 (holgura de 9,5 mm por lado).
  Caja-fachada: la caja (x 42,5 a 557,5) queda dentro de la fachada (27,5 a 572,5) con 15 mm por lado de solape.
- Fachada, z: fila superior de z 18 a 168 (150 de alto). Holgura inferior 2 y superior 2 → fachada de z = 20 a z = 166 (146 de alto).

Puerta:
- Hueco: x 18 a 582 ; z de la fila inferior: 18 + 150 + 18 = 186 a 186 + 516 = 702.
- Hoja: x = 18 - 15 = 3 a 597 ; z = 186 - 15 = 171 a 717. Sobresale 15 mm por lado.

## 3. Mueble B: alto con puerta y estantes

Composición:
- COCO 600 x 720 x 18, fondo 320, sin divisiones (mueble alto, profundidad reducida: decisión).
- Una celda completa (564 x 684) con puerta.
- Dos estantes independientes (paneles `crear_pieza`, horizontales): 564 x 300 x 18.
  - Largo 564 = ancho interior de la cavidad (600 - 2·18).
  - Ancho 300 = profundidad del estante (decisión). Comprobación: 300 ≤ 320 - 6 (fondo) - 3 (ranura) = 311 ✓.

### 3.1 Piezas del COCO (lista de corte)

| Pieza | Largo | Ancho | Espesor | Cálculo |
|---|---|---|---|---|
| Lateral izquierdo | 320 | 702 | 18 | fondo 320 ; 720 - 18 |
| Lateral derecho | 320 | 702 | 18 | igual |
| Base | 564 | 320 | 18 | 600 - 36 ; fondo 320 |
| Techo | 600 | 320 | 18 | tapa externa |
| Fondo | 570 | 690 | 6 | (564 + 6) ; (684 + 6) |

### 3.2 Estantes (paneles)

| Pieza | Largo | Ancho | Espesor |
|---|---|---|---|
| Estante 01 | 564 | 300 | 18 |
| Estante 02 | 564 | 300 | 18 |

### 3.3 Puerta

- Hueco 564 x 684 → hoja 594 x 714 x 18 (684 + 30 = 714).
- Posición de la hoja: x = 18 - 15 = 3 ; z = 18 - 15 = 3.

## 4. Mueble C: base de 600 con zócalo

Composición:
- COCO 600 x 720 x 18, fondo 580, sin divisiones, sin cajón ni puerta (solo carcasa).
- Zócalo independiente: ancho 600, fondo 580, alto 100, espesor 18.
- Parámetros del zócalo (decisión): distancia frontal 50, distancia a costados 0, distancia trasera 20, con trasera, sin amarres.

### 4.1 Piezas del COCO

Igual que A (sección 2.2): laterales 580 x 702 x 18 (x2), base 564 x 580 x 18, techo 600 x 580 x 18, fondo 570 x 690 x 6.

### 4.2 Piezas del zócalo

Validación (`_validar_distancias`): 50 + 18 = 68 ≤ 580 ✓ ; 0 + 18 ≤ 300 ✓ ; 20 + 18 = 38 ≤ 580 ✓ ; 50 + 36 = 86 < 580 - 20 = 560 ✓.

Tiras perimetrales (`generar_tiras_perimetrales`, encuentro `vertical_domina`):
- Caja interior: x0 = 0 (distancia izq.), x1 = 600 (distancia der. 0), y0 = 50 (frontal), y1 = 580 - 20 = 560 (trasera).
- Frente (punta a punta): x 0 a 600 ; el tope de esquina "vertical_domina" recorta 18 por cada lado (ancho izq./der. 18): x 18 a 582 → largo 564 ; y de 50 a 68 → ancho 18.
- Lateral izquierdo (marco interior): y de 50 a 560 → largo 510 ; x de 0 a 18 → ancho 18.
- Lateral derecho (marco interior): y de 50 a 560 → largo 510 ; x de 582 a 600.
- Trasera (marco interior en X): x 0 a 600 con tope 18 a cada lado → 18 a 582 → largo 564 ; y de 542 a 560 → ancho 18.

| Pieza | Largo | Ancho (alto del zócalo) | Espesor |
|---|---|---|---|
| Zocalo_Frente | 564 | 100 | 18 |
| Zocalo_Lat_Izq | 510 | 100 | 18 |
| Zocalo_Lat_Der | 510 | 100 | 18 |
| Zocalo_Trasero | 564 | 100 | 18 |

Posiciones (coordenadas del tablero, X = ancho, Y = fondo): frente (18, 50) ; lateral izq. (0, 50) ; lateral der. (582, 50) ; trasero (18, 542). La prueba no comprueba estas posiciones (se comprueban solo dimensiones).

## 5. Expectativa de lista de corte por mueble

Número de piezas de melamina del mueble (lista de corte + hoja de puerta):

| Mueble | Piezas en lista de corte (sin puerta) | Hoja de puerta | Total esperado |
|---|---|---|---|
| A | 5 COCO + 6 cajón = 11 | 1 | 12 |
| B | 5 COCO + 2 estantes = 7 | 1 | 8 |
| C | 5 COCO + 4 zócalo = 9 | 0 | 9 |

La hoja de puerta se cuenta como pieza física del mueble y, desde QA-D14, la lista de corte la
exporta (ver sección 1). El total de la tabla coincide con la lista de corte en A (12) y B (8).
Material y cantos de la hoja: `melamina_standar` (como el cuerpo del COCO y el cajón) y `FX` en los
cuatro lados (tirador). Decisión del usuario, QA-D14.

## 6. Resultado del código

Ejecución: `freecadcmd` con freecad.vdo fijado a este worktree, HOME aislado (ver sección 7).
Cifras medidas antes de la corrección (HEAD 199879b): 8 pruebas, 5 OK, 3 FALLO.
Tras la corrección de D1 (f6147a2, código): 8 pruebas, 6 OK, 2 FALLO (D2). Los valores esperados de las
secciones 1 a 5 no se han modificado.

Estado actualizado (en la rama `fix/muebles-d1-d2`):
- D1: CORREGIDO en código (f6147a2). Oráculos que fijaban el valor anterior: pendientes de aprobación humana.
- D2: CORREGIDO (QA-D14): la hoja entra en la lista de corte. Material y cantos pendientes del usuario.

| Mueble | Comprobación | A mano | Código | Estado |
|---|---|---|---|---|
| A | Lista de corte COCO + cajón (11 piezas) | 11 piezas, dimensiones de la sección 2 | igual | OK |
| A | Hoja de puerta (594 x 546 x 18, origen x 3, z 171) | 594 x 546 x 18 | igual | OK |
| A | Caja del cajón: origen x 42,5, z 18 | 42,5 ; 18 | igual | OK |
| A | Fachada del cajón: z mínima relativa al fondo de la caja | 2,0 | 2,0 tras corrección (antes 0,0) | OK (D1 corregida, f6147a2) |
| A | Lista de corte incluye la hoja de puerta (12 piezas) | 12 | 12 | OK (D2 corregida, QA-D14) |
| B | Lista de corte COCO + estantes (7 piezas) | 7 piezas, sección 3 | igual | OK |
| B | Hoja de puerta (594 x 714 x 18, origen 3, 3) | 594 x 714 x 18 | igual | OK |
| B | Lista de corte incluye la hoja de puerta (8 piezas) | 8 | 8 | OK (D2 corregida, QA-D14) |
| C | Lista de corte COCO + zócalo (9 piezas) | 9 piezas, sección 4 | igual | OK |

### Discrepancia D1: fachada del cajón sin holgura inferior

- Esperado a mano: fachada de z 2 a 148 respecto al fondo de la caja (holgura inferior 2, sección 2.5).
- Medido (probe sobre `make_cajon`, 150 de frente): fachada z 0 a 146; laterales z 0 a 90.
- Causa (confirmada): `freecad/vdo/core/cajon_calculo_bloques.py`, `_posiciones`, fijaba
  `"fachada"["z"] = 0.0` (línea 238 antes del cambio). La holgura inferior reducía la altura
  (`_fachada_base`: 150 - 2 - 2 = 146) pero no desplazaba la fachada. Los demás sólidos (laterales,
  caja, piso) no dependen de esa posición; la fachada solo se mueve en z.
- Corrección (f6147a2, rama `fix/muebles-d1-d2`): `_posiciones` recibe `holg_inf` y fija
  `"z": holg_inf`; `core/cajon_calculo.py` lo pasa en la llamada. Resultado: fachada z 2 a 148. Prueba
  `test_a_cajon_posicion_y_fachada` en verde.
- Oráculos que fijan el valor anterior (z = 0), pendientes de aprobación humana (P-05; no se han
  reemplazado): `tests/fixtures/cajon_*.json` (8 snapshots) y `tests/golden/cajon_despiece.json` (3
  entradas). En todos los casos el único campo que cambia es `posiciones/fachada/z` (0 a 2). Parches
  preparados fuera del repo: `/tmp/vdo_plan/fase3/d1d2/oraculos_D1_pendiente_aprobacion.patch`
  (snapshots) y `/tmp/vdo_plan/fase3/d1d2/golden_D1_pendiente_aprobacion.patch` (golden).
- Estado: CORREGIDO en código; integración en `minimalismo-ui` pendiente de la aprobación de los
  oráculos. No está en el registro QA-* del plan.

### Discrepancia D2: la hoja de puerta no entra en la lista de corte

- Esperado a mano: la hoja es una pieza de melamina del mueble (sección 5): 12 piezas en A y 8 en B.
- Medido: 11 y 7. Probe: `PuertaFeature` no define `VDO_Tipo` ni `VDO_Paneles_JSON`
  (`hasattr` = False para ambos). `cad/lista_corte.py::_piezas_todo` solo recoge objetos con
  `VDO_Tipo` "panel" o "contenedor".
- Evidencia (no se corrige; ver estado):
  - `cad/puerta.py` (`PuertaFeature`) no tiene `VDO_Tipo`, `VDO_Paneles_JSON` ni `VDO_Material_Ref`.
    La lista de corte exige esas propiedades y toma el material de cada pieza de `material_ref`
    (`cad/lista_corte.py`, `_piezas_todo`).
  - `core/puerta_despiece.py` solo calcula las dimensiones de la hoja (`calcular_dimensiones_batiente`
    devuelve W, H, montaje, holgura y solape). No genera piezas con largo, ancho, espesor, cantos ni
    material, que es lo que necesita la lista.
  - Historial de todas las ramas (`git log --all -S`): `cad/puerta.py` nunca ha tenido `VDO_Tipo` ni
    `VDO_Paneles_JSON`. La omisión no es una regresión.
  - La docstring de `extraer_piezas_del_documento` declara el filtro ("Excluye: muros, paneles BIM,
    otros objetos"). No hay ninguna decisión registrada en `docs/` sobre la hoja.
- Estado: CORREGIDO (QA-D14, decisión del usuario: la hoja de puerta entra en la lista de corte de A y B).
  `PuertaFeature` define `VDO_Tipo` "contenedor", `VDO_Material_Ref` y `VDO_Paneles_JSON` (batiente:
  una pieza con largo, ancho y espesor de la caja de la hoja). Dimensiones: 594 x 546 x 18 (A) y
  594 x 714 x 18 (B). Pendiente del usuario: material y cantos de la hoja, marcados como
  `melamina_standar` y cantos `FX` en los cuatro lados, según la decisión del usuario (QA-D14). La hoja
  sale en el CSV de OpenCutList con el material del catálogo. La corrediza sigue sin generar piezas.

### Incidencia de construcción de la prueba (no es discrepancia del código)

La primera ejecución dio la hoja de A con 273 de ancho en lugar de 564. Causa: la prueba añadió
una columna al `Layout()` por defecto, que ya trae una columna y una fila. Se corrigió la
construcción de la prueba (una columna; fila superior fijada a 150), que ahora coincide con el
diseño de la sección 2. Los valores esperados no cambiaron. Todas las cifras de la tabla son de
la ejecución posterior a esa corrección.

## 7. Cómo se ejecuta

```
env -i PATH=/usr/bin:/bin LANG=C.UTF-8 LC_ALL=C.UTF-8 HOME=<temporal> \
  XDG_CONFIG_HOME=<temporal>/xdg/config XDG_DATA_HOME=<temporal>/xdg/data XDG_CACHE_HOME=<temporal>/xdg/cache \
  QT_QPA_PLATFORM=offscreen freecadcmd <driver que fija freecad.vdo al worktree y ejecuta el módulo>
```

Driver usado: `/tmp/vdo_plan/fase3/mr/scripts/run_mr.py` (fuera del repo). Carga
`tests.test_muebles_referencia` con `unittest` sobre el worktree `/tmp/vdo_plan/wt/mr`.
Para la suite completa: `tools/run_tests.py` con `VDO_TEST_DIR=tests` y `VDO_TEST_OUT` (ver su cabecera).
