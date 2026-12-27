import type { ErrorCode } from "../shared/estimate";

export class ApiError extends Error {
  constructor(
    readonly code: ErrorCode,
    readonly status: number,
    message: string,
    readonly retryable = false,
  ) {
    super(message);
  }
}
