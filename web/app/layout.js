import "./globals.css";

export const metadata = {
  title: "RAG Question Answering",
  description: "Ask questions over your indexed documents with Gemini-powered RAG.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
