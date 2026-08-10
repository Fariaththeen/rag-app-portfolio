from rag_app.chunker import chunk_documents
from rag_app.loader import load_documents
from langchain_core.documents import Document

def test_chunking_preserves_content():
    docs = [Document(page_content="A. B. C. D. E. " * 50, metadata={})]
    chunks = chunk_documents(docs, chunk_size=100, chunk_overlap=20)
    assert len(chunks) > 1
    assert all(isinstance(c, Document) for c in chunks)

def test_load_txt(tmp_path):
    f = tmp_path / "test.txt"
    f.write_text("Hello world.")
    docs = load_documents(str(f))
    assert len(docs) == 1
    assert "Hello" in docs[0].page_content