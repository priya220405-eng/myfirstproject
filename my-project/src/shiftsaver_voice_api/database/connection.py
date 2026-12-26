import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Generator


class Database:
    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)
        if str(self.path) == ":memory:":
            raise ValueError("A persistent SQLite database file is required.")

    def connect(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            descriptor = os.open(
                self.path,
                os.O_CREAT | os.O_EXCL | os.O_RDWR,
                0o600,
            )
        except FileExistsError:
            os.chmod(self.path, 0o600)
        else:
            os.close(descriptor)
        connection = sqlite3.connect(
            str(self.path),
            timeout=5.0,
            isolation_level=None,
        )
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    @contextmanager
    def transaction(
        self, *, immediate: bool = False
    ) -> Generator[sqlite3.Connection, None, None]:
        connection = self.connect()
        try:
            connection.execute("BEGIN IMMEDIATE" if immediate else "BEGIN")
            yield connection
            connection.commit()
        except Exception:
            if connection.in_transaction:
                connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(
        self, *, carecenter_id: str, display_name: str, timezone: str
    ) -> None:
        migration = (
            Path(__file__).parent / "migrations" / "001_initial.sql"
        ).read_text(encoding="utf-8")
        connection = self.connect()
        try:
            connection.executescript(migration)
        finally:
            connection.close()

        with self.transaction(immediate=True) as connection:
            configured = connection.execute(
                "SELECT display_name, timezone FROM carecenters WHERE carecenter_id = ?",
                (carecenter_id,),
            ).fetchone()
            if configured is None:
                connection.execute(
                    """
                    INSERT INTO carecenters (carecenter_id, display_name, timezone)
                    VALUES (?, ?, ?)
                    """,
                    (carecenter_id, display_name, timezone),
                )
            elif (
                configured["display_name"] != display_name
                or configured["timezone"] != timezone
            ):
                raise ValueError(
                    "Configured Carecenter does not match the existing database record."
                )
