import { NextResponse } from "next/server";

const DEFAULT_BACKEND_URL = "http://127.0.0.1:8000/api/ask";
const ENV_BACKEND_URL = process.env.RAG_API_URL || DEFAULT_BACKEND_URL;
const DEFAULT_TIMEOUT_MS = 70000;

function normalizeBackendUrl(rawUrl) {
  if (!rawUrl) {
    return DEFAULT_BACKEND_URL;
  }

  const trimmed = rawUrl.trim().replace(/\/+$/, "");
  if (trimmed.endsWith("/api/ask")) {
    return trimmed;
  }
  return `${trimmed}/api/ask`;
}

function parseTimeoutMs(rawValue) {
  const parsed = Number(rawValue);
  if (!Number.isFinite(parsed) || parsed < 1000) {
    return DEFAULT_TIMEOUT_MS;
  }
  return parsed;
}

const REQUEST_TIMEOUT_MS = parseTimeoutMs(process.env.RAG_API_TIMEOUT_MS);

function uniqueUrls(urls) {
  return [...new Set(urls.filter(Boolean))];
}

function buildBackendCandidates(primaryUrl) {
  const normalizedPrimary = normalizeBackendUrl(primaryUrl);
  const localhostVariant = normalizedPrimary.replace("127.0.0.1", "localhost");
  const loopbackVariant = normalizedPrimary.replace("localhost", "127.0.0.1");
  return uniqueUrls([normalizedPrimary, localhostVariant, loopbackVariant]);
}

async function postToBackend(url, payload) {
  return fetch(url, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
    cache: "no-store",
    signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
  });
}

export async function POST(request) {
  try {
    const body = await request.json();
    const question = (body?.question || "").trim();
    const topK = Number(body?.top_k || 4);

    if (!question) {
      return NextResponse.json({ error: "Please provide a question." }, { status: 400 });
    }

    const candidates = buildBackendCandidates(ENV_BACKEND_URL);
    let lastNetworkError = null;

    for (const backendUrl of candidates) {
      try {
        const apiResponse = await postToBackend(backendUrl, { question, top_k: topK });
        const data = await apiResponse.json().catch(() => null);

        if (!apiResponse.ok) {
          if (apiResponse.status === 405) {
            return NextResponse.json(
              {
                error:
                  "Backend returned 405 Method Not Allowed. Ensure RAG_API_URL points to the POST endpoint /api/ask.",
                tried: candidates,
              },
              { status: 405 }
            );
          }

          return NextResponse.json(
            { error: data?.detail || data?.error || "RAG backend request failed." },
            { status: apiResponse.status }
          );
        }

        return NextResponse.json(data, { status: 200 });
      } catch (error) {
        lastNetworkError = error;
      }
    }

    const details = lastNetworkError?.message || "network error";
    return NextResponse.json(
      {
        error:
          "Could not reach RAG backend. Ensure FastAPI is running on port 8000 and RAG_API_URL is correct.",
        details,
        timeoutMs: REQUEST_TIMEOUT_MS,
        tried: candidates,
      },
      { status: 502 }
    );
  } catch (error) {
    return NextResponse.json(
      { error: `Unexpected frontend API error: ${error.message}` },
      { status: 500 }
    );
  }
}

export async function GET() {
  return NextResponse.json(
    {
      message: "Use POST /api/ask with JSON body: { question, top_k }.",
    },
    { status: 200 }
  );
}
