"""
lista_corte.py
Extraccion de piezas de melamina del documento y escritura del CSV de
OpenCutList. Logica compartida por la vista previa (ui/cutting_list_preview)
y el exportador (ui/export_cutting_list); no depende de Qt.
"""

import csv
import logging
from typing import Any

try:
    import FreeCAD as App
    import FreeCADGui as Gui
except ImportError:
    raise ImportError("Este módulo requiere FreeCAD con GUI") from None

from freecad.vdo.core import manifest
from freecad.vdo.core import optimizer_lista_corte as LC
from freecad.vdo.core import reengrose_despiece as VDO_RE_DESPIECE
from freecad.vdo.core import reengrose_modelo as VDO_RE_MODELO
from freecad.vdo.core import reengrose_modificador as VDO_RE_MODIFICADOR
from freecad.vdo.datos.valores import MELAMINA_ESTANDAR

_LOG = logging.getLogger(__name__)


def _datos_panel(obj: Any) -> tuple[Any, ...]:
    orientacion = getattr(obj, "VDO_Orientacion", "horizontal")
    if hasattr(obj, "Largo"):
        largo = float(obj.Largo)
        ancho = float(obj.Ancho)
        espesor = float(obj.Espesor)
    else:
        length = obj.Length if hasattr(obj, "Length") else 0
        width = obj.Width if hasattr(obj, "Width") else 0
        height = obj.Height if hasattr(obj, "Height") else 0
        if orientacion == "vertical":
            largo, ancho, espesor = height, width, length
        else:
            largo, ancho, espesor = length, width, height

    cantos = {}
    for direccion in ("Norte", "Sur", "Este", "Oeste"):
        cantos[direccion.lower()] = getattr(
            obj, f"VDO_Canto_{direccion}", "FX")
    return largo, ancho, espesor, cantos, orientacion


def extraer_piezas_panel(obj: Any) -> list[dict[str, Any]]:
    """Extrae las subpiezas fisicas del panel (base + reengrose/pacha)."""
    largo, ancho, espesor, cantos, orientacion = _datos_panel(obj)
    try:
        mod = VDO_RE_MODIFICADOR.desde_objeto(obj)
    except Exception as exc:
        _LOG.warning("export_cutting_list: reengrose invalido, usa modificador vacio: %s", exc)
        mod = VDO_RE_MODIFICADOR.ReengroseModifier()
    try:
        piezas = VDO_RE_DESPIECE.despiece_panel(
            obj.Label, largo, ancho, espesor, mod, cantos=cantos,
            material_ref=getattr(obj, "VDO_Material_Ref", MELAMINA_ESTANDAR),
            orientacion=orientacion)
    except VDO_RE_MODELO.ReengroseError as exc:
        App.Console.PrintMessage(f"⚠️  Reengrose inválido en '{obj.Label}': {exc}")
        piezas = VDO_RE_DESPIECE.despiece_panel(
            obj.Label, largo, ancho, espesor, VDO_RE_MODIFICADOR.ReengroseModifier(),
            cantos=cantos,
            material_ref=getattr(obj, "VDO_Material_Ref", MELAMINA_ESTANDAR),
            orientacion=orientacion)
    info_grupo = _grupo_desde_padre(obj)
    for pieza in piezas:
        pieza.setdefault("herrajes", getattr(obj, "VDO_Hardware", ""))
        pieza.setdefault("herrajes_qty", getattr(obj, "VDO_HardwareQty", 0))
        if info_grupo and not pieza.get("grupo"):
            pieza["grupo"] = info_grupo["grupo"]
            pieza["operacion"] = info_grupo["operacion"]
    return piezas


def _grupo_desde_padre(obj: Any) -> dict[str, str] | None:
    """Grupo de fabricación que el contenedor padre asigna a este hijo."""
    padre = getattr(obj, "ParentCOCO", None)
    if padre is None:
        return None
    try:
        entradas = LC.paneles_desde_json(getattr(padre, "VDO_Paneles_JSON", ""))
    except ValueError as exc:
        App.Console.PrintWarning(f"[VDO] JSON de paneles del padre invalido: {exc}\n")
        return None
    return LC.grupo_de_entradas(entradas, (obj.Name, obj.Label))


def _piezas_json(obj: Any) -> list[dict[str, Any]]:
    """Piezas del JSON de un contenedor (despiece sin materializar)."""
    try:
        return LC.paneles_desde_json(getattr(obj, "VDO_Paneles_JSON", ""))
    except ValueError as exc:
        App.Console.PrintWarning(f"[VDO] JSON de paneles invalido en '{obj.Label}': {exc}\n")
        return []


def _piezas_de_objeto(obj: Any, visitados: set[str]) -> list[dict[str, Any]]:
    """Piezas de un objeto VDO (panel o contenedor), sin contar dos veces.

    Un contenedor materializado aporta sus hijos panel; si no los tiene,
    aporta su JSON. ``visitados`` (por nombre de objeto) evita repetir un
    objeto cuando el recorrido alcanza a la vez al contenedor y a sus hijos.
    """
    tipo = getattr(obj, "VDO_Tipo", None)
    if tipo not in ("panel", "contenedor") or obj.Name in visitados:
        return []
    visitados.add(obj.Name)
    if tipo == "panel":
        return extraer_piezas_panel(obj)
    hijos = [h for h in (getattr(obj, "Hijos", None) or []) if h is not None]
    if LC.contenedor_materializado(getattr(h, "VDO_Tipo", "") for h in hijos):
        piezas: list[dict[str, Any]] = []
        for hijo in hijos:
            piezas.extend(_piezas_de_objeto(hijo, visitados))
        return piezas
    return _piezas_json(obj)


def extraer_piezas_del_documento(modo: str = "todo") -> list[dict[str, Any]]:
    """
    Extrae piezas de melamina del documento

    modo: "todo" | "seleccion" | "grupo"
    Filtro: Paneles (VDO_Tipo == "panel") y Contenedores (VDO_Tipo == "contenedor")
    Excluye: muros, paneles BIM, otros objetos
    """
    doc = App.ActiveDocument
    if not doc:
        App.Console.PrintMessage("❌ No hay documento activo")
        return []

    if modo == "seleccion":
        objetos = [sel.Object for sel in Gui.Selection.getSelectionEx()]
    elif modo == "grupo":
        modulo = doc.ActiveObject
        objetos = [] if modulo is None else [modulo]
    else:  # "todo"
        objetos = list(doc.Objects)

    visitados: set[str] = set()
    piezas: list[dict[str, Any]] = []
    for obj in objetos:
        piezas.extend(_piezas_de_objeto(obj, visitados))
    return piezas


def _escribir_cabecera_csv(writer: Any) -> None:
    # Header para OpenCutList
    writer.writerow([
        "Length",
        "Width",
        "Thickness",
        "Quantity",
        "Material",
        "Name",
        "Unit Cost",
        "Total Cost",
        "Edge N",
        "Edge S",
        "Edge E",
        "Edge W",
        "Group",
        "Operation"
    ])


def _escribir_piezas_csv(writer: Any, piezas: list[dict[str, Any]]) -> float:
    total_costo = 0
    for pieza in piezas:
        mat_id = pieza["material_ref"]
        material = manifest.get_material(mat_id)

        if not material:
            App.Console.PrintMessage(f"⚠️  Material no encontrado: {mat_id}")
            continue

        # Construir string de material (sin hardcode)
        # Prioriza el espesor real de la pieza (multi-espesor:
        # cajón caja=16, fondo=6, fachada=18); fallback al
        # primer espesor del material.
        espesor_pieza = pieza.get("espesor") or 0
        espesor = espesor_pieza or (material["espesores"][0] if material["espesores"] else 18)
        material_str = f"{espesor}mm_{material['referencia']}_{material['tipo']}"

        # Calcular costo
        area_m2 = (pieza["largo"] * pieza["ancho"]) / 1000000
        costo_unitario = manifest.calcular_costo_material(mat_id, area_m2)
        costo_total = costo_unitario * pieza["cantidad"]
        total_costo += costo_total

        cantos = pieza.get("cantos", {})
        writer.writerow([
            pieza["largo"],
            pieza["ancho"],
            espesor,
            pieza["cantidad"],
            material_str,
            pieza["nombre"],
            f"{costo_unitario:.2f}",
            f"{costo_total:.2f}",
            cantos.get("norte", "FX"),
            cantos.get("sur", "FX"),
            cantos.get("este", "FX"),
            cantos.get("oeste", "FX"),
            pieza.get("grupo", ""),
            pieza.get("operacion", "")
        ])
    return total_costo


def _escribir_fila_total_csv(writer: Any, total_costo: float) -> None:
    # Fila de total
    writer.writerow([])
    writer.writerow([
        "TOTAL COSTO MATERIAL", "", "", "", "", "", "",
        f"{total_costo:.2f}", "", "", "", "", "", ""])


def generar_csv_opencutlist(piezas: list[dict[str, Any]], output_path: str) -> bool:
    """Genera CSV compatible con OpenCutList"""

    if not manifest.get_loader():
        App.Console.PrintMessage("❌ No se pudo cargar configuración VDO")
        return False

    try:
        with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)

            _escribir_cabecera_csv(writer)

            total_costo = _escribir_piezas_csv(writer, piezas)

            _escribir_fila_total_csv(writer, total_costo)

        App.Console.PrintMessage(f"✅ Exportado: {output_path}")
        App.Console.PrintMessage(f"💰 Costo total de material: ${total_costo:.2f}")
        return True

    except Exception as e:
        App.Console.PrintMessage(f"❌ Error escribiendo CSV: {e}")
        return False
