import { errorSchema, estimateSchema, statusSchema, type AiStatus, type Correction, type ErrorCode, type Estimate } from "../../shared/estimate";
import { NO_SERVER } from "../app/config";

export class ApiFailure extends Error {
  constructor(
    readonly code: ErrorCode,
    message: string,
    readonly retryable: boolean,
  ) {
    super(message);
  }
}

/** Sends a request to the app's server, or handles it here when the website has none. */
export async function send(path: string, init: RequestInit): Promise<Response> {
  if (!NO_SERVER) return fetch(path, init);
  const { answerInBrowser } = await import("./browserApi");
  return answerInBrowser(path, init);
}

export async function callApi(path: string, init: RequestInit): Promise<unknown> {
  let response: Response;
  try {
    response = await send(path, init);
  } catch (error) {
    if (init.signal?.aborted) throw error;
    throw new ApiFailure("OFFLINE", "You seem to be offline. This needs a connection.", true);
  }
  const body: unknown = await response.json().catch(() => null);
  if (response.ok && body) return body;
  const failure = errorSchema.safeParse(body).data?.error;
  throw failure
    ? new ApiFailure(failure.code, failure.message, failure.retryable)
    : new ApiFailure("PROVIDER_ERROR", "That isn't available right now.", true);
}

export const getStatus = async (signal?: AbortSignal): Promise<AiStatus> =>
  statusSchema.parse(await callApi("/api/status", signal ? { signal } : {}));

export async function requestEstimate(
  input: { photo?: string | undefined; text: string; corrections: Correction[] },
  accessCode: string,
  signal: AbortSignal,
): Promise<Estimate> {
  const body = await callApi("/api/analyze", {
    method: "POST",
    signal,
    headers: { "Content-Type": "application/json", ...(accessCode && { "X-Access-Code": encodeURIComponent(accessCode) }) },
    body: JSON.stringify({ photo: input.photo, text: input.text || undefined, corrections: input.corrections }),
  });
  return estimateSchema.parse((body as { estimate?: unknown }).estimate);
}
