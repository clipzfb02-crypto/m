import { handleApi } from "../../worker/api";

// Browsers would ask each service for permission to send these, and be refused.
const SERVER_ONLY = ["User-Agent", "Api-Revision"];

/** Answers the app's own requests in the browser, for a website that has no server. */
export async function answerInBrowser(path: string, init: RequestInit): Promise<Response> {
  if (!navigator.onLine) throw new TypeError("Offline");
  const { signal } = init;
  signal?.throwIfAborted();
  const request = new Request(new URL(path, window.location.origin), init);
  const key = decodeURIComponent(request.headers.get("X-Access-Code") ?? "");
  const response = await handleApi(
    request,
    // The person's own key does both jobs, so there is no separate code to check.
    { AI_PROVIDER: "gemini", AI_API_KEY: key, APP_ACCESS_CODE: key },
    {
      now: () => new Date(),
      // Each person uses their own allowance, which the services themselves limit.
      counter: { take: () => Promise.resolve(true), count: () => Promise.resolve(0) },
      fetcher: (input, options) => {
        const headers = new Headers(options?.headers);
        for (const name of SERVER_ONLY) headers.delete(name);
        const signals = [signal, options?.signal].filter((s) => s != null);
        return fetch(input, { ...options, headers, signal: AbortSignal.any(signals), referrerPolicy: "no-referrer" });
      },
    },
  );
  signal?.throwIfAborted();
  return response;
}
