from contextlib import contextmanager
from collections.abc import Iterator
import psycopg
from psycopg.rows import dict_row
from .config import settings

@contextmanager
def user_connection(user_id: str) -> Iterator[psycopg.Connection]:
    # Identity is derived from a verified JWT, never request parameters.
    with psycopg.connect(settings.database_url, row_factory=dict_row) as conn:
        with conn.transaction():
            conn.execute("select set_config('app.user_id', %s, true)", (user_id,))
            yield conn
