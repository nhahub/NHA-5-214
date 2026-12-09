
from sqlalchemy import text, inspect
from backend.db import engine


print("=" * 55)
print("          VOICE WAITER - DATABASE AUDIT")
print("=" * 55)


try:
    with engine.connect() as connection:

        # 1. Connection status
        print("\n[1] DATABASE CONNECTION")
        print("-" * 40)

        print("Status: Connected successfully")

        # 2. Database identity
        print("\n[2] DATABASE IDENTITY")
        print("-" * 40)

        database_name = connection.execute(
            text("SELECT DATABASE()")
        ).scalar()

        server_name = connection.execute(
            text("SELECT @@hostname")
        ).scalar()

        server_port = connection.execute(
            text("SELECT @@port")
        ).scalar()

        print("Database:", database_name)
        print("Server:", server_name)
        print("Port:", server_port)

        # 3. Database tables
        print("\n[3] DATABASE TABLES")
        print("-" * 40)

        inspector = inspect(engine)
        tables = inspector.get_table_names()

        if not tables:
            print("No tables found.")

        for table in tables:

            print(f"\nTable: {table}")

            columns = inspector.get_columns(table)

            for column in columns:
                print(
                    f"  - {column['name']}: {column['type']}"
                )

            safe_table = table.replace("`", "``")

            count = connection.execute(
                text(f"SELECT COUNT(*) FROM `{safe_table}`")
            ).scalar()

            print("  Records:", count)

        # 4. Menu service
        print("\n[4] MENU SERVICE")
        print("-" * 40)

        from backend.menu_service import get_all_meals

        meals = get_all_meals()

        print("Service: Working")
        print("Meals returned:", len(meals))

        if meals:
            print("\nAvailable menu records:")

            for meal in meals:
                print(
                    f"- {meal['name']} | "
                    f"Price: {meal['price']} | "
                    f"Available: {meal['is_available']}"
                )
        else:
            print("Menu is currently empty.")

        # 5. Final result
        print("\n[5] AUDIT RESULT")
        print("-" * 40)

        print("Database connection: OK")
        print("Database inspection: OK")
        print("Menu service: OK")

        print("\nAudit completed successfully.")

except Exception as error:

    print("\n[ERROR]")
    print("-" * 40)

    print("Type:", type(error).__name__)
    print("Message:", error)


print("\n" + "=" * 55)
print("                 END OF AUDIT")
print("=" * 55)
