import logging
logging.getLogger("huggingface_hub").setLevel(logging.ERROR)

from langchain_huggingface import HuggingFaceEmbeddings

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

def get_embeddings():
    """Return a cached HuggingFace embeddings instance."""
    return HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},      # use "cuda" if available
        encode_kwargs={"normalize_embeddings": True},
    )