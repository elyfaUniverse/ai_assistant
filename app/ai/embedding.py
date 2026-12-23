from enum import StrEnum
from functools import cache

from langchain_ollama import OllamaEmbeddings
from langfuse import observe

from app.config import settings


class EmbeddingTaskType(StrEnum):
    RETRIEVAL_DOCUMENT = "RETRIEVAL_DOCUMENT"
    RETRIEVAL_QUERY = "RETRIEVAL_QUERY"


@cache
def get_embeddings():
    return OllamaEmbeddings(model=settings.embedding_model)


@observe()
def embed(texts: list[str], task_type: EmbeddingTaskType) -> list[list[float]]:
    embeddings = get_embeddings()

    if task_type == EmbeddingTaskType.RETRIEVAL_QUERY:
        instruction = (
            "Given a question, retrieve relevant passages "
            "from the support documentation."
        )

        return [
            embeddings.embed_query(f"Instruct: {instruction}\nQuery: {text}")
            for text in texts
        ]

    return embeddings.embed_documents(texts)
