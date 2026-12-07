from __future__ import annotations

import json
from dataclasses import dataclass, fields
from typing import Any, ClassVar, TypeVar

T = TypeVar("T", bound="Entity")


@dataclass(frozen=True)
class Column:
    name: str
    sql_type: str
    nullable: bool = False
    primary_key: bool = False
    auto_increment: bool = False
    default: str | None = None
    index: bool = False
    unique: bool = False
    references: str | None = None
    on_delete: str | None = None
    json_column: bool = False

    @property
    def quoted(self) -> str:
        return f"`{self.name}`"

    def signature(self) -> str:
        return "|".join(
            [
                self.name,
                self.sql_type,
                str(int(self.nullable)),
                str(int(self.primary_key)),
                str(int(self.auto_increment)),
                self.default or "",
                str(int(self.index)),
                str(int(self.unique)),
                self.references or "",
                self.on_delete or "",
            ]
        )


@dataclass(frozen=True)
class Index:
    name: str
    columns: tuple[str, ...]
    unique: bool = False

    def signature(self) -> str:
        return f"{self.name}|{','.join(self.columns)}|{int(self.unique)}"


class Entity:
    """表定义的唯一来源：列配置、索引、约束都由子类声明，DDL 由此派生。"""

    __table__: ClassVar[str] = ""
    __columns__: ClassVar[tuple[Column, ...]] = ()
    __indexes__: ClassVar[tuple[Index, ...]] = ()

    @classmethod
    def column_map(cls) -> dict[str, Column]:
        return {column.name: column for column in cls.__columns__}

    @classmethod
    def primary_key(cls) -> tuple[Column, ...]:
        return tuple(column for column in cls.__columns__ if column.primary_key)

    @classmethod
    def auto_increment_column(cls) -> Column | None:
        for column in cls.__columns__:
            if column.auto_increment:
                return column
        return None

    @classmethod
    def field_names(cls) -> tuple[str, ...]:
        return tuple(field.name for field in fields(cls))

    @classmethod
    def from_row(cls: type[T], row: dict[str, Any]) -> T:
        columns = cls.column_map()
        data: dict[str, Any] = {}
        for field in fields(cls):
            value = row.get(field.name)
            column = columns.get(field.name)
            if column and column.json_column and isinstance(value, str):
                value = json.loads(value) if value else None
            if column and column.sql_type.upper().startswith("TINYINT(1)") and value is not None:
                value = bool(value)
            data[field.name] = value
        return cls(**data)

    def to_row(self) -> dict[str, Any]:
        columns = type(self).column_map()
        data: dict[str, Any] = {}
        for field in fields(self):
            value = getattr(self, field.name)
            column = columns.get(field.name)
            if column and column.json_column and value is not None:
                value = json.dumps(value, ensure_ascii=False)
            data[field.name] = value
        return data

    def signature(self) -> str:
        return f"{type(self).__table__}[{','.join(column.signature() for column in type(self).__columns__)}]"
