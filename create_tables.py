from backend.db import engine
from sqlalchemy import text

def create_menu_table():

    query = """
    CREATE TABLE IF NOT EXISTS menu (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(100) NOT NULL,
        description TEXT,
        price DECIMAL(10,2) NOT NULL,
        is_available BOOLEAN DEFAULT TRUE
    )
    """

    with engine.connect() as connection:
        connection.execute(text(query))
        connection.commit()

    print("Menu table created successfully!")


if __name__ == "__main__":
    create_menu_table()