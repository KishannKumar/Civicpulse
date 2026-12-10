
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg.conninfo import conninfo_to_dict


# Locate the .env file in the CivicPulse project root
PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(ENV_FILE, override=False)


def get_connection():
    """
    Establish and return a PostgreSQL database connection.
    """

    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        raise psycopg.OperationalError("DATABASE_URL is not configured.")

    # Preserve the platform-provided TLS and other connection options.
    try:
        options = conninfo_to_dict(database_url)
    except psycopg.ProgrammingError:
        raise psycopg.OperationalError("DATABASE_URL is not a valid PostgreSQL connection string.") from None
    options.setdefault('connect_timeout', '5')
    return psycopg.connect(**options)


def test_connection():
    """
    Test the PostgreSQL connection and return database information.
    """

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    current_database(),
                    current_user,
                    version();
                """
            )

            result = cursor.fetchone()

    return {
        "database": result[0],
        "user": result[1],
        "version": result[2]
    }
