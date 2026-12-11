from data_quality_copilot.db.connection import get_connection


def main() -> None:
    with get_connection("quality.duckdb") as conn:
        conn.execute("""
            CREATE OR REPLACE TABLE customers (
                customer_id INTEGER,
                email VARCHAR,
                age INTEGER
            )
        """)

        conn.execute("""
            INSERT INTO customers VALUES
                (1, 'alice@example.com', 25),
                (2, NULL, 30),
                (3, 'charlie@example.com', -5),
                (4, 'david@example.com', 150),
                (5, NULL, 40),
                (5, 'eve@example.com', 28),
                (6, 'frank@example.com', 35),
                (7, 'grace@example.com', NULL),
                (8, 'henry@example.com', 45),
                (9, 'ivy@example.com', 22)
        """)

        result = conn.execute("SELECT COUNT(*) FROM customers").fetchone()

        print(f"Database initialized: {result}")


if __name__ == "__main__":
    main()
