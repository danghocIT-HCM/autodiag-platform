import json
from typing import Any, AsyncGenerator, Dict, List, Optional, Set
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from app.core.config import settings

engine = create_async_engine(settings.DATABASE_URL, pool_pre_ping=True, echo=False)
AsyncSessionLocal = async_sessionmaker(
    bind=engine, class_=AsyncSession, expire_on_commit=False
)

_TABLE_SCHEMA_CACHE: Dict[str, Dict[str, Dict[str, str]]] = {}


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session


async def load_schema_metadata() -> None:
    """Đọc tên cột và kiểu dữ liệu thực tế của 7 bảng trong PostgreSQL."""
    query = text(
        """
        SELECT table_name, column_name, data_type, udt_name
        FROM information_schema.columns
        WHERE table_schema = 'public'
        """
    )
    async with engine.begin() as conn:
        result = await conn.execute(query)
        cache: Dict[str, Dict[str, Dict[str, str]]] = {}
        for table_name, column_name, data_type, udt_name in result.fetchall():
            cache.setdefault(table_name, {})[column_name] = {
                "data_type": data_type,
                "udt_name": udt_name,
            }
        _TABLE_SCHEMA_CACHE.clear()
        _TABLE_SCHEMA_CACHE.update(cache)


def get_table_columns(table_name: str) -> Set[str]:
    return set(_TABLE_SCHEMA_CACHE.get(table_name, {}).keys())


def _coerce_value(value: Any, col_info: Dict[str, str]) -> Any:
    """Ép kiểu giá trị Python cho khớp chính xác với kiểu cột của PostgreSQL/asyncpg."""
    udt = col_info.get("udt_name", "")

    if udt in ("int2", "int4", "int8"):
        if isinstance(value, str) and value.strip().lstrip("-").isdigit():
            return int(value.strip())
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return int(value)

    if udt in ("float4", "float8", "numeric"):
        if isinstance(value, (int, float, str)) and not isinstance(value, bool):
            try:
                return float(value)
            except ValueError:
                pass

    if udt == "bool":
        if isinstance(value, str):
            return value.strip().lower() in ("true", "1", "yes", "t")
        return bool(value)

    # Cột mảng PostgreSQL (TEXT[], VARCHAR[], INT[]...)
    if udt.startswith("_"):
        if isinstance(value, list):
            if udt in ("_int2", "_int4", "_int8"):
                return [int(x) for x in value]
            return [str(x) for x in value]
        if isinstance(value, str):
            return [value]

    # Cột JSON / JSONB
    if udt in ("jsonb", "json") or isinstance(value, (dict, list)):
        if isinstance(value, (dict, list)):
            return json.dumps(value, ensure_ascii=False)

    return value


async def dynamic_insert(
    db: AsyncSession,
    table_name: str,
    payload: Dict[str, Any],
    aliases: Optional[Dict[str, List[str]]] = None,
) -> Dict[str, Any]:
    """Chèn bản ghi an toàn: tự động ánh xạ tên cột tương đương và ép kiểu dữ liệu."""
    if not _TABLE_SCHEMA_CACHE:
        await load_schema_metadata()

    table_meta = _TABLE_SCHEMA_CACHE.get(table_name, {})
    aliases = aliases or {}
    filtered: Dict[str, Any] = {}
    placeholders: List[str] = []

    for key, value in payload.items():
        if value is None:
            continue
        target_col = None
        if key in table_meta:
            target_col = key
        else:
            for alt in aliases.get(key, []):
                if alt in table_meta:
                    target_col = alt
                    break

        if target_col and target_col not in filtered:
            col_info = table_meta[target_col]
            filtered[target_col] = _coerce_value(value, col_info)
            if col_info.get("udt_name") in ("jsonb", "json"):
                placeholders.append(f"CAST(:{target_col} AS {col_info['udt_name']})")
            else:
                placeholders.append(f":{target_col}")

    if not filtered:
        raise ValueError(f"Không tìm thấy cột hợp lệ để chèn vào bảng '{table_name}'.")

    cols_sql = ", ".join(filtered.keys())
    params_sql = ", ".join(placeholders)
    stmt = text(f"INSERT INTO {table_name} ({cols_sql}) VALUES ({params_sql}) RETURNING *")
    result = await db.execute(stmt, filtered)
    await db.commit()
    row = result.fetchone()
    return dict(row._mapping) if row else filtered