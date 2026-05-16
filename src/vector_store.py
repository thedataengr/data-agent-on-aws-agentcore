import re
import json
from abc import ABC, abstractmethod
from typing import List, Dict, Optional
import boto3
from sqlalchemy import create_engine, text, URL
from google import genai


class GeminiEmbeddingFunction:
    """Embedding wrapper built on Gemini embeddings."""

    def __init__(self, api_key: str | None):
        self.client = genai.Client(api_key=api_key)
        self.model = "models/gemini-embedding-001"

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        embeddings = []
        for text in texts:
            result = self.client.models.embed_content(model=self.model, contents=text)
            embeddings.append(result.embeddings[0].values)
        return embeddings

    def embed_query(self, text: str) -> list[float]:
        result = self.client.models.embed_content(model=self.model, contents=text)
        return result.embeddings[0].values


class BaseVectorStore(ABC):
    @abstractmethod
    def add_documents(
        self,
        ids: List[str],
        documents: List[str],
        metadata: Optional[List[Dict]] = None,
    ):
        ...

    @abstractmethod
    def search(self, query: str, max_result: int = 3) -> List[Dict]:
        ...

    @abstractmethod
    def delete(self, ids: List[str]):
        ...

    @abstractmethod
    def count(self) -> int:
        ...


class PGVectorStore(BaseVectorStore):

    def __init__(self, vs_conf: dict, embedding_function, collection_name: str):
        url = URL.create(
            drivername="postgresql+psycopg2",
            username=vs_conf["username"],
            password=vs_conf["password"],
            host=vs_conf["host"],
            port=vs_conf["port"],
            database=vs_conf["database"]
        )
        self.engine = create_engine(
            url,
            pool_size=1,
            max_overflow=4,
            pool_timeout=30,
            pool_recycle=900,
            connect_args={"options": f"-csearch_path={vs_conf.get('schema','public') or 'public'}"},
        )

        self.embedding_func = embedding_function
        self.collection_name = collection_name
        self.vector_dim = vs_conf["vector_dim"]

        self._ensure_table_exists()


    def _ensure_table_exists(self):
        with self.engine.begin() as conn:
            conn.execute(text(f"""
                CREATE TABLE IF NOT EXISTS {self.collection_name} (
                    id TEXT PRIMARY KEY,
                    content TEXT,
                    metadata JSONB,
                    embedding HALFVEC({self.vector_dim})
                );
            """))
            conn.execute(text(f"""
                CREATE INDEX IF NOT EXISTS {self.collection_name}_idx 
                ON {self.collection_name} 
                USING hnsw (embedding halfvec_cosine_ops);
            """))


    def add_documents(self, ids, documents, metadata=None):
        embeddings = self.embedding_func.embed_documents(documents)

        if metadata is None:
            metadata = [{}] * len(documents)

        with self.engine.begin() as conn:
            for i in range(len(documents)):
                conn.execute(
                    text(f"""
                        INSERT INTO {self.collection_name}
                        (id, content, metadata, embedding)
                        VALUES (:id, :content, :metadata, :embedding)
                        ON CONFLICT (id) DO UPDATE SET
                            content = EXCLUDED.content,
                            metadata = EXCLUDED.metadata,
                            embedding = EXCLUDED.embedding;
                    """),
                    {
                        "id": ids[i],
                        "content": documents[i],
                        "metadata": json.dumps(metadata[i]),
                        "embedding": embeddings[i],
                    },
                )

    def search(self, query: str, max_result: int = 3) -> List[Dict]:
        query_embedding = self.embedding_func.embed_query(query)

        with self.engine.connect() as conn:
            result = conn.execute(
                text(f"""
                    SELECT id, content, metadata
                    FROM {self.collection_name}
                    ORDER BY embedding <=> CAST(:embedding AS halfvec)
                    LIMIT :limit;
                """),
                {
                    "embedding": query_embedding,
                    "limit": max_result,
                },
            )

            rows = result.fetchall()

        return [
            {"id": r[0], "text": r[1], "metadata": r[2]}
            for r in rows
        ]

    def delete(self, ids: List[str]):
        with self.engine.begin() as conn:
            conn.execute(
                text(f"""
                    DELETE FROM {self.collection_name}
                    WHERE id = ANY(:ids);
                """),
                {"ids": ids},
            )

    def count(self) -> int:
        with self.engine.connect() as conn:
            result = conn.execute(
                text(f"SELECT COUNT(*) FROM {self.collection_name}")
            )
            return result.scalar()


def get_vector_store(vs_conf: dict, embedding_conf: dict, collection_name: str) -> BaseVectorStore:
    # embedding_conf: dict, collection_name: str
    registry = {
        "pg_vector": PGVectorStore,
    }
    store_type = vs_conf["vs_type"]
    if store_type not in registry:
        raise ValueError(f"Unsupported vector store: {store_type}")

    embedding_function = GeminiEmbeddingFunction(api_key=embedding_conf["api_key"])

    return registry[store_type](vs_conf, embedding_function, collection_name)


def index_schema_docs(vector_store, s3_bucket, doc_file_path: str) -> int:
    """Read document chunks from an AWS S3 file and store them in vector store"""

    obj = boto3.client("s3").get_object(Bucket=s3_bucket, Key=doc_file_path)
    contents = obj["Body"].read().decode("utf-8").strip()
    obj_url = s3_uri = f"s3://{s3_bucket}/{doc_file_path}"

    if not contents:
        raise ValueError(f"Schema docs file is empty: {obj_url}")

    raw_sections = re.split(r"(?=^## Table:\s+)", contents, flags=re.MULTILINE)
    table_docs = [
        s.strip() for s in raw_sections
        if s.strip().startswith("## Table:")
    ]

    if not table_docs:
        raise ValueError(f"Schema docs file lacks relevant sections: {obj_url}")

    ids = []
    documents = []
    metadata = []

    for document in table_docs:
        first_line = document.splitlines()[0]
        match = re.match(r"## Table:\s+(.+)", first_line)
        if not match:
            continue

        table_name = match.group(1).strip()
        print(f"-> Processing: Table: {table_name}")

        ids.append(f"table:{table_name}")
        documents.append(document)
        metadata.append({
            "source": obj_url,
            "table": table_name
        })

    # 🔥 Single call to vector store
    vector_store.add_documents(
        ids=ids,
        documents=documents,
        metadata=metadata
    )

    return len(ids)
