
import os
from functools import cache
from langchain_ollama import ChatOllama, OllamaEmbeddings
from app.config import settings

CHAT_MODEL = "qwen3:4b-instruct-2507-q4_K_M"
EMBEDDING_MODEL = "qwen3-embedding:0.6b"
DIMENSIONS = 1024

@cache
def get_llm():
	return ChatOllama(
    model=settings.chat_model,
    timeout=20,
    max_retries=0,
    temperature=0,
)