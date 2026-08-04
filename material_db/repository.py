from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any

import mysql.connector
from mysql.connector import MySQLConnection

from .config import DatabaseConfig


PROPERTY_COLUMNS = (
    "temperature_c",
    "density_kg_m3",
    "thermal_conductivity_w_mk",
    "specific_heat_j_kgk",
    "thermal_diffusivity_m2_s",
    "linear_expansion_1_k",
    "source",
)


class MaterialRepository:
    def __init__(self, config: DatabaseConfig):
        self.config = config

    def _connect(self, include_database: bool = True) -> MySQLConnection:
        kwargs: dict[str, Any] = {
            "host": self.config.host,
            "port": self.config.port,
            "user": self.config.user,
            "password": self.config.password,
            "charset": "utf8mb4",
            "use_unicode": True,
        }
        if include_database:
            kwargs["database"] = self.config.database
        return mysql.connector.connect(**kwargs)

    def initialize_schema(self, schema_path: Path) -> None:
        sql = schema_path.read_text(encoding="utf-8")
        with self._connect(include_database=False) as conn:
            cursor = conn.cursor()
            for statement in _split_sql_statements(sql):
                cursor.execute(statement)
            conn.commit()

    def list_materials(self, keyword: str = "") -> list[dict[str, Any]]:
        keyword = keyword.strip()
        query = """
            SELECT id, name, grade, category, supplier, note
            FROM materials
        """
        params: tuple[Any, ...] = ()
        if keyword:
            like = f"%{keyword}%"
            query += """
                WHERE name LIKE %s OR grade LIKE %s OR category LIKE %s OR supplier LIKE %s
            """
            params = (like, like, like, like)
        query += " ORDER BY name, grade"

        with self._connect() as conn:
            cursor = conn.cursor(dictionary=True)
            cursor.execute(query, params)
            return list(cursor.fetchall())

    def get_material(self, material_id: int) -> dict[str, Any] | None:
        with self._connect() as conn:
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT id, name, grade, category, supplier, note
                FROM materials
                WHERE id = %s
                """,
                (material_id,),
            )
            return cursor.fetchone()

    def save_material(self, data: dict[str, Any]) -> int:
        fields = ("name", "grade", "category", "supplier", "note")
        values = tuple(_empty_to_none(data.get(field)) for field in fields)
        material_id = data.get("id")

        with self._connect() as conn:
            cursor = conn.cursor()
            if material_id:
                cursor.execute(
                    """
                    UPDATE materials
                    SET name = %s, grade = %s, category = %s, supplier = %s, note = %s
                    WHERE id = %s
                    """,
                    (*values, material_id),
                )
                result_id = int(material_id)
            else:
                cursor.execute(
                    """
                    INSERT INTO materials (name, grade, category, supplier, note)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    values,
                )
                result_id = int(cursor.lastrowid)
            conn.commit()
            return result_id

    def delete_material(self, material_id: int) -> None:
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM materials WHERE id = %s", (material_id,))
            conn.commit()

    def list_properties(self, material_id: int) -> list[dict[str, Any]]:
        with self._connect() as conn:
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                f"""
                SELECT id, {", ".join(PROPERTY_COLUMNS)}
                FROM thermal_properties
                WHERE material_id = %s
                ORDER BY temperature_c
                """,
                (material_id,),
            )
            return list(cursor.fetchall())

    def replace_properties(self, material_id: int, rows: list[dict[str, Any]]) -> None:
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM thermal_properties WHERE material_id = %s", (material_id,))
            if rows:
                placeholders = ", ".join(["%s"] * (len(PROPERTY_COLUMNS) + 1))
                cursor.executemany(
                    f"""
                    INSERT INTO thermal_properties (material_id, {", ".join(PROPERTY_COLUMNS)})
                    VALUES ({placeholders})
                    """,
                    [
                        (material_id, *(_empty_to_none(row.get(column)) for column in PROPERTY_COLUMNS))
                        for row in rows
                    ],
                )
            conn.commit()


def _empty_to_none(value: Any) -> Any:
    if isinstance(value, str):
        value = value.strip()
        return value if value else None
    if isinstance(value, Decimal):
        return value
    return value


def _split_sql_statements(sql: str) -> list[str]:
    statements: list[str] = []
    current: list[str] = []
    quote: str | None = None
    escaped = False

    for char in sql:
        current.append(char)
        if escaped:
            escaped = False
            continue
        if char == "\\" and quote:
            escaped = True
            continue
        if char in {"'", '"', "`"}:
            quote = None if quote == char else char if quote is None else quote
            continue
        if char == ";" and quote is None:
            statement = "".join(current).strip().rstrip(";").strip()
            if statement:
                statements.append(statement)
            current = []

    tail = "".join(current).strip()
    if tail:
        statements.append(tail)
    return statements
