from app.db.turso import get_connection


def migrate():
    connection = get_connection()

    try:
        # Add evidence classification
        connection.execute("""
            ALTER TABLE opportunities
            ADD COLUMN evidence_level TEXT
            NOT NULL
            DEFAULT 'UNKNOWN'
        """)

        # Add internal verification reference
        connection.execute("""
            ALTER TABLE opportunities
            ADD COLUMN verification_link TEXT
        """)

        connection.commit()

        # Verify
        rows = connection.execute(
            "PRAGMA table_info(opportunities)"
        ).fetchall()

        print("Updated opportunities schema:")
        for row in rows:
            print(row)

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    migrate()