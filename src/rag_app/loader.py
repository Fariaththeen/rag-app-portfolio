from pathlib import Path
from langchain_community.document_loaders import (
    TextLoader,
    PyPDFLoader,
    DirectoryLoader,
)

LOADERS = {
    ".txt": TextLoader,
    ".pdf": PyPDFLoader,
    ".md": TextLoader,
}

def load_documents(path: str):
    """Load a single file or all files in a directory."""
    p = Path(path)
    if p.is_dir():
        docs = []
        for file in p.glob("**/*"):
            if file.suffix in LOADERS:
                loader = LOADERS[file.suffix](str(file))
                docs.extend(loader.load())
        return docs
    elif p.is_file() and p.suffix in LOADERS:
        return LOADERS[p.suffix](str(p)).load()
    raise ValueError(f"Unsupported path or extension: {path}")