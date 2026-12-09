
from pathlib import Path
import sqlparse

from backend.db import engine


BASE_DIR = Path(__file__).resolve().parent
SQL_FILE = BASE_DIR / "bremer_menu_database.sql"


def import_menu():

    print("Starting menu import...")

    if not SQL_FILE.exists():
        print("SQL file not found:")
        print(SQL_FILE)
        return

    sql_code = SQL_FILE.read_text(encoding="utf-8")

    statements = [
        statement.strip()
        for statement in sqlparse.split(sql_code)
        if statement.strip()
    ]

    try:
        with engine.connect() as connection:
            database = connection.exec_driver_sql(
                "SELECT DATABASE()"
            ).scalar()

        print("Connected database:", database)

        if database != "bremer_ai":
            print("ERROR: Wrong database!")
            print("Expected: bremer_ai")
            return

        with engine.begin() as connection:
            for index, statement in enumerate(statements, start=1):
                connection.exec_driver_sql(statement)
                print(f"Executed {index}/{len(statements)}")

        print("\nMenu imported successfully!")

    except Exception as error:
        print("\nIMPORT FAILED!")
        print(error)


if __name__ == "__main__":
    import_menu()
