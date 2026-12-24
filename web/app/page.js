"use client";

import { useState } from "react";

export default function HomePage() {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [sources, setSources] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const onSubmit = async (event) => {
    event.preventDefault();
    const trimmed = question.trim();
    if (!trimmed) {
      setError("Please enter a question.");
      setAnswer("");
      setSources([]);
      return;
    }

    setLoading(true);
    setError("");
    setAnswer("");
    setSources([]);

    try {
      const response = await fetch("/api/ask", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ question: trimmed, top_k: 4 }),
      });

      const payload = await response.json();
      if (!response.ok) {
        throw new Error(payload?.error || "Failed to get an answer.");
      }

      setAnswer(payload.answer || "No answer returned.");
      setSources(payload.contexts || []);
    } catch (err) {
      setError(err.message || "Something went wrong.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main>
      <section className="card">
        <h1>Ask your documents</h1>
        <p>Type your question and get a grounded answer from your RAG system.</p>

        <form onSubmit={onSubmit}>
          <textarea
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Example: What are the key points from the policy document?"
          />
          <button type="submit" disabled={loading}>
            {loading ? "Searching..." : "Ask question"}
          </button>
        </form>

        {error ? <div className="error">{error}</div> : null}

        {answer ? (
          <div className="answer">
            <strong>Answer</strong>
            <p style={{ marginTop: "0.5rem", whiteSpace: "pre-wrap", color: "#d8e2ff" }}>
              {answer}
            </p>
          </div>
        ) : null}

        {/* {sources.length > 0 ? (
          <div className="sources">
            <strong>Retrieved sources</strong>
            {sources.map((item) => (
              <div className="source-item" key={`${item.index}-${item.source}`}>
                <div className="source-name">
                  [{item.index}] {item.source}
                </div>
                <div className="source-text">{item.text}</div>
              </div>
            ))}
          </div>
        ) : null} */}
      </section>
    </main>
  );
}
