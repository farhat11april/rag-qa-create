from pathlib import Path

from pypdf import PdfReader
from docx import Document

SUPPORTED_EXTENSIONS = [".pdf", ".docx", ".txt"]


def load_docx(file_path: str) -> str:
    doc = Document(file_path)
    return "\n".join(p.text for p in doc.paragraphs).strip()

def load_pdf(file_path: str) -> str:
    """Load a PDF file and return its text content."""
    reader = PdfReader(file_path)
    text: list[str] = []
    for page in reader.pages:
        page_text = page.extract_text() or ""
        text.append(page_text)
    return "\n".join(text).strip()

def load_txt(file_path: str) -> str:
    """Load a TXT file and return its text content."""
    with open(file_path, "r", encoding="utf-8") as file:
        return file.read().strip()



def load_document(file_path: str) -> str:
    """Load a file and return its text content."""
    path = Path(file_path)
    ext = path.suffix.lower()
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file type: {ext}")
    
    if ext == ".pdf":
        return load_pdf(file_path)
    elif ext == ".docx":
        return load_docx(file_path)
    elif ext == ".txt":
        return load_txt(file_path)
