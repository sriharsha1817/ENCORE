import sqlite3, os
from contextlib import contextmanager

DB = os.getenv("DB_PATH", "encore.sqlite")


@contextmanager
def database(write=False):
    con = sqlite3.connect(DB, timeout=10)
    con.execute("PRAGMA foreign_keys=ON")
    con.row_factory = sqlite3.Row
    try:
        with con:
            if write:
                con.execute("BEGIN IMMEDIATE")
            yield con
    finally:
        con.close()
