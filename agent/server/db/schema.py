from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

from .clock import utc_now
from .entity import ENTITIES, Column, Entity, Index
from .pool import ConnectionPool

VERSION_DDL = """
CREATE TABLE IF NOT EXISTS schema_versions (
  id TINYINT NOT NULL,
  checksum CHAR(64) NOT NULL,
  entity_count INT NOT NULL,
  applied_at DATETIME(6) NOT NULL,
  PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
"""


class SchemaError(RuntimeError):
    pass


@dataclass
class SchemaReport:
    checksum: str
    changed: bool = False
    created_tables: list[str] = field(default_factory=list)
    added_columns: list[tuple[str, str]] = field(default_factory=list)
    added_indexes: list[str] = field(default_factory=list)
    added_foreign_keys: list[str] = field(default_factory=list)
    manual: list[str] = field(default_factory=list)

    def summary(self) -> str:
        parts = [f"checksum={self.checksum[:12]}"]
        if self.created_tables:
            parts.append("tables=" + ",".join(self.created_tables))
        if self.added_columns:
            parts.append("columns=" + ",".join(f"{table}.{name}" for table, name in self.added_columns))
        if self.added_indexes:
            parts.append("indexes=" + ",".join(self.added_indexes))
        if self.added_foreign_keys:
            parts.append("foreign_keys=" + ",".join(self.added_foreign_keys))
        if self.manual:
            parts.append("manual=" + ";".join(self.manual))
        return " ".join(parts)


def validate_entity(entity: type[Entity]) -> None:
    table = entity.__table__
    if not table:
        raise SchemaError(f"{entity.__name__} 缺少 __table__")
    if not entity.__columns__:
        raise SchemaError(f"{table} 缺少列定义")
    columns = entity.column_map()
    if len(columns) != len(entity.__columns__):
        raise SchemaError(f"{table} 存在重名列")
    if not entity.primary_key():
        raise SchemaError(f"{table} 缺少主键")
    fields = set(entity.field_names())
    if fields != set(columns):
        missing_in_class = set(columns) - fields
        missing_in_meta = fields - set(columns)
        raise SchemaError(
            f"{table} 字段与列定义不一致: 类缺少 {sorted(missing_in_class)}, 元数据缺少 {sorted(missing_in_meta)}"
        )
    for column in entity.__columns__:
        if column.auto_increment and not column.primary_key:
            raise SchemaError(f"{table}.{column.name} 自增列必须是主键")
    for index in entity.__indexes__:
        unknown = [name for name in index.columns if name not in columns]
        if unknown:
            raise SchemaError(f"{table} 索引 {index.name} 引用未知列 {unknown}")


def validate_all(entities: tuple[type[Entity], ...] = ENTITIES) -> None:
    seen_tables: set[str] = set()
    for entity in entities:
        validate_entity(entity)
        if entity.__table__ in seen_tables:
            raise SchemaError(f"表名重复: {entity.__table__}")
        seen_tables.add(entity.__table__)
        for column in entity.__columns__:
            if column.references:
                target = column.references.split("(")[0]
                if target not in seen_tables and target not in {item.__table__ for item in entities}:
                    raise SchemaError(f"{entity.__table__}.{column.name} 引用未知表 {target}")


def column_clause(column: Column) -> str:
    parts = [column.quoted, column.sql_type]
    if column.auto_increment:
        parts.append("NOT NULL")
        parts.append("AUTO_INCREMENT")
    elif column.nullable:
        parts.append("NULL")
    else:
        parts.append("NOT NULL")
    if column.default is not None:
        parts.append(f"DEFAULT {column.default}")
    return " ".join(parts)


def table_constraints(entity: type[Entity]) -> list[str]:
    items: list[str] = []
    primary = entity.primary_key()
    if len(primary) == 1:
        items.append(f"PRIMARY KEY ({primary[0].quoted})")
    else:
        items.append("PRIMARY KEY (" + ", ".join(column.quoted for column in primary) + ")")
    for column in entity.__columns__:
        if column.unique and not column.primary_key:
            items.append(f"UNIQUE KEY `uk_{entity.__table__}_{column.name}` ({column.quoted})")
        elif column.index and not column.primary_key:
            items.append(f"KEY `idx_{entity.__table__}_{column.name}` ({column.quoted})")
    for index in entity.__indexes__:
        prefix = "UNIQUE KEY" if index.unique else "KEY"
        columns = ", ".join(f"`{name}`" for name in index.columns)
        items.append(f"{prefix} `{index.name}` ({columns})")
    for column in entity.__columns__:
        if column.references:
            action = column.on_delete or "RESTRICT"
            items.append(
                f"CONSTRAINT `fk_{entity.__table__}_{column.name}` FOREIGN KEY ({column.quoted}) "
                f"REFERENCES {column.references} ON DELETE {action}"
            )
    return items


def create_table_sql(entity: type[Entity]) -> str:
    rows = [column_clause(column) for column in entity.__columns__]
    rows.extend(table_constraints(entity))
    body = ",\n  ".join(rows)
    return (
        f"CREATE TABLE IF NOT EXISTS `{entity.__table__}` (\n  {body}\n) "
        "ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci"
    )


def create_index_sql(entity: type[Entity], index: Index) -> str:
    prefix = "CREATE UNIQUE INDEX" if index.unique else "CREATE INDEX"
    columns = ", ".join(f"`{name}`" for name in index.columns)
    return f"{prefix} `{index.name}` ON `{entity.__table__}` ({columns})"


def schema_checksum(entities: tuple[type[Entity], ...] = ENTITIES) -> str:
    digest = hashlib.sha256()
    for entity in entities:
        digest.update(entity.__table__.encode("utf-8"))
        for column in entity.__columns__:
            digest.update(column.signature().encode("utf-8"))
        for index in entity.__indexes__:
            digest.update(index.signature().encode("utf-8"))
    return digest.hexdigest()


class SchemaManager:
    def __init__(self, pool: ConnectionPool, entities: tuple[type[Entity], ...] = ENTITIES):
        self.pool = pool
        self.entities = entities
        validate_all(entities)

    def checksum(self) -> str:
        return schema_checksum(self.entities)

    def current_checksum(self) -> str | None:
        with self.pool.connection() as conn:
            conn.execute(VERSION_DDL)
            row = conn.fetch_one("SELECT checksum FROM schema_versions WHERE id = 1")
        return str(row["checksum"]) if row else None

    def sync(self) -> SchemaReport:
        digest = self.checksum()
        report = SchemaReport(checksum=digest)
        with self.pool.connection() as conn:
            conn.execute(VERSION_DDL)
            row = conn.fetch_one("SELECT checksum FROM schema_versions WHERE id = 1")
            current = str(row["checksum"]) if row else None
            if current == digest:
                return report
            tables = {
                item["TABLE_NAME"]
                for item in conn.fetch_all(
                    "SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA = DATABASE()"
                )
            }
            for entity in self.entities:
                if entity.__table__ not in tables:
                    conn.execute(create_table_sql(entity))
                    report.created_tables.append(entity.__table__)
                    tables.add(entity.__table__)
                self._add_columns(conn, entity, report)
                self._add_indexes(conn, entity, report)
                self._add_foreign_keys(conn, entity, report)
            conn.execute(
                """INSERT INTO schema_versions(id, checksum, entity_count, applied_at)
                   VALUES (1, %s, %s, %s)
                   ON DUPLICATE KEY UPDATE checksum = VALUES(checksum),
                     entity_count = VALUES(entity_count), applied_at = VALUES(applied_at)""",
                (digest, len(self.entities), utc_now()),
            )
            report.changed = True
        return report

    def _add_columns(self, conn, entity: type[Entity], report: SchemaReport) -> None:
        existing = {
            item["COLUMN_NAME"]
            for item in conn.fetch_all(
                "SELECT COLUMN_NAME FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s",
                (entity.__table__,),
            )
        }
        for column in entity.__columns__:
            if column.name in existing:
                continue
            if column.primary_key or column.auto_increment:
                report.manual.append(f"{entity.__table__}.{column.name} 主键或自增列无法在线追加")
                continue
            clause = column_clause(column)
            if not column.nullable and column.default is None:
                clause = f"{column.quoted} {column.sql_type} NULL"
                report.manual.append(f"{entity.__table__}.{column.name} 非空且无默认值，已按可空追加")
            conn.execute(f"ALTER TABLE `{entity.__table__}` ADD COLUMN {clause}")
            report.added_columns.append((entity.__table__, column.name))

    def _add_indexes(self, conn, entity: type[Entity], report: SchemaReport) -> None:
        existing = {
            item["INDEX_NAME"]
            for item in conn.fetch_all(
                "SELECT DISTINCT INDEX_NAME FROM information_schema.STATISTICS "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s",
                (entity.__table__,),
            )
        }
        for index in entity.__indexes__:
            if index.name in existing:
                continue
            conn.execute(create_index_sql(entity, index))
            report.added_indexes.append(f"{entity.__table__}.{index.name}")

    def _add_foreign_keys(self, conn, entity: type[Entity], report: SchemaReport) -> None:
        existing = {
            str(item["CONSTRAINT_NAME"])
            for item in conn.fetch_all(
                "SELECT CONSTRAINT_NAME FROM information_schema.KEY_COLUMN_USAGE "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s AND REFERENCED_TABLE_NAME IS NOT NULL",
                (entity.__table__,),
            )
        }
        for column in entity.__columns__:
            if not column.references:
                continue
            name = f"fk_{entity.__table__}_{column.name}"
            if name in existing:
                continue
            target_table, target_column = column.references.split("(")
            target_column = target_column.rstrip(")")
            action = column.on_delete or "RESTRICT"
            if action == "SET NULL" and column.nullable:
                conn.execute(
                    f"UPDATE `{entity.__table__}` SET {column.quoted} = NULL "
                    f"WHERE {column.quoted} IS NOT NULL AND {column.quoted} NOT IN "
                    f"(SELECT `{target_column}` FROM `{target_table}`)"
                )
            else:
                conn.execute(
                    f"DELETE FROM `{entity.__table__}` WHERE {column.quoted} IS NOT NULL "
                    f"AND {column.quoted} NOT IN (SELECT `{target_column}` FROM `{target_table}`)"
                )
            conn.execute(
                f"ALTER TABLE `{entity.__table__}` ADD CONSTRAINT `{name}` "
                f"FOREIGN KEY ({column.quoted}) REFERENCES `{target_table}` (`{target_column}`) "
                f"ON DELETE {action}"
            )
            report.added_foreign_keys.append(f"{entity.__table__}.{column.name}")
