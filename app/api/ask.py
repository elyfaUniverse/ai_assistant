import json
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.sse import EventSourceResponse, ServerSentEvent
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langfuse.langchain import CallbackHandler
from sqlalchemy.orm import Session

from app.ai.agent import build_agent
from app.ai.llm import get_llm
from app.ai.workflow import build_workflow
from app.db.session import get_db
from app.schemas.ask import (
    AgentRequest,
    AgentResponse,
    ChatRequest,
    ChatResponse,
    WorkflowResponse,
)
from app.services.chat import answer, answer_stream

router = APIRouter()

langfuse_handler = CallbackHandler()


@router.post("/ask")
def ask(
    payload: ChatRequest,
    llm: Annotated[BaseChatModel, Depends(get_llm)],
    db: Annotated[Session, Depends(get_db)],
):
    response = answer(db, payload.question, llm)

    if response.needs_human_support:
        print("Зовём поддержку!")

    return response


@router.post("/ask/stream", response_class=EventSourceResponse)
def ask_stream(
    payload: ChatRequest,
    llm: Annotated[BaseChatModel, Depends(get_llm)],
    db: Annotated[Session, Depends(get_db)],
):
    for text in answer_stream(db, payload.question, llm):
        yield ServerSentEvent(raw_data=text)

    yield ServerSentEvent(event="done", raw_data="done")


@router.post("/agent")
def ask_agent(
    payload: AgentRequest,
    llm: Annotated[BaseChatModel, Depends(get_llm)],
):
    agent = build_agent(llm)

    results = agent.invoke(
        {"messages": [("human", payload.question)]},
        config={
            "configurable": {"thread_id": payload.thread_id},
            "callbacks": [langfuse_handler],
        },
    )

    for message in results["messages"]:
        message.pretty_print()

    structured_response = results.get("structured_response")

    if structured_response is not None:
        return structured_response

    # Inspect only this turn, since the checkpointer retains earlier messages.
    current_messages = []
    for message in reversed(results["messages"]):
        if isinstance(message, HumanMessage):
            break
        current_messages.append(message)

    ticket_called = any(
        tool_call["name"] == "create_support_ticket"
        for message in current_messages
        if isinstance(message, AIMessage)
        for tool_call in message.tool_calls
    )

    last_message = results["messages"][-1]
    if not isinstance(last_message, AIMessage) or not last_message.text:
        raise HTTPException(
            status_code=502,
            detail="Агент не вернул текстовый ответ.",
        )

    ticket_id = None

    if ticket_called:
        # current_messages is in reverse chronological order.
        ticket_message = next(
            (
                message
                for message in current_messages
                if isinstance(message, ToolMessage)
                and message.name == "create_support_ticket"
            ),
            None,
        )

        if ticket_message is None or ticket_message.status == "error":
            raise HTTPException(
                status_code=502,
                detail="Не удалось получить результат создания обращения.",
            )

        try:
            ticket_data = json.loads(ticket_message.content)
        except (TypeError, json.JSONDecodeError):
            raise HTTPException(
                status_code=502,
                detail="Результат создания обращения имеет неверный формат.",
            )

        if not isinstance(ticket_data, dict):
            raise HTTPException(
                status_code=502,
                detail="Результат создания обращения имеет неверный формат.",
            )

        ticket_id = ticket_data.get("ticket_id")
        if type(ticket_id) is not int or ticket_id <= 0:
            raise HTTPException(
                status_code=502,
                detail="В результате инструмента нет корректного номера обращения.",
            )

    return AgentResponse(answer=last_message.text, ticket_id=ticket_id)


@router.post("/workflow")
def ask_agent_graph(
    payload: ChatRequest,
    llm: Annotated[BaseChatModel, Depends(get_llm)],
    db: Annotated[Session, Depends(get_db)],
):
    workflow = build_workflow(db, llm)
    print(workflow.get_graph().draw_mermaid())
    result = workflow.invoke({"question": payload.question})
    return WorkflowResponse(answer=result["answer"], category=result["category"])
