
from sqlalchemy import text, inspect
from backend.db import engine
import traceback

print("=" * 50)
print("       BREMER DATABASE CONNECTION TEST")
print("=" * 50)

try:
    with engine.connect() as connection:

        print("\nConnection: SUCCESS")

        database = connection.execute(
            text("SELECT DATABASE()")
        ).scalar()

        print("Database:", database)

        print("\nTABLES")
        print("-" * 40)

        inspector = inspect(engine)

        for table in inspector.get_table_names():
            count = connection.execute(
                text(f"SELECT COUNT(*) FROM `{table}`")
            ).scalar()

            print(f"{table}: {count} records")

        print("\nTest completed successfully.")

except Exception as error:

    print("\nCONNECTION FAILED")
    print("Error type:", type(error).__name__)
    print("Error message:", str(error))

    print("\nFULL ERROR DETAILS:")
    traceback.print_exc()

print("=" * 50)
