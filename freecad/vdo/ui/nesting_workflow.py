# =====================================================================
# nesting_workflow.py
# Workflow automatizado: Selección → Nesting → Visualización
# =====================================================================

import os
import sys
from pathlib import Path

# Bootstrap
import FreeCAD as App
import FreeCADGui

from freecad.vdo.cad.documento import crear_grupo, recalcular
from freecad.vdo.qt_compat import QtCore, QtWidgets

try:
    from freecad.nestingworkbench.Tools.Nesting.nesting_logic import nest
    from freecad.nestingworkbench.Tools.Nesting.shape_preparer import ShapePreparer
except ImportError:
    App.Console.PrintError("[VDO Nesting] ERROR: Nesting Workbench no instalado\n")
    App.Console.PrintError("             Instala desde: Tools → Addon Manager\n")
    raise ImportError("Nesting Workbench no instalado") from None

from freecad.vdo.core import nesting_presets as presets_mgr
from freecad.vdo.core.simbolos import SIMBOLO_MULTIPLICAR
from freecad.vdo.datos.formularios import NESTING_ALGORITMO, NESTING_TABLERO
from freecad.vdo.ui import qt, tema_estilos
from freecad.vdo.ui.form_builder import FormBuilder

_presets_inicializados = False


def _inicializar_presets_una_vez():
    """Escribe los presets por defecto si la preferencia está vacía. Una vez por sesión (D-100)."""
    global _presets_inicializados
    if not _presets_inicializados:
        presets_mgr.NestingPresetManager.initialize_defaults()
        _presets_inicializados = True


class NestingDialog(QtWidgets.QDialog):
    """Diálogo para configurar y ejecutar nesting."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("🔲 VDO - Optimizador de Corte (Nesting)")
        self.setMinimumWidth(500)

        self.selected_parts = []
        self.mode = "todo"  # seleccion, grupo, todo

        _inicializar_presets_una_vez()
        self.init_ui()

    def init_ui(self):
        """Inicializa la interfaz."""
        layout = QtWidgets.QVBoxLayout()

        self._construir_modo(layout)

        self._construir_tablero(layout)

        self._construir_algoritmo(layout)

        self._construir_botones(layout)

        self.setLayout(layout)

    def _construir_modo(self, layout):
        # === MODO DE SELECCIÓN ===
        group_mode = QtWidgets.QGroupBox("1️⃣ Modo de Selección")
        mode_layout = QtWidgets.QVBoxLayout()

        self.radio_todo = QtWidgets.QRadioButton("📋 TODOS los paneles del documento")
        self.radio_seleccion = QtWidgets.QRadioButton("✋ SELECCIÓN (objetos marcados)")
        self.radio_grupo = QtWidgets.QRadioButton("📦 GRUPO/MÓDULO activo (ej: COCO)")

        self.radio_todo.setChecked(True)

        mode_layout.addWidget(self.radio_todo)
        mode_layout.addWidget(self.radio_seleccion)
        mode_layout.addWidget(self.radio_grupo)
        group_mode.setLayout(mode_layout)
        layout.addWidget(group_mode)

    def _construir_tablero(self, layout):
        # === CONFIGURACIÓN DE TABLERO ===
        titulo, filas = NESTING_TABLERO
        builder = FormBuilder(self)
        builder.construir_grupo(layout, titulo, filas)

        self.combo_preset = builder.widget("preset")
        self.spin_width = builder.widget("ancho")
        self.spin_height = builder.widget("alto")
        self.spin_spacing = builder.widget("espaciado")

        self._populate_presets()
        self.combo_preset.currentTextChanged.connect(self._on_preset_changed)

    def _construir_algoritmo(self, layout):
        # === PARÁMETROS DE OPTIMIZACIÓN ===
        titulo, filas = NESTING_ALGORITMO
        builder = FormBuilder(self)
        builder.construir_grupo(layout, titulo, filas)

        self.combo_algo = builder.widget("algoritmo")
        self.spin_generations = builder.widget("generaciones")

    def _construir_botones(self, layout):
        qt.crear_botonera_cancelar_aceptar(
            layout, "❌ Cancelar", self.reject,
            "▶️ Ejecutar Nesting", tema_estilos.ESTILO_BOTON_AZUL, self.execute_nesting)

    def _populate_presets(self):
        """Carga presets disponibles."""
        preset_names = presets_mgr.NestingPresetManager.get_preset_names()
        self.combo_preset.clear()
        self.combo_preset.addItems(preset_names)

    def _on_preset_changed(self):
        """Actualiza dimensiones cuando cambia el preset."""
        preset_name = self.combo_preset.currentText()
        preset = presets_mgr.NestingPresetManager.get_preset(preset_name)

        if preset:
            self.spin_width.setValue(preset["width"])
            self.spin_height.setValue(preset["height"])
            self.spin_spacing.setValue(preset["spacing"])

    def execute_nesting(self):
        """Ejecuta el nesting."""
        doc = App.ActiveDocument
        if not doc:
            QtWidgets.QMessageBox.critical(self, "Error", "No hay documento activo")
            return

        # Determinar modo y obtener piezas
        if self.radio_seleccion.isChecked():
            self.mode = "seleccion"
            self.selected_parts = FreeCADGui.Selection.getSelection()
            if not self.selected_parts:
                QtWidgets.QMessageBox.warning(self, "Aviso", "No hay piezas seleccionadas")
                return
        elif self.radio_grupo.isChecked():
            self.mode = "grupo"
            module = doc.ActiveObject
            if not module or not hasattr(module, "Shape"):
                QtWidgets.QMessageBox.warning(self, "Aviso", "No hay módulo/grupo activo")
                return
            self.selected_parts = [module]
        else:
            self.mode = "todo"
            # Obtener todos los paneles
            self.selected_parts = [obj for obj in doc.Objects if hasattr(obj, "VDO_Tipo")]
            if not self.selected_parts:
                QtWidgets.QMessageBox.warning(self, "Aviso", "No hay paneles en el documento")
                return

        # Ejecutar nesting en background
        self.execute_nesting_async()
        self.accept()

    def execute_nesting_async(self):
        """Ejecuta nesting en background."""
        doc = App.ActiveDocument

        App.Console.PrintMessage("=" * 70)
        App.Console.PrintMessage(f"🔲 NESTING - Modo: {self.mode.upper()}")
        App.Console.PrintMessage("=" * 70)

        # Preparar piezas
        App.Console.PrintMessage(f"\n📦 Preparando {len(self.selected_parts)} pieza(s)...")

        try:
            shapes = self._preparar_formas(doc)

            if not shapes:
                App.Console.PrintError("No se pudieron preparar piezas\n")
                return

            width, height, spacing, algo, generations = self._leer_parametros()

            sheets, unplaced, _steps, elapsed = self._ejecutar_nesting(shapes, width, height, spacing, algo, generations)

            # QA-D24: ninguna pieza cabe: no hay tablero que dividir ni que dibujar.
            if not sheets:
                App.Console.PrintError(
                    f"Nesting sin tableros: {len(unplaced or [])} pieza(s) no caben en "
                    f"{width}{SIMBOLO_MULTIPLICAR}{height} mm\n")
                QtWidgets.QMessageBox.warning(
                    None, "Nesting sin tableros",
                    f"Ninguna pieza cabe en un tablero de {width}{SIMBOLO_MULTIPLICAR}{height} mm.\n"
                    "Revisa las medidas del tablero o el espaciado.")
                return

            self._imprimir_resultados(sheets, unplaced, elapsed)

            self._imprimir_eficiencia(sheets)

            layout_group = self._dibujar_layouts(doc, sheets)

            recalcular(doc)

            App.Console.PrintMessage(f"\n📊 Layouts creados: {layout_group.Label}")
            App.Console.PrintMessage("   Puedes exportar a DXF si lo necesitas")

            # Mensaje de éxito
            QtWidgets.QMessageBox.information(
                None,
                "✅ Nesting Completado",
                f"Se crearon {len(sheets)} tablero(s)\n"
                f"Eficiencia promedio: {sum(s.used_area/(s.width*s.height)*100 for s in sheets)/len(sheets):.1f}%\n"
                f"\nLos layouts están en: {layout_group.Label}"
            )

        except Exception as e:
            App.Console.PrintError(f"Error: {e}\n")
            import traceback
            traceback.print_exc()

    def _preparar_formas(self, doc):
        preparer = ShapePreparer(doc, {
            'deflection': 0.05,
            'simplification': 1.0
        })

        shapes = []
        for obj in self.selected_parts:
            try:
                shape = preparer.prepare_shape(
                    obj,
                    quantity=1,
                    rotation_steps=4,
                    up_direction="Z+"
                )
                shapes.append(shape)
                App.Console.PrintMessage(f"  ✅ {obj.Label}")
            except Exception as e:
                App.Console.PrintMessage(f"  ❌ {obj.Label}: {e}")
        return shapes

    def _leer_parametros(self):
        # Parámetros
        width = self.spin_width.value()
        height = self.spin_height.value()
        spacing = self.spin_spacing.value()
        algo = "Minkowski" if "Minkowski" in self.combo_algo.currentText() else "Physics"
        generations = self.spin_generations.value()
        return width, height, spacing, algo, generations

    def _ejecutar_nesting(self, shapes, width, height, spacing, algo, generations):
        # Ejecutar nesting
        App.Console.PrintMessage(f"\n🔄 Ejecutando nesting ({algo})...")
        App.Console.PrintMessage(f"   Tablero: {width}{SIMBOLO_MULTIPLICAR}{height} mm, Espaciado: {spacing} mm")

        sheets, unplaced, _steps, elapsed = nest(
            parts=shapes,
            width=width,
            height=height,
            rotation_steps=4,
            spacing=spacing,
            simulate=False,
            algorithm=algo,
            generations=generations if algo == "Minkowski" else 1,
            population_size=1,
            gravity_direction=0,
            verbose=True
        )
        return sheets, unplaced, _steps, elapsed

    def _imprimir_resultados(self, sheets, unplaced, elapsed):
        # Resultados
        App.Console.PrintMessage(f"\n✅ Nesting completado en {elapsed:.2f}s")
        App.Console.PrintMessage(f"   Tableros utilizados: {len(sheets)}")
        App.Console.PrintMessage(f"   Piezas no colocadas: {len(unplaced)}")

    def _imprimir_eficiencia(self, sheets):
        for i, sheet in enumerate(sheets):
            efficiency = (sheet.used_area / (sheet.width * sheet.height)) * 100
            App.Console.PrintMessage(f"     Sheet {i+1}: {len(sheet.parts)} piezas, {efficiency:.1f}% utilización")

    def _dibujar_layouts(self, doc, sheets):
        # Dibujar layouts en documento
        App.Console.PrintMessage("\n📐 Dibujando layouts...")
        layout_group = crear_grupo(doc, "NestingLayout")

        for _sheet_idx, sheet in enumerate(sheets):
            sheet.parent_group_name = layout_group.Name
            sheet.draw(doc, {
                'show_bounds': True,
                'add_labels': True,
                'label_height': 25,
                'label_size': 10
            }, parent_group=layout_group)
        return layout_group


def main():
    """Punto de entrada principal."""
    dialog = NestingDialog()
    dialog.exec_()


if __name__ == "__main__":
    main()
