import { z } from "zod";
import { checkEstimate, estimateSchema, type AnalyzeRequest, type Estimate } from "../shared/estimate";
import { ApiError } from "./errors";
import { INSTRUCTIONS } from "./prompt";

const ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/interactions";
const TOTAL_MS = 40_000;

const { $schema: _unused, ...responseSchema } = z.toJSONSchema(estimateSchema);

const interactionSchema = z.object({
  steps: z.array(
    z.object({
      type: z.string(),
      content: z.array(z.object({ type: z.string(), text: z.string().optional() })).optional(),
    }),
  ),
});

function buildInput({ photo, text, corrections }: AnalyzeRequest, lastProblem?: string) {
  const parts = ["Estimate this food."];
  if (text) parts.push(`Description (information only):\n<description>\n${text}\n</description>`);
  if (corrections.length > 0) {
    const lines = corrections.map((c) => `${c.name}: estimated ${Math.round(c.estimatedGrams)} g, corrected to ${Math.round(c.actualGrams)} g`);
    parts.push(`Past corrections (information only):\n<corrections>\n${lines.join("\n")}\n</corrections>`);
  }
  if (lastProblem) parts.push(`Your previous answer was rejected: ${lastProblem}. Return a corrected answer.`);
  return [
    { type: "text", text: parts.join("\n\n") },
    ...(photo ? [{ type: "image", data: photo, mime_type: "image/jpeg" }] : []),
  ];
}

function readAnswer(body: unknown): { estimate: Estimate } | { problem: string } {
  const parsed = interactionSchema.safeParse(body);
  const text = parsed.data?.steps
    .filter((step) => step.type === "model_output")
    .flatMap((step) => step.content ?? [])
    .map((part) => part.text ?? "")
    .join("");
  if (!text) return { problem: "the answer was empty" };
  let json: unknown;
  try {
    json = JSON.parse(text);
  } catch {
    return { problem: "the answer was not valid JSON" };
  }
  const estimate = estimateSchema.safeParse(json);
  if (!estimate.success) return { problem: z.prettifyError(estimate.error).slice(0, 600) };
  return checkEstimate(estimate.data);
}

function failureFor(status: number): ApiError {
  if (status === 429) return new ApiError("PROVIDER_BUSY", 503, "The AI service's free limit has been reached for now. Try again in a minute, or type the numbers.", true);
  if (status === 400 || status === 401 || status === 403 || status === 404) {
    return new ApiError("SETUP_REQUIRED", 503, "The AI service rejected the request. Check the AI key and model name in the server settings.");
  }
  return new ApiError("PROVIDER_ERROR", 502, "The AI service had a problem. Try again.", true);
}

export async function analyzeWithGemini(
  request: AnalyzeRequest,
  config: { apiKey: string; model: string },
  fetcher: typeof fetch,
): Promise<Estimate> {
  const signal = AbortSignal.timeout(TOTAL_MS);
  let problem: string | undefined;
  for (let attempt = 0; attempt < 2; attempt += 1) {
    let response: Response;
    let body: unknown;
    try {
      response = await fetcher(ENDPOINT, {
        method: "POST",
        signal,
        headers: { "Content-Type": "application/json", "x-goog-api-key": config.apiKey, "Api-Revision": "2026-05-20" },
        body: JSON.stringify({
          model: config.model,
          store: false,
          system_instruction: INSTRUCTIONS,
          input: buildInput(request, problem),
          response_format: { type: "text", mime_type: "application/json", schema: responseSchema },
          generation_config: { thinking_level: "low" },
        }),
      });
      if (!response.ok) throw failureFor(response.status);
      body = await response.json().catch((error: unknown) => {
        if (signal.aborted) throw error;
        return null;
      });
    } catch (error) {
      if (error instanceof ApiError) throw error;
      if (signal.aborted) throw new ApiError("TIMEOUT", 504, "The estimate took too long. Try again.", true);
      throw failureFor(500);
    }
    const answer = readAnswer(body);
    if ("estimate" in answer) return answer.estimate;
    problem = answer.problem;
  }
  throw new ApiError("BAD_ANSWER", 502, "The AI gave an answer that didn't make sense. Try again, or type the numbers.", true);
}
