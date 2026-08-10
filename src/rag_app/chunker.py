from langchain_text_splitters import RecursiveCharacterTextSplitter, MarkdownHeaderTextSplitter

def chunk_documents(docs, chunk_size: int = 500, chunk_overlap: int = 50):
    """
    chunk_size=500 chars ≈ ~100-120 tokens, comfortably below
    all-MiniLM-L6-v2's max sequence length (256 tokens).
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
        length_function=len,
    )
    return splitter.split_documents(docs)



def chunk_markdown(docs):
    """Splits markdown by headers, then applies character splitting to large sections."""
    headers_to_split_on = [
        ("#", "Header 1"),
        ("##", "Header 2"),
        ("###", "Header 3"),
    ]
    
    md_splitter = MarkdownHeaderTextSplitter(headers_to_split_on=headers_to_split_on)
    
    # Secondary splitter to ensure chunks don't exceed model token limits
    char_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    
    final_chunks = []
    for doc in docs:
        # 1. Split by Markdown headers
        md_chunks = md_splitter.split_text(doc.page_content)
        
        # 2. Apply character splitting to each section
        char_chunks = char_splitter.split_documents(md_chunks)
        final_chunks.extend(char_chunks)
        
    return final_chunks


import os
from langchain_core.documents import Document
from langchain_text_splitters import (
    RecursiveCharacterTextSplitter,
    MarkdownHeaderTextSplitter,
)

"""
    =====================================
    New function to chunk documents based on file type.
    This is optional, but it's a good idea to have it.
    ===================================== 
"""

def chunk_documents_auto(docs, chunk_size: int = 500, chunk_overlap: int = 50):
    """
    Automatically detects file type from metadata and applies 
    the appropriate chunking strategy.
    """
    # 1. Setup the splitters
    char_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    
    md_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=[
            ("#", "Header 1"),
            ("##", "Header 2"),
            ("###", "Header 3"),
        ]
    )

    final_chunks = []

    # 2. Loop through each loaded document
    for doc in docs:
        # Extract the file path from metadata (LangChain adds this automatically)
        source_path = doc.metadata.get("source", "")
        _, file_extension = os.path.splitext(source_path)
        file_extension = file_extension.lower()

        # 3. Route based on extension
        if file_extension == ".md":
            # --- Markdown Path ---
            # Step A: Split by Markdown headers
            md_chunks = md_splitter.split_text(doc.page_content)
            
            # Step B: Preserve original metadata and apply character splitting
            for md_chunk in md_chunks:
                # Merge original metadata (like source) with new header metadata
                md_chunk.metadata = {**doc.metadata, **md_chunk.metadata}
                
            # Step C: Split large markdown sections into smaller chunks
            char_chunks = char_splitter.split_documents(md_chunks)
            final_chunks.extend(char_chunks)
            
        else:
            # --- Default Path (TXT, PDF, etc.) ---
            default_chunks = char_splitter.split_documents([doc])
            final_chunks.extend(default_chunks)

    return final_chunks