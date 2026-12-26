import { errorSchema, estimateSchema, statusSchema, type AiStatus, type Correction, type ErrorCode, type Estimate } from "../../shared/estimate";

export class EstimateFailure extends Error {
  constructor(
    readonly code: ErrorCode,
    message: string,
    readonly retryable: boolean,
  ) {
    super(message);
  }
}

async function call(path: string, init: RequestInit): Promise<unknown> {
  let response: Response;
  try {
    response = await fetch(path, init);
  } catch (error) {
    if (init.signal?.aborted) throw error;
    throw new EstimateFailure("OFFLINE", "You seem to be offline. Estimates need a connection.", true);
  }
  const body: unknown = await response.json().catch(() => null);
  if (response.ok && body) return body;
  const failure = errorSchema.safeParse(body).data?.error;
  throw failure
    ? new EstimateFailure(failure.code, failure.message, failure.retryable)
    : new EstimateFailure("PROVIDER_ERROR", "Estimates aren't available right now.", true);
}

export const getStatus = async (signal?: AbortSignal): Promise<AiStatus> =>
  statusSchema.parse(await call("/api/status", signal ? { signal } : {}));

export async function requestEstimate(
  input: { photo?: string | undefined; text: string; corrections: Correction[] },
  accessCode: string,
  signal: AbortSignal,
): Promise<Estimate> {
  const body = await call("/api/analyze", {
    method: "POST",
    signal,
    headers: { "Content-Type": "application/json", ...(accessCode && { "X-Access-Code": encodeURIComponent(accessCode) }) },
    body: JSON.stringify({ photo: input.photo, text: input.text || undefined, corrections: input.corrections }),
  });
  return estimateSchema.parse((body as { estimate?: unknown }).estimate);
}
