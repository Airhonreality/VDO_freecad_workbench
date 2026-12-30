# =====================================================================
# coco_divisiones.py
# Capa cad: divisiones internas del COCO (matriz de vanos v2).
# Extraído de coco.py (D-39).
# =====================================================================


import json
from typing import Any

import FreeCAD as App


def aplicar_divisiones(
    fp: Any, alto: Any, ancho: Any, espesor: Any, fondo: Any, tiene_fondo: Any,
    f_y: Any, reengroses: Any, obstaculos: Any, boxes: Any,
) -> tuple[Any, ...]:
    """Genera las divisiones internas a partir de VDO_Divisiones.

    Añade las formas de las divisiones a boxes in situ y actualiza
    fp.ResumenEspacios. Devuelve (divs, divisiones_piezas, resuelto,
    indice_divs).
    """
    divisiones_json = getattr(fp, "VDO_Divisiones", "")
    divisiones_piezas = []

    from freecad.vdo.core.layout_modelo import cavidad_interior
    cavidad = cavidad_interior(alto, ancho, espesor)
    ancho_util = cavidad["ancho"]
    altura_util = cavidad["alto"]
    x_util = cavidad["x0"]
    z_util = cavidad["z0"]

    resuelto = None
    divs: list[Any] = []  # formas FreeCAD sin tipo
    indice_divs = None
    fondo_divisiones = max(0.0, f_y) if tiene_fondo else fondo
    if divisiones_json:
        from freecad.vdo.cad.coco_espacios import generar_divisiones_matriz
        divs, resumen, piezas, resuelto = generar_divisiones_matriz(
            divisiones_json, ancho_util, altura_util,
            fondo_divisiones, espesor, x_util, z_util,
            reengroses=reengroses, obstaculos=obstaculos)
        indice_divs = len(boxes)
        boxes.extend(divs)
        divisiones_piezas.extend(piezas)
        fp.ResumenEspacios = resumen
    else:
        fp.ResumenEspacios = ""
    return divs, divisiones_piezas, resuelto, indice_divs


def migrar_vanos_legados(fp: Any) -> None:  # FeaturePython del COCO y sus insertos: Any
    """Migra al cargar los enlaces legados ("(col,row)", "(x1, y1)") a ids de celda.

    Se llama desde CocoFeature.onDocumentRestored. Reescribe VDO_Vano_ID de cada inserto
    (puertas, cajones) y las claves de VDO_Contenido_JSON. Un enlace sin celda queda marcado
    "huerfano:<enlace>" con aviso: no se reasigna a otra celda, ni aunque luego aparezca una en
    esa posición. Si no hay nada que cambiar no escribe.
    Como los ids de documentos viejos son deterministas, recargar da los mismos ids.
    """
    from freecad.vdo.cad.cascada_borrado import insertos_propios
    from freecad.vdo.core.layout_matriz import (
        Layout,
        migrar_vano_ids_legados,
        reclavar_contenido,
        reclavar_vano_id,
    )

    texto_div = getattr(fp, "VDO_Divisiones", "") or ""
    if not texto_div:
        return
    try:
        contenido = json.loads(getattr(fp, "VDO_Contenido_JSON", "") or "{}")
    except (ValueError, TypeError) as exc:
        App.Console.PrintWarning(
            f"[VDO] {fp.Name}: contenido de celdas no valido en la migracion, no se toca: {exc}\n")
        return
    if not isinstance(contenido, dict):
        return

    insertos = [hijo for hijo in insertos_propios(fp) if getattr(hijo, "VDO_Vano_ID", "")]
    layout = Layout.loads(texto_div)
    enlaces = dict.fromkeys([*contenido.keys(), *(h.VDO_Vano_ID for h in insertos)])
    mapa, huerfanos = migrar_vano_ids_legados(layout, enlaces)

    migrados = 0
    for hijo in insertos:
        nuevo = reclavar_vano_id(mapa, hijo.VDO_Vano_ID)
        if nuevo != hijo.VDO_Vano_ID:
            hijo.VDO_Vano_ID = nuevo
            migrados += 1

    contenido_nuevo = reclavar_contenido(contenido, mapa)
    if contenido_nuevo != contenido:
        migrados += sum(1 for clave in contenido if reclavar_vano_id(mapa, clave) != str(clave))
        fp.VDO_Contenido_JSON = json.dumps(contenido_nuevo, ensure_ascii=False)

    for enlace in huerfanos:
        App.Console.PrintWarning(
            f"[VDO] {fp.Name}: el enlace de vano '{enlace}' no tiene celda en el layout; "
            "queda huerfano y no se reasigna a otra celda.\n")
    if migrados or huerfanos:
        App.Console.PrintLog(
            f"[VDO] {fp.Name}: {migrados} enlace(s) de vano migrados a id de celda, "
            f"{len(huerfanos)} huerfano(s).\n")
