
import sqlite3

DATABASE_NAME = "database/resume.db"


def get_connection(database_name=None):
    connection = sqlite3.connect(
        database_name or DATABASE_NAME
    )

    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection
