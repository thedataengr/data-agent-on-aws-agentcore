from sqlalchemy import create_engine, text, URL

class Database:
    """Manage SQLAlchemy connectivity and query execution."""

    def __init__(self, db_conf):
        self.db_config = db_conf
        url = URL.create(
            drivername="postgresql+psycopg2",
            username=db_conf["username"],
            password=db_conf["password"],
            host=db_conf["host"],
            port=db_conf["port"],
            database=db_conf["database"]
        )
        self.engine = create_engine(
            url,
            pool_size=1,
            max_overflow=4,
            pool_timeout=30,
            pool_recycle=900,
            connect_args={"options": f"-csearch_path={db_conf.get('schema','public') or 'public'}"},
        )
        self.last_error: str | None = None

    def test_connection(self) -> bool:
        """Verify that the configured database is reachable."""
        try:
            with self.engine.connect() as connection:
                connection.execute(text("SELECT 1"))
                self.last_error = None
                return True
        except Exception as exc:
            self.last_error = str(exc)
            print(f"Could not connect to database: {exc}")
            return False

    def run_query(self, sql: str, params: dict | None = None) -> list[dict]:
        """Execute a read query and return rows as dictionaries."""
        try:
            with self.engine.connect() as connection:
                result = connection.execute(text(sql), params or {})
                columns = result.keys()
                return [dict(zip(columns, row)) for row in result.fetchall()]
        except Exception as exc:
            print(f"Query execution failed: {exc}")
            raise Exception(f"Query execution failed: {exc}")

    def run_write(self, sql: str, params: dict | None = None) -> None:
        """Execute a write statement inside a transaction."""
        try:
            with self.engine.begin() as connection:
                connection.execute(text(sql), params or {})
        except Exception as exc:
            print(f"Write execution failed: {exc}")
            raise Exception(f"Write execution failed: {exc}")

