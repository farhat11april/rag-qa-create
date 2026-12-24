from rag import ask_question


def main() -> None:
    question = input("Ask a question: ").strip()

    try:
        result = ask_question(question, n_results=4)
    except Exception as exc:
        print(f"\nLLM error: {exc}")
        print("Tip: check GOOGLE_API_KEY / GEMINI_MODEL and retry.")
        return

    answer = result["answer"]
    contexts = result["contexts"]

    print("\n=== Answer ===\n")
    print(answer)

    if contexts:
        print("\n=== Retrieved context ===")
        for item in contexts:
            print(f"\n[{item['index']}] {item['source']}\n{item['text']}")


if __name__ == "__main__":
    main()