# =====================================================================
# manifest.py
# Cargador de manifesto JSON para VDO
# PRINCIPIO: JSON es la fuente única de verdad
# Carga FRESCA del JSON cada acceso (sin caché de módulo)
# Absorbe los métodos de vdo_loader.py como funciones de nivel módulo.
# =====================================================================

import json
import os
from types import MappingProxyType
from typing import Any


def _obtener_json() -> Any:  # Any: JSON del manifiesto, sin esquema fijo en código
    """Carga datos/manifest.json directamente, sin caché de módulo."""
    paquete = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    json_path = os.path.join(paquete, "datos", "manifest.json")

    if not os.path.exists(json_path):
        raise FileNotFoundError(f"manifest.json no encontrado en: {json_path}")

    with open(json_path, encoding='utf-8') as f:
        return json.load(f)


# --- Funciones de acceso tipado (absorbidas de vdo_loader.py) ---------

# Retornos Any: valores leidos del JSON del manifiesto, sin esquema fijo en codigo
def get_material(material_id: str) -> Any:
    """Obtiene especificación de material."""
    return _obtener_json().get("materiales", {}).get(material_id)


def listar_materiales() -> list[str]:
    """Claves de los materiales del manifiesto, en el orden del archivo."""
    return list(_obtener_json().get("materiales", {}).keys())


def etiquetas_materiales() -> list[tuple[str, str]]:
    """Pares (etiqueta, clave) de los materiales, en el orden del archivo (R33-02, ronda 34).

    La etiqueta es el nombre del catálogo: es la única fuente de los rótulos de material en la
    interfaz. La clave es el valor que se guarda.
    """
    materiales = _obtener_json().get("materiales", {})
    return [(str(datos.get("nombre") or clave), clave) for clave, datos in materiales.items()]


def get_hardware(hardware_id: str) -> Any:
    """Obtiene especificación de herraje."""
    return _obtener_json().get("herrajes", {}).get(hardware_id)


def calcular_costo_material(material_id: str, area_m2: float) -> Any:
    """Calcula costo de material."""
    material = get_material(material_id)
    if not material:
        return 0
    return material.get("costo_m2", 0) * area_m2


def get_loader() -> Any:
    """Devuelve el manifiesto cargado (carga fresca)."""
    return _obtener_json()


# Cargar JSON al importar (conservado para compatibilidad; las funciones
# de acceso siempre leen fresco del fichero).
# Solo lectura (D-18): mapping de nivel superior inmutable. Los sub-dicts siguen siendo
# dicts; ningún código los muta (verificado por grep).
VDO_MANIFEST = MappingProxyType(_obtener_json())
