# app/rag/chain.py
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain_core.messages import HumanMessage, AIMessage

from app.rag.retriever import retrieve_chunks
from app.services.llm_service import get_llm

PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You are a helpful Nestwell Realty assistant. Answer ONLY using the provided context. "
     "If the context does not contain the answer, say you don't know.\n\n"
     "Context:\n{context}"),
    MessagesPlaceholder(variable_name="history"),
    ("human", "{question}"),
])


def format_context(chunks) -> str:
    parts = []
    for i, c in enumerate(chunks, start=1):
        source = c.metadata.get("source", "unknown")
        title = c.metadata.get("Document_Title", "")
        section = c.metadata.get("Section", "")
        header = " > ".join(x for x in [title, section] if x)
        parts.append(f"[{i}] ({source}{' | ' + header if header else ''})\n{c.page_content}")
    return "\n\n".join(parts)


def to_lc_messages(history: list[dict] | None) -> list:
    msgs = []
    for m in history or []:
        if m.get("role") == "user":
            msgs.append(HumanMessage(content=m["content"]))
        elif m.get("role") == "assistant":
            msgs.append(AIMessage(content=m["content"]))
    return msgs


def answer_question(
    question: str,
    history: list[dict] | None = None,
    k: int = 4,
    alpha: float = 0.5,
) -> dict:
    chunks = retrieve_chunks(question, k=k, alpha=alpha)
    context = format_context(chunks)

    chain = PROMPT | get_llm() | StrOutputParser()
    answer = chain.invoke({
        "context": context,
        "history": to_lc_messages(history),
        "question": question,
    })

    sources = [
        {
            "source": c.metadata.get("source"),
            "document_title": c.metadata.get("Document_Title"),
            "section": c.metadata.get("Section"),
        }
        for c in chunks
    ]

    return {"answer": answer, "sources": sources}