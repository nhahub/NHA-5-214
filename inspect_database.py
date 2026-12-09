from sqlalchemy import inspect
from backend.db import engine

inspector = inspect(engine)

print("\nDATABASE TABLES:\n")

for table_name in inspector.get_table_names():

    print(f"\nTable: {table_name}")

    columns = inspector.get_columns(table_name)

    for column in columns:
        print(
            f"  - {column['name']} "
            f"| Type: {column['type']}"
        )