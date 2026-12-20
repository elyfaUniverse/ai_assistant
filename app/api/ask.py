from fastapi import APIRouter, Depends
from typing import Annotated
from langchain_ollama import ChatOllama
from sqlalchemy.orm import Session
from app.db.session import get_db

from app.schemas.ask import  ChatRequest,  ChatResponse
from app.ai.llm import get_llm
from main import answer

router=APIRouter()

@router.post("/ask")
def ask(
	payload:ChatRequest,
	llm: Annotated[ChatOllama,Depends(get_llm)],
	db: Annotated[Session, Depends(get_db)]
        
				 ):
	return ChatResponse(answer=answer(payload))

