import { analyzeRequestSchema, MAX_BODY, type AiStatus, type Estimate } from "../shared/estimate";
import { DEMO_ESTIMATE } from "./demo";
import { ApiError } from "./errors";
import { lookUpBarcode, searchFoods } from "./foods";
import { analyzeWithGemini } from "./gemini";

export interface Settings {
  AI_PROVIDER?: string;
  AI_MODEL?: string;
  AI_API_KEY?: string;
  APP_ACCESS_CODE?: string;
  DAILY_AI_LIMIT?: string;
  USDA_API_KEY?: string;
}

/** Counts things per period. Backed by a Durable Object in production. */
export interface Counter {
  /** Adds one unless the limit is already reached. Returns whether it was allowed. */
  take(counter: string, period: string, limit: number): Promise<boolean>;
  count(counter: string, period: string): Promise<number>;
}

export interface Dependencies {
  counter: Counter;
  fetcher: typeof fetch;
  now: () => Date;
}

const DEFAULT_MODEL = "gemini-helium";
const DEFAULT_DAILY_LIMIT = 40;
const MAX_WRONG_CODES = 10;
/** USDA allows 1,000 searches an hour per key, and Open Food Facts 15 products a minute. */
const HOURLY_SEARCHES = 900;
const HOURLY_SEARCHES_EACH = 300;
const PRODUCTS_A_MINUTE = 14;

const isDemo = (settings: Settings) => !settings.AI_PROVIDER || settings.AI_PROVIDER === "demo";

function statusOf(settings: Settings): AiStatus {
  return isDemo(settings)
    ? { provider: "demo", providerName: "Demo", needsCode: false }
    : { provider: "gemini", providerName: "Google Gemini", needsCode: true };
}

async function sameText(a: string, b: string): Promise<boolean> {
  const digest = async (text: string) => new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)));
  const [left, right] = await Promise.all([digest(a), digest(b)]);
  return left.reduce((difference, byte, i) => difference | (byte ^ (right[i] ?? 0)), 0) === 0;
}

/** Headers only carry plain characters, so the browser encodes the code. */
function decode(value: string): string {
  try {
    return decodeURIComponent(value);
  } catch {
    return value;
  }
}

async function checkCode(request: Request, expected: string, { counter, now }: Dependencies): Promise<void> {
  const client = `codes:${clientOf(request)}`;
  const hour = now().toISOString().slice(0, 13);
  if ((await counter.count(client, hour)) >= MAX_WRONG_CODES) {
    throw new ApiError("LOCKED", 429, "Too many wrong access codes. Try again in an hour.");
  }
  const given = decode(request.headers.get("X-Access-Code") ?? "");
  if (given && (await sameText(given, expected))) return;
  if (given) await counter.take(client, hour, MAX_WRONG_CODES);
  throw new ApiError("CODE_REQUIRED", 401, given ? "That access code isn't right." : "Enter your access code to use estimates.");
}

const clientOf = (request: Request) => request.headers.get("CF-Connecting-IP") ?? "unknown";

/** Both databases limit how often this server may ask, so other sites can't use up the allowance. */
async function guardLookup(request: Request, kind: "search" | "product", { counter, now }: Dependencies): Promise<void> {
  if (request.headers.get("Sec-Fetch-Site") === "cross-site") throw new ApiError("FORBIDDEN", 403, "Open the app itself to look up foods.");
  const time = now().toISOString();
  const allowed =
    kind === "product"
      ? await counter.take("products", time.slice(0, 16), PRODUCTS_A_MINUTE)
      : (await counter.take(`searches:${clientOf(request)}`, time.slice(0, 13), HOURLY_SEARCHES_EACH)) &&
        (await counter.take("searches", time.slice(0, 13), HOURLY_SEARCHES));
  if (!allowed) throw new ApiError("PROVIDER_BUSY", 429, "Too many lookups just now. Try again later, or type the numbers.", true);
}

async function readBody(request: Request): Promise<unknown> {
  const tooLarge = new ApiError("TOO_LARGE", 413, "That photo is too large. Try another one.");
  if (Number(request.headers.get("Content-Length") ?? 0) > MAX_BODY) throw tooLarge;
  const text = await request.text();
  if (text.length > MAX_BODY) throw tooLarge;
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}

async function analyze(request: Request, settings: Settings, deps: Dependencies): Promise<Estimate> {
  const origin = request.headers.get("Origin");
  if (origin && origin !== new URL(request.url).origin) throw new ApiError("FORBIDDEN", 403, "Open the app itself to use estimates.");

  const demo = isDemo(settings);
  if (!demo) {
    // Fail closed: without a code, anyone who finds the address could use up the quota.
    if (settings.AI_PROVIDER !== "gemini" || !settings.AI_API_KEY || !settings.APP_ACCESS_CODE) {
      throw new ApiError("SETUP_REQUIRED", 503, "AI estimates aren't set up yet. The server needs an AI key and an access code.");
    }
    await checkCode(request, settings.APP_ACCESS_CODE, deps);
  }

  const input = analyzeRequestSchema.safeParse(await readBody(request));
  if (!input.success) throw new ApiError("BAD_REQUEST", 400, "Add a photo or a short description.");
  if (demo) return DEMO_ESTIMATE;

  const configured = Number(settings.DAILY_AI_LIMIT);
  const limit = Number.isInteger(configured) && configured > 0 ? configured : DEFAULT_DAILY_LIMIT;
  if (!(await deps.counter.take("estimates", deps.now().toISOString().slice(0, 10), limit))) {
    throw new ApiError("DAILY_LIMIT", 429, `You've used all ${limit} estimates for today. You can still type the numbers.`);
  }
  return analyzeWithGemini(
    input.data,
    { apiKey: settings.AI_API_KEY ?? "", model: settings.AI_MODEL || DEFAULT_MODEL },
    deps.fetcher,
  );
}

const json = (body: unknown, status = 200) =>
  Response.json(body, { status, headers: { "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" } });

export async function handleApi(request: Request, settings: Settings, deps: Dependencies): Promise<Response> {
  try {
    const { pathname, searchParams } = new URL(request.url);
    const route = `${request.method} ${pathname}`;
    if (route === "GET /api/status") return json(statusOf(settings));
    if (route === "POST /api/analyze") return json({ estimate: await analyze(request, settings, deps) });
    if (route === "GET /api/foods") {
      await guardLookup(request, "search", deps);
      // DEMO_KEY is USDA's public trial key. It allows only a few searches an hour.
      return json({ foods: await searchFoods(searchParams.get("q") ?? "", settings.USDA_API_KEY || "DEMO_KEY", deps.fetcher) });
    }
    const barcode = /^GET \/api\/barcode\/(\d+)$/.exec(route)?.[1];
    if (barcode) {
      await guardLookup(request, "product", deps);
      return json(await lookUpBarcode(barcode, deps.fetcher));
    }
    throw new ApiError("NOT_FOUND", 404, "Not found.");
  } catch (error) {
    // Unexpected errors are described only in general terms: details could contain private data.
    const known = error instanceof ApiError ? error : new ApiError("PROVIDER_ERROR", 500, "Something went wrong on the server. Try again.", true);
    return json({ error: { code: known.code, message: known.message, retryable: known.retryable } }, known.status);
  }
}
