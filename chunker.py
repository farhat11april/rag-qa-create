from langchain_text_splitters import RecursiveCharacterTextSplitter


def chunk_document(text, source, chunk_size=512, chunk_overlap=100):
    """Split text into chunks and label each with its source file."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    return [
        {"source": source, "chunk_number": i, "text": chunk}
        for i, chunk in enumerate(splitter.split_text(text), start=1)
    ]