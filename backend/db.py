import os

from sqlalchemy import URL, Engine, create_engine, text


def create_db_engine() -> Engine:
    return create_engine(
        URL.create(
            "postgresql+psycopg",
            username="incident",
            password=os.environ["POSTGRES_PASSWORD"],
            host="127.0.0.1",
            port=55432,
            database="incidents",
        ),
        pool_pre_ping=True,
    )


if __name__ == "__main__":
    with create_db_engine().connect() as connection:
        database = connection.scalar(text("SELECT current_database()"))
        print(f"Connected to PostgreSQL database {database}")
