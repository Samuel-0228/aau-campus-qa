export const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || "/api/v1";

export class ApiError extends Error {
  status: number;
  data: Record<string, unknown>;

  constructor(message: string, status: number, data: Record<string, unknown> = {}) {
    super(message);
    this.status = status;
    this.data = data;
  }
}

function extractErrorMessage(data: unknown, fallback: string): string {
  if (!data || typeof data !== "object") return fallback;
  const obj = data as Record<string, unknown>;
  if (typeof obj.detail === "string") return obj.detail;
  for (const val of Object.values(obj)) {
    if (typeof val === "string") return val;
    if (Array.isArray(val) && typeof val[0] === "string") return val[0];
  }
  return fallback;
}

export async function apiRequest<T = unknown>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const headers = new Headers(options.headers);
  if (!headers.has("Content-Type") && options.body && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  // Auth relies strictly on HttpOnly + SameSite cookies proxied same-origin via /api/v1
  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
    credentials: "include",
  });

  const text = await res.text();
  const contentType = res.headers.get("content-type") || "";
  let json: unknown = {};
  if (text) {
    try {
      json = JSON.parse(text);
    } catch {
      const looksLikeHtml =
        contentType.includes("text/html") || text.trimStart().startsWith("<");
      json = {
        detail: looksLikeHtml
          ? res.status >= 500
            ? "The server encountered an error. Please try again in a moment."
            : `Request failed (${res.status}). Please try again.`
          : text,
      };
    }
  }

  if (!res.ok) {
    throw new ApiError(
      extractErrorMessage(json, `Request failed (${res.status})`),
      res.status,
      (json && typeof json === "object" ? (json as Record<string, unknown>) : {})
    );
  }
  return json as T;
}

export async function downloadAuthenticatedFile(path: string, filename: string): Promise<void> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    method: "GET",
    credentials: "include",
  });
  if (!res.ok) {
    throw new ApiError(`Download failed (${res.status})`, res.status);
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
