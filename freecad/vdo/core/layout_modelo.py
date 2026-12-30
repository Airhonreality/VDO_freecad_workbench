# =====================================================================
# vdo_layout.py
# Motor puro de la matriz de vanos del COCO.
#
# No importa FreeCAD ni Qt: sólo datos, medidas y geometría 2D.
#
# MARCO LOCAL 3D (ley única definida en frames.py):
#   X+ = derecha
#   Y+ = fondo / profundidad
#   Z+ = altura
#   Frente funcional = Y-
#
# CONVENCIÓN DE LA MATRIZ 2D (sólo pantalla / filas):
#   X = ancho interior, crece de izquierda a derecha.
#   Y = filas de la matriz, crece de abajo hacia arriba.
#
# IMPORTANTE: la "Y" de la matriz es SOLO una convención cartesiana 2D
# para nombrar filas. En el espacio 3D se proyecta sobre Z (altura).
# La profundidad física es Y, nunca la altura. Internamente las celdas
# resueltas usan (x, z, w, h), donde z es la elevación física.
#
# Coordenadas de usuario:
#   (x1,y1), (x2,y1), (x2.1,y1), (x2.1,y1.2), ...
# =====================================================================


import hashlib
import logging
import secrets
from collections.abc import Iterable
from typing import Any

_LOG = logging.getLogger(__name__)

VERSION = 2
AXIS_X = "X"
AXIS_Y = "Y"
EPS = 1e-7
PREFIJO_ID_VANO = "v"


class LayoutError(ValueError):
    """Error de validación de la matriz de vanos."""


def nuevo_id_vano() -> str:
    """Id de una celda creada en sesión: 'v' + 6 hex aleatorios (p. ej. 'v3fa9c1')."""
    return PREFIJO_ID_VANO + secrets.token_hex(3)


def id_vano_derivado(ruta: str) -> str:
    """Id determinista de una celda sin id (documento viejo) a partir de su ruta estructural.

    La ruta es la clave de la raíz ('x1|y1') o la del padre más '/indice' del hijo ('x1|y1/0').
    Misma ruta, mismo id: cargar el mismo documento siempre da los mismos ids.
    """
    digest = hashlib.sha1(ruta.encode("utf-8"), usedforsecurity=False).hexdigest()
    return PREFIJO_ID_VANO + digest[:6]


def _to_float(valor: Any) -> float | None:  # Any: valor de usuario o JSON, de tipo no fijo
    if valor is None or valor == "":
        return None
    try:
        return float(valor)
    except (TypeError, ValueError) as exc:
        _LOG.warning("layout_modelo: valor no convertible a numero: %s", exc)
        return None


def _sufijo_id(track_id: object, prefijo: str) -> str:
    texto = str(track_id or "")
    if texto.startswith(prefijo):
        texto = texto[len(prefijo):]
    return texto or "1"


def _id_unico(prefijo: str, existentes: Iterable[object]) -> str:
    usados = {str(x) for x in existentes}
    n = 1
    while f"{prefijo}{n}" in usados:
        n += 1
    return f"{prefijo}{n}"


def cavidad_interior(alto: float, ancho: float, espesor: float) -> dict[str, float]:
    """Devuelve la cavidad libre interior del COCO.

    Laterales, base y tapa consumen un espesor por cada cara, independiente
    de si la tapa/base son internas o externas.
    """
    t = max(0.0, float(espesor))
    ancho = max(0.0, float(ancho))
    alto = max(0.0, float(alto))
    return {
        "x0": t,
        "z0": t,
        "ancho": max(0.0, ancho - 2.0 * t),
        "alto": max(0.0, alto - 2.0 * t),
    }


def medidas_cajon_en_coco(alto: float, ancho: float, espesor: float) -> dict[str, float]:
    """Medidas por defecto de un cajón que cuelga de un COCO (R15-04).

    ancho_libre (LI) es la cavidad interior del COCO, la misma que usan las divisiones. El ancho
    de módulo es el del COCO: LI más un espesor en cada costado, la misma relación que tenían los
    valores fijos de la especificación.
    """
    cavidad = cavidad_interior(alto, ancho, espesor)
    return {
        "ancho_libre": cavidad["ancho"],
        "ancho_modulo": max(0.0, float(ancho)),
    }


def _posiciones_validas_o_none(valor: object) -> list[float] | None:
    """Lista de posiciones numéricas, o None si no hay lista o alguna entrada no es número.

    Solo convierte tipos. La regla de validación (rango, solapes) está en layout_posiciones.
    """
    if valor is None or not isinstance(valor, (list, tuple)):
        return None
    convertidas = [_to_float(v) for v in valor]
    if any(v is None for v in convertidas):
        return None
    return [float(v) for v in convertidas if v is not None]


class Track:
    """Columna o fila de la matriz raíz."""

    id: str
    fixed: float | None

    def __init__(self, track_id: object, fixed: object = None) -> None:
        self.id = str(track_id)
        self.fixed = _to_float(fixed)

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "fixed": self.fixed}

    # Any: data es un dict de JSON sin esquema fijo.
    @classmethod
    def from_dict(cls, data: Any, prefijo: str, indice: int) -> "Track":
        if isinstance(data, str):
            return cls(data)
        return cls(
            data.get("id") or f"{prefijo}{indice + 1}",
            data.get("fixed"),
        )

    def copy(self) -> "Track":
        return Track(self.id, self.fixed)


class Cell:
    """Vano de la matriz y, recursivamente, sus subdivisiones."""

    # Identidad estable del vano: la usan los enlaces (puertas, inserto) en vez de (col,row).
    # Unicidad dentro de la matriz la garantiza Layout; aquí solo se asigna al crear la celda.
    id: str
    px: str
    py: str
    fixed: float | None
    axis: str | None
    children: list["Cell"]
    # Posiciones de las baldas (eje Y), mm desde la cara inferior del vano. None = equiespaciado.
    # Es un valor de clase: la instancia solo guarda el atributo cuando hay posiciones, así una
    # celda sin ellas tiene la misma forma que antes (archivos y goldens no cambian).
    posiciones: list[float] | None = None

    def __init__(self, px: object = "1", py: object = "1", fixed: object = None,
                 axis: str | None = None,
                 children: Iterable["Cell"] | None = None,
                 posiciones: Iterable[object] | None = None,
                 cell_id: object = None) -> None:
        self.id = str(cell_id) if cell_id not in (None, "") else nuevo_id_vano()
        self.px = str(px)
        self.py = str(py)
        self.fixed = _to_float(fixed)
        self.axis = axis if axis in (AXIS_X, AXIS_Y) else None
        self.children = list(children or [])
        self.fijar_posiciones(_posiciones_validas_o_none(posiciones))

    def fijar_posiciones(self, valor: list[float] | None) -> None:
        """Guarda las posiciones de las baldas, o quita el atributo si es None."""
        if valor is None:
            if "posiciones" in vars(self):
                del self.posiciones
        else:
            self.posiciones = list(valor)

    @property
    def label(self) -> str:
        return f"(x{self.px}, y{self.py})"

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "id": self.id,
            "px": self.px,
            "py": self.py,
            "fixed": self.fixed,
        }
        if self.axis and self.children:
            data["axis"] = self.axis
            data["children"] = [c.to_dict() for c in self.children]
            if self.posiciones is not None:
                data["posiciones"] = list(self.posiciones)
        return data

    @classmethod
    def from_dict(cls, data: Any) -> "Cell":  # Any: dict de JSON, sin esquema
        if not isinstance(data, dict):
            data = {}
        children = [
            cls.from_dict(c) for c in data.get("children", [])
            if isinstance(c, dict)
        ]
        axis = data.get("axis")
        if axis not in (AXIS_X, AXIS_Y):
            axis = None
        if not children:
            axis = None
        celda = cls(
            px=data.get("px", "1"),
            py=data.get("py", "1"),
            fixed=data.get("fixed"),
            axis=axis,
            children=children,
            posiciones=data.get("posiciones") if axis == AXIS_Y else None,
        )
        # Sin id en el documento (versión vieja) queda vacío: el Layout lo deriva de la posición.
        # No se deja el aleatorio del constructor, que haría cada carga distinta.
        id_guardado = data.get("id")
        celda.id = str(id_guardado) if id_guardado not in (None, "") else ""
        return celda

    def copy(self) -> "Cell":
        return Cell.from_dict(self.to_dict())
