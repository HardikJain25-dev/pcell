import os

import libsql
from dotenv import load_dotenv


load_dotenv()


TURSO_STATS_DATABASE_URL = os.getenv(
    "TURSO_STATS_DATABASE_URL"
)

TURSO_STATS_AUTH_TOKEN = os.getenv(
    "TURSO_STATS_AUTH_TOKEN"
)


if not TURSO_STATS_DATABASE_URL:
    raise RuntimeError(
        "TURSO_STATS_DATABASE_URL is not set."
    )


if not TURSO_STATS_AUTH_TOKEN:
    raise RuntimeError(
        "TURSO_STATS_AUTH_TOKEN is not set."
    )


def get_connection():
    """
    Create a direct connection to the remote Turso database.
    """

    return libsql.connect(
        database=TURSO_STATS_DATABASE_URL,
        auth_token=TURSO_STATS_AUTH_TOKEN,
    )


def execute(query: str, args=None):
    """
    Execute a SQL query against Turso.
    """

    connection = get_connection()

    try:
        cursor = connection.execute(
            query,
            args or (),
        )

        return cursor.fetchall()

    finally:
        connection.close()