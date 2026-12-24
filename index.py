import json
import chromadb

with open("chunks.json", encoding="utf-8") as f:
    chunks = json.load(f)

client = chromadb.PersistentClient(path="chroma_db")
collection = client.get_or_create_collection("documents")

collection.upsert(
    ids=[f"{c['source']}-{c['chunk_number']}" for c in chunks],
    documents=[c["text"] for c in chunks],
    metadatas=[{"source": c["source"]} for c in chunks],
)
print(f"Stored {collection.count()} chunks")