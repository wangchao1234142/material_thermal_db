from __future__ import annotations

import configparser
import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DatabaseConfig:
    host: str
    port: int
    user: str
    password: str
    database: str


def load_database_config(config_path: str | Path = "config.ini") -> DatabaseConfig:
    parser = configparser.ConfigParser()
    _read_config(parser, Path(config_path))
    section = parser["mysql"] if parser.has_section("mysql") else {}

    return DatabaseConfig(
        host=os.getenv("MYSQL_HOST", section.get("host", "127.0.0.1")),
        port=int(os.getenv("MYSQL_PORT", section.get("port", "3306"))),
        user=os.getenv("MYSQL_USER", section.get("user", "root")),
        password=os.getenv("MYSQL_PASSWORD", section.get("password", "")),
        database=os.getenv("MYSQL_DATABASE", section.get("database", "material_thermal_db")),
    )


def _read_config(parser: configparser.ConfigParser, config_path: Path) -> None:
    for encoding in ("utf-8", "utf-8-sig", "mbcs", "gbk"):
        try:
            with config_path.open("r", encoding=encoding) as file:
                parser.read_file(file)
            return
        except FileNotFoundError:
            return
        except UnicodeDecodeError:
            continue
    with config_path.open("r", encoding="utf-8", errors="replace") as file:
        parser.read_file(file)