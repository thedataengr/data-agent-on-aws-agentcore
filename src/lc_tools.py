from langchain_core.tools import tool

from src.database import Database
from src.db_inspector import DBInspector


def build_lc_tools(inspector: DBInspector, db: Database, vector_store=None) -> list:
    """Build LangChain tools for schema inspection, RAG, and read-only analysis."""

    @tool
    def get_table_names() -> list[str]:
        """Get all table names in the database."""
        return inspector.get_table_names()

    @tool
    def get_table_schema(table_name: str) -> list[dict]:
        """Get the schema of a table, including column names and data types."""
        return inspector.get_table_schema(table_name)

    @tool
    def get_row_count(table_name: str) -> int:
        """Get the total number of rows in a table."""
        return inspector.get_row_count(table_name)

    @tool
    def get_null_counts(table_name: str) -> dict:
        """Return the null count for each column in a database table."""
        return inspector.get_null_counts(table_name)

    @tool
    def run_sql_query(query: str) -> list[dict]:
        """Run a read-only SQL query for investigation."""
        if not query.strip().upper().startswith("SELECT"):
            return [{"error": "Only SELECT queries are allowed"}]

        prohibited_terms = ["information_schema", "pg_catalog", "pg_tables"]
        if any(term in query.lower() for term in prohibited_terms):
            return [
                {
                    "error": "Access to system catalog is restricted. Use the provided database tools instead."
                }
            ]

        return db.run_query(query)

    @tool
    def search_schema_docs(query: str) -> list[dict]:
        """Search schema documentation for business context and known issues."""
        if not vector_store:
            return [{"error": "Schema documentation is not configured."}]
        return vector_store.search(query, 2)

    tools = [
        get_table_names,
        get_table_schema,
        get_row_count,
        get_null_counts,
        run_sql_query,
    ]

    if vector_store:
        tools.append(search_schema_docs)

    return tools
