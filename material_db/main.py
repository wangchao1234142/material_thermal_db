from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, TypeVar

from mysql.connector import Error as MySQLError
from PySide6.QtCore import QFile, Qt
from PySide6.QtWidgets import (
    QApplication,
    QHeaderView,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QPlainTextEdit,
    QTableWidget,
    QTableWidgetItem,
    QWidget,
)
from PySide6.QtUiTools import QUiLoader

from .config import load_database_config
from .repository import PROPERTY_COLUMNS, MaterialRepository


PROPERTY_HEADERS = [
    "温度(°C)",
    "密度(kg/m3)",
    "导热系数(W/mK)",
    "比热容(J/kgK)",
    "热扩散率(m2/s)",
    "线膨胀系数(1/K)",
    "来源",
]

WidgetT = TypeVar("WidgetT", bound=QWidget)


class MainWindow(QMainWindow):
    def __init__(self, repository: MaterialRepository):
        super().__init__()
        self.repository = repository
        self.current_material_id: int | None = None
        self.setWindowTitle("材料热物性数据库")
        self.resize(1180, 720)

        self._load_ui()
        self._connect_signals()
        self.refresh_materials()

    def _load_ui(self) -> None:
        ui_path = Path(__file__).with_name("main_window.ui")
        ui_file = QFile(str(ui_path))
        if not ui_file.open(QFile.OpenModeFlag.ReadOnly):
            raise RuntimeError(f"无法打开界面文件: {ui_path}")

        loader = QUiLoader()
        central_widget = loader.load(ui_file, self)
        ui_file.close()
        if central_widget is None:
            raise RuntimeError(f"加载界面失败: {loader.errorString()}")
        self.setCentralWidget(central_widget)

        self.init_database_button = self._require_widget(QPushButton, "initDatabaseButton")
        self.new_material_button = self._require_widget(QPushButton, "newMaterialButton")
        self.save_button = self._require_widget(QPushButton, "saveButton")
        self.delete_material_button = self._require_widget(QPushButton, "deleteMaterialButton")
        self.add_property_button = self._require_widget(QPushButton, "addPropertyButton")
        self.remove_property_button = self._require_widget(QPushButton, "removePropertyButton")
        self.search_edit = self._require_widget(QLineEdit, "searchEdit")
        self.material_list = self._require_widget(QListWidget, "materialList")
        self.name_edit = self._require_widget(QLineEdit, "nameEdit")
        self.grade_edit = self._require_widget(QLineEdit, "gradeEdit")
        self.category_edit = self._require_widget(QLineEdit, "categoryEdit")
        self.supplier_edit = self._require_widget(QLineEdit, "supplierEdit")
        self.note_edit = self._require_widget(QPlainTextEdit, "noteEdit")
        self.property_table = self._require_widget(QTableWidget, "propertyTable")

        self.property_table.setColumnCount(len(PROPERTY_HEADERS))
        self.property_table.setHorizontalHeaderLabels(PROPERTY_HEADERS)
        self.property_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.property_table.verticalHeader().setVisible(False)
        self.property_table.setAlternatingRowColors(True)

    def _require_widget(self, widget_type: type[WidgetT], object_name: str) -> WidgetT:
        widget = self.findChild(widget_type, object_name)
        if widget is None:
            raise RuntimeError(f"界面文件缺少控件: {object_name}")
        return widget

    def _connect_signals(self) -> None:
        self.init_database_button.clicked.connect(self.initialize_database)
        self.new_material_button.clicked.connect(self.new_material)
        self.save_button.clicked.connect(self.save_material)
        self.delete_material_button.clicked.connect(self.delete_material)
        self.add_property_button.clicked.connect(self.add_property_row)
        self.remove_property_button.clicked.connect(self.remove_selected_property_rows)
        self.search_edit.textChanged.connect(self.refresh_materials)
        self.material_list.currentItemChanged.connect(self.on_material_selected)

    def initialize_database(self) -> None:
        schema = Path(__file__).resolve().parents[1] / "sql" / "schema.sql"
        try:
            self.repository.initialize_schema(schema)
        except MySQLError as exc:
            self.show_error("初始化数据库失败", exc)
            return
        QMessageBox.information(self, "完成", "数据库表结构已初始化。")
        self.refresh_materials()

    def refresh_materials(self) -> None:
        selected_id = self.current_material_id
        try:
            materials = self.repository.list_materials(self.search_edit.text())
        except MySQLError as exc:
            self.material_list.clear()
            self.show_error("读取材料列表失败", exc)
            return

        self.material_list.blockSignals(True)
        self.material_list.clear()
        for material in materials:
            label = material["name"]
            if material.get("grade"):
                label += f" / {material['grade']}"
            if material.get("category"):
                label += f" ({material['category']})"
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, material["id"])
            self.material_list.addItem(item)
            if selected_id == material["id"]:
                self.material_list.setCurrentItem(item)
        self.material_list.blockSignals(False)

    def new_material(self) -> None:
        self.current_material_id = None
        self.material_list.clearSelection()
        self.name_edit.clear()
        self.grade_edit.clear()
        self.category_edit.clear()
        self.supplier_edit.clear()
        self.note_edit.clear()
        self.property_table.setRowCount(0)
        self.name_edit.setFocus()

    def on_material_selected(self, current: QListWidgetItem | None) -> None:
        if current is None:
            return
        material_id = int(current.data(Qt.ItemDataRole.UserRole))
        self.load_material(material_id)

    def load_material(self, material_id: int) -> None:
        try:
            material = self.repository.get_material(material_id)
            properties = self.repository.list_properties(material_id)
        except MySQLError as exc:
            self.show_error("读取材料详情失败", exc)
            return
        if not material:
            return
        self.current_material_id = material_id
        self.name_edit.setText(material.get("name") or "")
        self.grade_edit.setText(material.get("grade") or "")
        self.category_edit.setText(material.get("category") or "")
        self.supplier_edit.setText(material.get("supplier") or "")
        self.note_edit.setPlainText(material.get("note") or "")
        self.load_properties_into_table(properties)

    def load_properties_into_table(self, properties: list[dict[str, Any]]) -> None:
        self.property_table.setRowCount(0)
        for row_data in properties:
            row = self.property_table.rowCount()
            self.property_table.insertRow(row)
            for column_index, column_name in enumerate(PROPERTY_COLUMNS):
                value = row_data.get(column_name)
                self.property_table.setItem(row, column_index, QTableWidgetItem("" if value is None else str(value)))

    def add_property_row(self) -> None:
        row = self.property_table.rowCount()
        self.property_table.insertRow(row)
        self.property_table.setCurrentCell(row, 0)

    def remove_selected_property_rows(self) -> None:
        rows = sorted({index.row() for index in self.property_table.selectedIndexes()}, reverse=True)
        for row in rows:
            self.property_table.removeRow(row)

    def save_material(self) -> None:
        name = self.name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "缺少信息", "材料名称不能为空。")
            return

        data = {
            "id": self.current_material_id,
            "name": name,
            "grade": self.grade_edit.text(),
            "category": self.category_edit.text(),
            "supplier": self.supplier_edit.text(),
            "note": self.note_edit.toPlainText(),
        }
        try:
            material_id = self.repository.save_material(data)
            self.repository.replace_properties(material_id, self.collect_property_rows())
        except (MySQLError, ValueError) as exc:
            self.show_error("保存失败", exc)
            return

        self.current_material_id = material_id
        self.refresh_materials()
        QMessageBox.information(self, "完成", "材料及热物性数据已保存。")

    def delete_material(self) -> None:
        if self.current_material_id is None:
            return
        reply = QMessageBox.question(self, "确认删除", "确定删除当前材料及其全部热物性数据？")
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            self.repository.delete_material(self.current_material_id)
        except MySQLError as exc:
            self.show_error("删除失败", exc)
            return
        self.new_material()
        self.refresh_materials()

    def collect_property_rows(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for row_index in range(self.property_table.rowCount()):
            row: dict[str, Any] = {}
            has_value = False
            for column_index, column_name in enumerate(PROPERTY_COLUMNS):
                item = self.property_table.item(row_index, column_index)
                text = item.text().strip() if item else ""
                if text:
                    has_value = True
                row[column_name] = text
            if not has_value:
                continue
            if not row["temperature_c"]:
                raise ValueError(f"第 {row_index + 1} 行缺少温度。")
            rows.append(row)
        return rows

    def show_error(self, title: str, error: Exception) -> None:
        QMessageBox.critical(self, title, str(error))


def main() -> int:
    app = QApplication(sys.argv)
    repository = MaterialRepository(load_database_config())
    window = MainWindow(repository)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())