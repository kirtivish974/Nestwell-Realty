# app/rag/chain.py
import re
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
     "- When the user asks to confirm a specific fact, property code, price, area, floor, facing, timeline, or percentage, state those exact values clearly in plain sentences (e.g., 'NW-104 is a 3 BHK in Baner, 1540 sq ft, priced at 1.38 Cr, semi-furnished, West facing.').\n"
     "- If the retrieved context does not contain that exact detail (e.g., exact stamp duty %, exact loan interest rate, society maintenance charges, pet policy, project RERA numbers, legal/tax advice, competitor pricing), clearly say that detail is not available in Nestwell's knowledge base and suggest speaking with an advisor or independent professional. Never guess.\n"
     "- Be direct, friendly, and concise. No robotic formatting.\n\n"
     "Context:\n{context}"),
    ("human", "{question}"),
])

rag_chain = RAG_PROMPT | get_llm() | StrOutputParser()


def answer_question(question: str, history: list[dict] | None = None) -> dict:
    docs = retrieve_chunks(question, k=5)
    m_code = re.search(r"\bNW-\d+\b", question, flags=re.I)
    if m_code:
        code_docs = retrieve_chunks(m_code.group(0).upper(), k=2)
        docs = code_docs + docs

    context_parts = []
    sources = []

    for d in docs:
        context_parts.append(d.page_content[:1800])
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