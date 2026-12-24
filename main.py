import json
from pathlib import Path

from chunker import chunk_document
from loader import SUPPORTED_EXTENSIONS, load_document

BASE = Path(__file__).parent
DOCUMENTS = BASE / "documents"
OUTPUT = BASE / "chunks.json"


 