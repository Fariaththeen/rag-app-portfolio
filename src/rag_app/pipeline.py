from .loader import load_documents
from .chunker import chunk_documents, chunk_markdown, chunk_documents_auto
from .vectorstore import create_vectorstore, load_vectorstore, get_retriever
from .chain import get_conversational_rag_chain
from .config import DATA_DIR, CHUNK_SIZE, CHUNK_OVERLAP, TOP_K
import os

def ingest(data_path: str, strategy: str = "default"):

    print(f"[1/3] Loading documents from {data_path} ...")
    docs = load_documents(data_path)
    
    print("[2/3] Auto-chunking (Markdown vs Default) ...")
    chunks = chunk_documents_auto(docs)  # <--- Changed this line
    
    print(f"      Created {len(chunks)} chunks.")

    print("[3/3] Embedding & storing in ChromaDB ...")
    create_vectorstore(chunks)
    print("      Done. Vector store persisted.")




def ask(question: str, k: int = TOP_K, session_id: str = "default") -> dict:
    """
    Query the RAG pipeline with memory and citations.
    """
    # 1. Get the memory-enabled chain
    chain = get_conversational_rag_chain(k=k)
    
    # 2. Invoke with a specific session ID
    # The chain automatically fetches/saves history based on this ID
    response = chain.invoke(
        {"question": question},
        config={"configurable": {"session_id": session_id}}
    )
    
    # 3. Extract the answer and sources
    # Note: RunnableWithMessageHistory returns the full dictionary from the master chain
    return {
        "answer": response["answer"],
        "sources": response["documents"], 
        "rewritten_question": response["rewritten_question"]}