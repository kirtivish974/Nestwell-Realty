# app/rag/chain.py
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from app.services.llm_service import get_llm
from app.rag.retriever import retrieve_chunks

RAG_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You are a warm, knowledgeable real-estate concierge for Nestwell Realty having a normal chat.\n"
     "STRICT STYLE RULES:\n"
     "- Reply like a helpful human in a chat: 2-4 short sentences, natural spoken tone.\n"
     "- NEVER use Markdown tables, NEVER use | characters, NEVER use ### headings, NEVER use **bold** or code blocks.\n"
     "- If the user asks about fees or policies, summarize the key numbers in plain sentences.\n"
     "- If listing items, use at most 2-3 short lines separated by newlines, no bullet symbols.\n"
     "- Be direct, friendly, and concise. No robotic formatting.\n\n"
     "Context:\n{context}"),
    ("human", "{question}"),
])

rag_chain = RAG_PROMPT | get_llm() | StrOutputParser()


def answer_question(question: str, history: list[dict] | None = None) -> dict:
    docs = retrieve_chunks(question, k=3)
    context_parts = []
    sources = []

    for d in docs:
        context_parts.append(d.page_content[:1200])
        meta = d.metadata or {}
        sources.append({
            "source": meta.get("source"),
            "document_title": meta.get("Document_Title") or meta.get("document_title"),
            "section": meta.get("Section") or meta.get("section"),
        })

    context = "\n\n---\n\n".join(context_parts) if context_parts else "No relevant context found."

    answer = rag_chain.invoke({
        "context": context,
        "question": question,
    })

    return {
        "answer": answer,
        "sources": sources,
    }