import sys
from rag_app.pipeline import ingest

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "data"
    ingest(path)