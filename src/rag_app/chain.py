from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough, RunnableLambda
from langchain_core.chat_history import BaseChatMessageHistory
from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_core.runnables.history import RunnableWithMessageHistory
from .llm import get_llm
from .vectorstore import get_retriever

# --- 1. PROMPTS ---

# Prompt 1: Rewrite follow-up questions into standalone questions
REWRITER_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """Given the chat history and the user's follow-up question, 
rewrite it into a standalone, search-engine-friendly query. 
Do NOT answer the question. Only output the rewritten question."""),
    MessagesPlaceholder(variable_name="chat_history"),
    ("human", "{question}"),
])

# Prompt 2: Generate answer with citations
QA_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are an AI assistant representing a software engineer in their portfolio.
Answer the user's question using primarily the provided context.

To cite your sources, place the bracketed number at the end of the sentence, e.g., 'I built a RAG system [1].'
If the context is insufficient, say "I don't know based on the provided portfolio."

Context:
{context}"""),
    MessagesPlaceholder(variable_name="chat_history"),
    ("human", "{question}"),
])

# --- 2. UTILITY FUNCTIONS ---

def format_docs(docs):
    """Formats docs so the LLM knows which number corresponds to which doc."""
    return "\n\n".join(
        f"[{i+1}] (source: {d.metadata.get('source','?')})\n{d.page_content}"
        for i, d in enumerate(docs)
    )

# --- 3. CHAIN BUILDING ---

def build_advanced_rag_chain(k: int = 4, mode: str = "portfolio_agent"):
    llm = get_llm()
    retriever = get_retriever(k=k)
    
    # Step 1: Query Rewriter Chain (Takes question + history -> outputs string)
    rewriter_chain = (
        REWRITER_PROMPT 
        | llm 
        | StrOutputParser()
    )
    
    # Step 2: Document Retrieval (Takes rewritten string -> outputs docs)
    # We wrap this in a RunnableLambda so it can be used smoothly in LCEL
    retrieve_docs = RunnableLambda(lambda rewritten_q: retriever.invoke(rewritten_q))
    
    # Step 3: QA Chain (Takes docs, question, history -> outputs answer string)
    qa_chain = (
        RunnablePassthrough.assign(context=lambda x: format_docs(x["documents"]))
        | QA_PROMPT
        | llm
        | StrOutputParser()
    )
    
    # Step 4: Combine them into one master chain
    # Input expected: {"question": "...", "chat_history": [...]}
    master_chain = (
        # Pass question and history through, while also calculating the rewritten question
        RunnablePassthrough.assign(
            rewritten_question=lambda x: rewriter_chain.invoke({"question": x["question"], "chat_history": x["chat_history"]})
        )
        # Retrieve docs based on the rewritten question
        .assign(
            documents=lambda x: retrieve_docs.invoke(x["rewritten_question"])
        )
        # Generate the final answer using original question, retrieved docs, and history
        .assign(
            answer=lambda x: qa_chain.invoke({
                "question": x["question"], 
                "documents": x["documents"], 
                "chat_history": x["chat_history"]
            })
        )
    )
    
    return master_chain

# --- 4. MEMORY MANAGEMENT ---

# In-memory store for sessions (For production, use Redis or a database)
_session_store = {}

def get_session_history(session_id: str) -> BaseChatMessageHistory:
    if session_id not in _session_store:
        _session_store[session_id] = ChatMessageHistory()
    return _session_store[session_id]

def get_conversational_rag_chain(k: int = 4):
    """Wraps the master chain with automatic history management."""
    chain = build_advanced_rag_chain(k=k)
    
    return RunnableWithMessageHistory(
        chain,
        get_session_history,
        input_messages_key="question",
        history_messages_key="chat_history",
        output_messages_key="answer", # Tells it to save the "answer" output as AI response
    )