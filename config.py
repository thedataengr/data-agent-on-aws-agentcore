import os
import boto3
import json
from dotenv import load_dotenv

class Config:
    def __init__(self):
        load_dotenv()
        self._secrets = {}

        self.aws_region = os.getenv("AWS_REGION")

        db_secret_name = os.getenv("DB_SECRET_NAME")
        db_secrets = self._get_secrets(db_secret_name)
        self.db_conf = {
            "host": os.getenv("DB_HOST"),
            "database": os.getenv("DB_NAME"),
            "port": os.getenv("DB_PORT"),
            "schema": os.getenv("DB_SCHEMA"),
            "username": db_secrets["username"],
            "password": db_secrets["password"],
        }

        vs_secret_name = os.getenv("VS_SECRET_NAME")
        vs_secrets = self._get_secrets(vs_secret_name)
        self.vs_conf = {
            "host": os.getenv("VS_HOST"),
            "database": os.getenv("VS_NAME"),
            "port": os.getenv("VS_PORT"),
            "schema": os.getenv("VS_SCHEMA"),
            "username": vs_secrets["username"],
            "password": vs_secrets["password"],
            "vector_dim": os.getenv("VECTOR_DIMENSION"),
            "vs_type": os.getenv("VECTOR_STORE_TYPE"),
        }

        llm_secret_name = os.getenv("LLM_SECRET_NAME")
        llm_secrets = self._get_secrets(llm_secret_name)
        self.llm_conf = {
            "model": llm_secrets["model"],
            "api_key": llm_secrets["api_key"],
        }

    def _get_secrets(self, secret_name: str):
        if self._secrets.get(secret_name) is None:
            client = boto3.client("secretsmanager", region_name=self.aws_region)
            response = client.get_secret_value(SecretId=secret_name)
            self._secrets[secret_name] = json.loads(response["SecretString"])
        return self._secrets[secret_name]








