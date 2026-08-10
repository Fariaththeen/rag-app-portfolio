import os
from langchain_chroma import Chroma
from .embeddings import get_embeddings

PERSIST_DIR = os.getenv("CHROMA_DIR", "chroma_db")
COLLECTION = "rag_docs"

def create_vectorstore(chunks):
    """Build and persist a Chroma vector store from chunks."""
    return Chroma.from_documents(
        documents=chunks,
        embedding=get_embeddings(),
        collection_name=COLLECTION,
        persist_directory=PERSIST_DIR,
    )

def load_vectorstore():
    """Load an existing persisted vector store."""
    return Chroma(
        collection_name=COLLECTION,
        embedding_function=get_embeddings(),
        persist_directory=PERSIST_DIR,
    )

def get_retriever(k: int = 4):
    """Return a retriever configured for top-k similarity search."""
    return load_vectorstore().as_retriever(
        search_type="similarity",
        search_kwargs={"k": k},
    )