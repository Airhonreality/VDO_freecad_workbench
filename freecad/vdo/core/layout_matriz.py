"""Matriz de vanos (Layout): construcción, edición, serialización y migración legacy."""

import json
import logging
import re
from collections.abc import Iterable, Iterator, Mapping
from typing import Any

from freecad.vdo.core.layout_modelo import (
    AXIS_X,
    AXIS_Y,
    VERSION,
    Cell,
    LayoutError,
    Track,
    _id_unico,
    _sufijo_id,
    _to_float,
    id_vano_derivado,
)
from freecad.vdo.core.layout_posiciones import validar_posiciones

_LOG = logging.getLogger(__name__)

# Enlace posicional legado: "(col,row)" de las puertas o "col,row" de las claves de contenido.
_RE_POSICION_LEGADA = re.compile(r"^\s*\(?\s*(\d+)\s*,\s*(\d+)\s*\)?\s*$")


def _normalizar_pistas(pistas: list[Any], eje: str) -> list[Track]:
    vistos: set[str] = set()
    resultado: list[Track] = []
    for i, pista in enumerate(pistas):
        if isinstance(pista, str):
            pista = Track(pista)
        elif isinstance(pista, dict):
            pista = Track.from_dict(pista, eje, i)
        if pista.id in vistos:
            pista.id = _id_unico(eje, vistos)
        vistos.add(pista.id)
        resultado.append(pista)
    return resultado


class Layout:
    """Matriz raíz de columnas/filas con contenido anidado por celda."""

    columns: list[Track]
    rows: list[Track]
    cells: dict[str, Cell]

    # Any: acepta Track, str o dict (migración); el tipo real se normaliza abajo.
    def __init__(self, columns: Iterable[Any] | None = None,
                 rows: Iterable[Any] | None = None,
                 cells: Mapping[str, Any] | None = None) -> None:
        self.columns = list(columns or [Track("x1")])
        self.rows = list(rows or [Track("y1")])
        self.cells = dict(cells or {})
        self._normalizar()

    # -----------------------------------------------------------------
    # Normalización / serialización
    # -----------------------------------------------------------------
    @staticmethod
    def key(col_id: str, row_id: str) -> str:
        return f"{col_id}|{row_id}"

    def _normalizar(self) -> None:
        if not self.columns:
            self.columns = [Track("x1")]
        if not self.rows:
            self.rows = [Track("y1")]
        self.columns = _normalizar_pistas(self.columns, "x")
        self.rows = _normalizar_pistas(self.rows, "y")
        self._normalizar_celdas()

    def _normalizar_celdas(self) -> None:
        nuevas: dict[str, Cell] = {}
        for col in self.columns:
            for row in self.rows:
                k = self.key(col.id, row.id)
                cell = self.cells.get(k)
                if not isinstance(cell, Cell):
                    cell = Cell.from_dict(cell or {})
                    cell.px = _sufijo_id(col.id, "x")
                    cell.py = _sufijo_id(row.id, "y")
                    cell.fixed = None
                nuevas[k] = cell
        self.cells = nuevas
        self._asegurar_ids()

    def _celdas_con_ruta(self) -> Iterator[tuple[str, Cell]]:
        """Celdas en el mismo orden que iter_all, con su ruta estructural.

        Raíz: su clave ('x1|y1'). Hijo: la ruta del padre más '/indice' ('x1|y1/0', 'x1|y1/0/2').
        """
        def recorrer(ruta: str, cell: Cell) -> Iterator[tuple[str, Cell]]:
            yield ruta, cell
            for indice, hijo in enumerate(getattr(cell, "children", [])):
                yield from recorrer(f"{ruta}/{indice}", hijo)

        for clave, cell in self.cells.items():
            yield from recorrer(clave, cell)

    def _asegurar_ids(self) -> int:
        """Da id a toda celda sin id o con id repetido. Devuelve cuántos asignó.

        Un id existente y único se conserva siempre. Los que faltan salen de la ruta estructural
        (id_vano_derivado), así que cargar el mismo documento dos veces da los mismos ids. Si el
        id derivado ya está ocupado, se añade sufijo ".2", ".3"... Sin aleatoriedad.
        Es idempotente: una segunda pasada no cambia nada.
        """
        usados: set[str] = set()
        pendientes: list[tuple[str, Cell]] = []
        for ruta, cell in self._celdas_con_ruta():
            if cell.id and cell.id not in usados:
                usados.add(cell.id)
            else:
                pendientes.append((ruta, cell))
        for ruta, cell in pendientes:
            base = id_vano_derivado(ruta)
            candidato = base
            sufijo = 2
            while candidato in usados:
                candidato = f"{base}.{sufijo}"
                sufijo += 1
            cell.id = candidato
            usados.add(candidato)
        return len(pendientes)

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": VERSION,
            "columns": [c.to_dict() for c in self.columns],
            "rows": [r.to_dict() for r in self.rows],
            "cells": {
                k: cell.to_dict()
                for k, cell in self.cells.items()
            },
        }

    def dumps(self) -> str:
        return json.dumps(
            self.to_dict(), ensure_ascii=False, separators=(",", ":"))

    @classmethod
    def from_dict(cls, data: Any) -> "Layout":  # Any: dict de JSON, sin esquema fijo
        if not isinstance(data, dict):
            return cls()
        columns = [
            Track.from_dict(c, "x", i)
            for i, c in enumerate(data.get("columns", []))
        ] or [Track("x1")]
        rows = [
            Track.from_dict(r, "y", i)
            for i, r in enumerate(data.get("rows", []))
        ] or [Track("y1")]

        cells: dict[str, Cell] = {}
        raw_cells = data.get("cells", {})
        if isinstance(raw_cells, dict):
            for k, value in raw_cells.items():
                cells[k] = Cell.from_dict(value)
        elif isinstance(raw_cells, list):
            for i, value in enumerate(raw_cells):
                if not isinstance(value, dict):
                    continue
                cell = Cell.from_dict(value)
                if i < len(columns) * len(rows):
                    col = columns[i % len(columns)]
                    row = rows[i // len(columns)]
                    cells[cls.key(col.id, row.id)] = cell
        return cls(columns=columns, rows=rows, cells=cells)

    @classmethod
    def loads(cls, texto: str | None) -> "Layout":
        if not texto or not str(texto).strip():
            return cls()
        try:
            data = json.loads(texto)
            return cls.from_dict(data)
        except (TypeError, ValueError, KeyError, AttributeError) as exc:
            _LOG.warning("layout_matriz: datos no validos, usa matriz por defecto: %s", exc)
            return cls()

    def copy(self) -> "Layout":
        return Layout.from_dict(self.to_dict())

    # -----------------------------------------------------------------
    # Matriz raíz
    # -----------------------------------------------------------------
    def add_column(self, fixed: object = None) -> Track:
        return self._agregar_pista("x", fixed)

    def add_row(self, fixed: object = None) -> Track:
        return self._agregar_pista("y", fixed)

    def _agregar_pista(self, eje: str, fixed: object) -> Track:
        """Añade una columna (eje 'x') o fila (eje 'y') y crea sus celdas con la otra pista."""
        es_columna = eje == "x"
        pistas = self.columns if es_columna else self.rows
        otras = self.rows if es_columna else self.columns
        pista = Track(_id_unico(eje, [p.id for p in pistas]), fixed)
        pistas.append(pista)
        for otra in otras:
            col, row = (pista, otra) if es_columna else (otra, pista)
            self.cells[self.key(col.id, row.id)] = Cell(
                px=_sufijo_id(col.id, "x"),
                py=_sufijo_id(row.id, "y"),
            )
        self._asegurar_ids()
        return pista

    def set_column_fixed(self, index: int, fixed: object) -> None:
        if 0 <= index < len(self.columns):
            self.columns[index].fixed = _to_float(fixed)

    def set_row_fixed(self, index: int, fixed: object) -> None:
        if 0 <= index < len(self.rows):
            self.rows[index].fixed = _to_float(fixed)

    def get_cell(self, col_index: int, row_index: int) -> Cell | None:
        if not (0 <= col_index < len(self.columns)
                and 0 <= row_index < len(self.rows)):
            return None
        col = self.columns[col_index]
        row = self.rows[row_index]
        return self.cells.get(self.key(col.id, row.id))

    def _celdas_arbol(self, cell: Cell) -> Iterator[Cell]:
        yield cell
        for child in getattr(cell, "children", []):
            yield from self._celdas_arbol(child)

    # -----------------------------------------------------------------
    # Subdivisiones anidadas
    # -----------------------------------------------------------------
    @staticmethod
    def _etiquetas_hijos(cell: Cell, axis: str, count: int) -> list[tuple[str, str]]:
        if axis == AXIS_X:
            return [(f"{cell.px}.{k + 1}", cell.py) for k in range(count)]
        return [(cell.px, f"{cell.py}.{k + 1}") for k in range(count)]

    def set_split(self, cell: Cell | None, axis: str, count: int | str) -> bool:
        if cell is None:
            return False
        if axis not in (AXIS_X, AXIS_Y):
            raise LayoutError("Eje de subdivisión inválido.")
        count = int(count)
        if count < 2 or count > 100:
            raise LayoutError("N debe estar entre 2 y 100.")
        if not (0 <= count <= 100):
            raise LayoutError("N inválido.")

        etiquetas = self._etiquetas_hijos(cell, axis, count)
        viejos = list(cell.children or [])
        mismo_eje = cell.axis == axis
        nuevos: list[Cell] = []
        for k, (px, py) in enumerate(etiquetas):
            if mismo_eje and k < len(viejos):
                child = viejos[k]
                child.px = px
                child.py = py
                nuevos.append(child)
            else:
                nuevos.append(Cell(px=px, py=py))
        cell.axis = axis
        cell.children = nuevos
        cell.fijar_posiciones(None)
        self._asegurar_ids()
        return True

    def set_split_posiciones(self, cell: Cell | None, posiciones: Iterable[object],
                             alto_vano: float, espesor: float) -> bool:
        """Subdivide la celda en baldas con posición explícita (eje Y, D-23, ronda 31).

        `posiciones`: mm desde la cara interior inferior del vano hasta la cara inferior de
        cada balda. La validación es la de core/layout_posiciones (LayoutError si no cumple).
        Los hijos existentes se reutilizan si ya eran de eje Y, como en set_split.
        """
        if cell is None:
            return False
        validas = validar_posiciones(list(posiciones), alto_vano, espesor)
        etiquetas = self._etiquetas_hijos(cell, AXIS_Y, len(validas) + 1)
        viejos = list(cell.children or [])
        mismo_eje = cell.axis == AXIS_Y
        nuevos: list[Cell] = []
        for k, (px, py) in enumerate(etiquetas):
            if mismo_eje and k < len(viejos):
                child = viejos[k]
                child.px = px
                child.py = py
                nuevos.append(child)
            else:
                nuevos.append(Cell(px=px, py=py))
        cell.axis = AXIS_Y
        cell.children = nuevos
        cell.fijar_posiciones(validas)
        self._asegurar_ids()
        return True

    def disable_split(self, cell: Cell | None) -> bool:
        if cell is None:
            return False
        cell.axis = None
        cell.children = []
        cell.fijar_posiciones(None)
        return True

    def set_cell_fixed(self, cell: Cell | None, fixed: object) -> None:
        if cell is not None:
            cell.fixed = _to_float(fixed)

    def iter_all(self) -> Iterator[Cell]:
        for cell in self.cells.values():
            yield from self._celdas_arbol(cell)

    def find_label(self, label: str) -> Cell | None:
        for cell in self.iter_all():
            if cell.label == label:
                return cell
        return None

    # -----------------------------------------------------------------
    # Migración desde EspaciosX / EspaciosY
    # -----------------------------------------------------------------
    @classmethod
    def from_legacy(cls, espacios_x: str = "", espacios_y: str = "") -> tuple["Layout", list[str]]:
        warnings: list[str] = []
        cols = _legacy_tracks(espacios_x, "X", warnings)
        rows = _legacy_tracks(espacios_y, "Y", warnings)
        layout = cls(columns=cols, rows=rows)
        if warnings:
            warnings.insert(
                0, "Migración legacy: se conservaron las divisiones raíz; "
                   "las subdivisiones antiguas no se pudieron mapear.")
        return layout, warnings


def _leer_nodos_legacy(texto: str, eje: str, warnings: list[str]) -> list[Any]:
    nodos: list[Any] = []
    if texto:
        try:
            data = json.loads(texto)
            if isinstance(data, list):
                nodos = data
        except (TypeError, ValueError) as exc:
            _LOG.warning("layout_matriz: JSON legacy de eje invalido: %s", exc)
            warnings.append(f"JSON legacy de {eje} inválido.")
    return nodos


def _agregar_tracks_legacy(nodo: dict[str, Any], eje: str, tracks: list[Track],
                           warnings: list[str]) -> None:
    tipo = nodo.get("type", "fijo")
    if tipo == "iguales":
        count = max(1, int(nodo.get("count", 1) or 1))
        for _ in range(count):
            tracks.append(Track(f"_{len(tracks) + 1}", None))
        if nodo.get("children"):
            warnings.append(
                f"{eje}: sub-árbol dentro de 'iguales' no migrado.")
    elif tipo == "fijo":
        tracks.append(Track(f"_{len(tracks) + 1}",
                            nodo.get("value", 0.0)))
    else:
        tracks.append(Track(f"_{len(tracks) + 1}", None))
    if nodo.get("children"):
        warnings.append(
            f"{eje}: sub-árbol de {nodo.get('id', '?')} no migrado.")


def _legacy_tracks(texto: str, eje: str, warnings: list[str]) -> list[Track]:
    tracks: list[Track] = []
    for nodo in _leer_nodos_legacy(texto, eje, warnings):
        if not isinstance(nodo, dict):
            continue
        _agregar_tracks_legacy(nodo, eje, tracks, warnings)

    prefijo = "x" if eje == "X" else "y"
    if not tracks:
        tracks = [Track(f"{prefijo}1", None)]
    else:
        for i, track in enumerate(tracks):
            track.id = f"{prefijo}{i + 1}"
    return tracks


# -----------------------------------------------------------------
# Identidad de vano por id (sustituye al enlace posicional "(col,row)")
# -----------------------------------------------------------------
def buscar_celda_por_id(layout: Layout, cell_id: object) -> Cell | None:
    """Celda con ese id, incluidas las subdivisiones (hijos y nietos). None si no existe."""
    if not cell_id:
        return None
    buscado = str(cell_id)
    for cell in layout.iter_all():
        if cell.id == buscado:
            return cell
    return None


# Marca de enlace huérfano: la posición (o etiqueta) ya no tiene celda. Ningún id empieza así, así
# que una marca nunca coincide con una celda y no puede reasignarse aunque luego aparezca una.
PREFIJO_HUERFANO = "huerfano:"


def marcar_huerfano(texto: str) -> str:
    """Versión huérfana de un enlace. Idempotente: una clave ya marcada no se vuelve a marcar."""
    return texto if texto.startswith(PREFIJO_HUERFANO) else f"{PREFIJO_HUERFANO}{texto}"


def _celda_legada(layout: Layout, texto: str) -> Cell | None:
    """Celda que corresponde a una clave legada, con la posición o etiqueta del layout actual."""
    posicion = _RE_POSICION_LEGADA.match(texto)
    if posicion:
        return layout.get_cell(int(posicion.group(1)), int(posicion.group(2)))
    if texto.startswith("(x"):  # etiqueta visible "(x1, y1)": la escribía el inspector antes
        return layout.find_label(texto)
    return buscar_celda_por_id(layout, texto)


def migrar_vano_ids_legados(layout: Layout,
                            enlaces: Mapping[str, object]) -> tuple[dict[str, str], list[str]]:
    """Traduce enlaces legados a ids de celda. Devuelve (mapa, huerfanos).

    Solo importan las claves de `enlaces`; el valor no se usa. Se aceptan tres formas:
      - "(col,row)" o "col,row" (índices base 0, como get_cell): la celda de esa posición;
      - "(x1, y1)" (etiqueta, como la escribía el inspector): la celda con esa etiqueta;
      - un id de celda existente (ya migrada).
    El mapa va de la clave tal como llegó al id de la celda. Una clave sin celda va a `huerfanos`
    y NO se mapea ni se reasigna a otra celda: la capa que reescribe el documento la marca con
    `marcar_huerfano`. Las claves ya marcadas se ignoran (no son nuevos huérfanos).

    Asigna id a las celdas que no lo tengan (documentos viejos). Es idempotente: una segunda
    llamada devuelve el mismo mapa y no cambia el layout.
    """
    asignados = layout._asegurar_ids()
    mapa: dict[str, str] = {}
    huerfanos: list[str] = []
    for clave in enlaces:
        texto = str(clave)
        if texto.startswith(PREFIJO_HUERFANO):
            continue
        cell = _celda_legada(layout, texto)
        if cell is not None:
            mapa[texto] = cell.id
        else:
            huerfanos.append(texto)
    if huerfanos:
        _LOG.warning("layout_matriz: %d enlace(s) de vano sin celda, quedan huérfanos: %s",
                     len(huerfanos), huerfanos)
    _LOG.info("layout_matriz: %d enlace(s) migrados a id, %d id(s) de celda asignados",
              len(mapa), asignados)
    return mapa, huerfanos


def reclavar_vano_id(mapa: Mapping[str, str], valor: object) -> str:
    """Enlace nuevo para un valor persistido: su id si tiene celda, si no su marca de huérfano.

    Nunca devuelve una posición o etiqueta sin marcar: así un
    enlace sin celda no puede reasignarse a una celda nueva que ocupe esa posición después.
    """
    texto = "" if valor is None else str(valor)
    if not texto:
        return ""
    return mapa[texto] if texto in mapa else marcar_huerfano(texto)


def celda_de_contenido(layout: Layout, clave: object) -> Cell | None:
    """Celda de una clave de contenido en memoria: su id, o la posición (col, row) como tupla."""
    if isinstance(clave, tuple) and len(clave) == 2:
        return layout.get_cell(int(clave[0]), int(clave[1]))
    return buscar_celda_por_id(layout, clave)


def reclavar_contenido(contenido: Mapping[str, Any], mapa: Mapping[str, str]) -> dict[str, Any]:
    """Reclava VDO_Contenido_JSON con el mapa de migrar_vano_ids_legados.

    Cada clave pasa a su id de celda; una clave sin celda pasa a su marca de huérfano
    (reclavar_vano_id), así no se pierde contenido ni se reasigna a otra celda. Si dos claves
    apuntan al mismo id, gana la primera y se avisa.
    """
    nuevo: dict[str, Any] = {}
    for clave, datos in contenido.items():
        destino = reclavar_vano_id(mapa, clave)
        if destino in nuevo:
            _LOG.warning("layout_matriz: contenido duplicado para la celda %s (clave %s); "
                         "se conserva el primero", destino, clave)
            continue
        nuevo[destino] = datos
    return nuevo
