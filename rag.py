from __future__ import annotations

import json
import os
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from pathlib import Path
from typing import Any

import chromadb

from llm import generate_answer

DEFAULT_LLM_TIMEOUT_SECONDS = 60
DEFAULT_CHROMA_PATH = "chroma_db"
DEFAULT_CHUNKS_PATH = "chunks.json"


@dataclass
class RetrievedChunk:
    index: int
    source: str
    text: str


def _get_collection() -> Any:
    chroma_path = os.getenv("CHROMA_PATH", DEFAULT_CHROMA_PATH)
    chunks_path = Path(os.getenv("CHUNKS_PATH", DEFAULT_CHUNKS_PATH))

    client = chromadb.PersistentClient(path=chroma_path)
    collection = client.get_or_create_collection("documents")

    if collection.count() > 0:
        return collection

    if _bootstrap_collection_from_chunks(collection, chunks_path):
        return collection

    raise RuntimeError(
        "Chroma collection `documents` is empty and no bootstrap data was found. "
        "Generate chunks and run `python index.py`, or provide `chunks.json` in deployment."
    )


def _bootstrap_collection_from_chunks(collection: Any, chunks_path: Path) -> bool:
    if not chunks_path.exists():
        return False

    try:
        chunks = json.loads(chunks_path.read_text(encoding="utf-8"))
    except Exception:
        return False

    if not isinstance(chunks, list) or not chunks:
        return False

    try:
        collection.upsert(
            ids=[f"{c['source']}-{c['chunk_number']}" for c in chunks],
            documents=[c["text"] for c in chunks],
            metadatas=[{"source": c["source"]} for c in chunks],
        )
        return collection.count() > 0
    except Exception:
        return False


def build_rag_prompt(question: str, retrieved_docs: list[str], sources: list[str]) -> str:
    context_lines = []
    for i, (doc, source) in enumerate(zip(retrieved_docs, sources), start=1):
        context_lines.append(f"[{i}] source={source}\n{doc}")

    context = "\n\n".join(context_lines)

    return f"""
You are a helpful assistant answering questions using only the provided context.
If the answer cannot be found in context, say clearly that the information is not available in the documents.

Question:
{question}

Context:
{context}

Instructions:
- Give a concise and accurate answer.
- Cite supporting context with bracket numbers like [1], [2].
- Do not invent facts outside the provided context.
""".strip()


def ask_question(question: str, n_results: int = 4) -> dict[str, Any]:
    cleaned_question = question.strip()
    if not cleaned_question:
        raise ValueError("Please provide a non-empty question.")

    collection = _get_collection()
    results = collection.query(query_texts=[cleaned_question], n_results=n_results)

    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]

    if not docs:
        return {
            "answer": "No relevant chunks were found in the vector database.",
            "contexts": [],
        }

    sources = [m.get("source", "unknown") for m in metas]
    prompt = build_rag_prompt(cleaned_question, docs, sources)

    timeout_seconds = int(
        os.getenv("RAG_LLM_TIMEOUT_SECONDS", str(DEFAULT_LLM_TIMEOUT_SECONDS))
    )

    executor = ThreadPoolExecutor(max_workers=1)
    future = executor.submit(generate_answer, prompt)
    try:
        answer = future.result(timeout=timeout_seconds)
    except FuturesTimeoutError as exc:
        future.cancel()
        executor.shutdown(wait=False, cancel_futures=True)
        raise RuntimeError(
            f"LLM response timed out after {timeout_seconds}s. Please retry or reduce load."
        ) from exc
    else:
        executor.shutdown(wait=True, cancel_futures=False)

    contexts = [
        RetrievedChunk(index=i, source=source, text=text).__dict__
        for i, (text, source) in enumerate(zip(docs, sources), start=1)
    ]

    return {
        "answer": answer,
        "contexts": contexts,
    }
