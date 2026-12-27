import { beforeEach, describe, expect, it, vi } from "vitest";
import { handleApi, type Counter, type Settings } from "../../worker/api";
import { DEMO_ESTIMATE } from "../../worker/demo";

const live: Settings = { AI_PROVIDER: "gemini", AI_API_KEY: "secret-key", APP_ACCESS_CODE: "open sesame", DAILY_AI_LIMIT: "3" };
const answer = (estimate: unknown) =>
  Response.json({ steps: [{ type: "thought" }, { type: "model_output", content: [{ type: "text", text: JSON.stringify(estimate) }] }] });

let counts: Map<string, number>;
let fetcher: ReturnType<typeof vi.fn<typeof fetch>>;
let now: Date;
const counter: Counter = {
  count: async (name, period) => counts.get(name + period) ?? 0,
  take: async (name, period, limit) => {
    const n = counts.get(name + period) ?? 0;
    if (n >= limit) return false;
    counts.set(name + period, n + 1);
    return true;
  },
};
beforeEach(() => {
  counts = new Map();
  now = new Date("2026-12-26T12:00:00Z");
  fetcher = vi.fn<typeof fetch>(async () => answer(DEMO_ESTIMATE));
});

async function post(body: unknown, { settings = live, code = "open sesame", headers = {} as Record<string, string> } = {}) {
  const request = new Request("https://app.test/api/analyze", {
    method: "POST",
    headers: { ...(code && { "X-Access-Code": code }), ...headers },
    body: typeof body === "string" ? body : JSON.stringify(body),
  });
  const response = await handleApi(request, settings, { counter, fetcher, now: () => now });
  return { status: response.status, body: (await response.json()) as { estimate?: unknown; error?: { code: string; message: string; retryable: boolean } } };
}
const sent = (call = 0) => JSON.parse(String(fetcher.mock.calls[call]?.[1]?.body)) as Record<string, unknown>;

describe("food lookups", () => {
  const get = async (path: string, headers: Record<string, string> = {}, settings: Settings = {}) => {
    const response = await handleApi(new Request(`https://app.test${path}`, { headers }), settings, { counter, fetcher, now: () => now });
    return { status: response.status, body: (await response.json()) as { foods?: unknown[]; hasCalories?: boolean; error?: { code: string } } };
  };

  it("search with the server's key, or the public trial key", async () => {
    fetcher.mockImplementation(async () => Response.json({ foods: [] }));
    expect((await get("/api/foods?q=rice")).body).toEqual({ foods: [] });
    expect(String(fetcher.mock.calls[0]?.[0])).toContain("api_key=DEMO_KEY");
    await get("/api/foods?q=rice", {}, { USDA_API_KEY: "mine" });
    expect(String(fetcher.mock.calls[1]?.[0])).toContain("api_key=mine");
  });

  it("look up a product and return it unwrapped", async () => {
    fetcher.mockImplementation(async () => Response.json({ product: { product_name: "Oats" } }));
    expect((await get("/api/barcode/4006381333931")).body).toMatchObject({ hasCalories: false, food: { name: "Oats" } });
    expect((await get("/api/barcode/abc")).status).toBe(404);
  });

  it("refuse other sites and stay under the databases' limits", async () => {
    expect((await get("/api/foods?q=rice", { "Sec-Fetch-Site": "cross-site" })).status).toBe(403);
    fetcher.mockImplementation(async () => Response.json({ product: { product_name: "Oats" } }));
    for (let i = 0; i < 14; i += 1) expect((await get("/api/barcode/4006381333931")).status).toBe(200);
    expect((await get("/api/barcode/4006381333931")).body.error?.code).toBe("PROVIDER_BUSY");
    now = new Date("2026-12-26T12:01:00Z");
    expect((await get("/api/barcode/4006381333931")).status).toBe(200);
  });
});

describe("demo mode", () => {
  it("answers with sample data and never contacts a provider", async () => {
    expect((await post({ text: "eggs" }, { settings: {}, code: "" })).body.estimate).toEqual(DEMO_ESTIMATE);
    expect(fetcher).not.toHaveBeenCalled();
    const status = await handleApi(new Request("https://app.test/api/status"), {}, { counter, fetcher, now: () => now });
    expect(await status.json()).toEqual({ provider: "demo", providerName: "Demo", needsCode: false });
  });
});

describe("a live estimate", () => {
  it("sends the documented request and nothing is stored by the provider", async () => {
    const { status, body } = await post({ photo: "/9j/abc", text: "rice", corrections: [{ name: "Rice", estimatedGrams: 150, actualGrams: 220 }] });
    expect(status).toBe(200);
    expect(body.estimate).toEqual(DEMO_ESTIMATE);
    expect(fetcher.mock.calls[0]?.[0]).toBe("https://generativelanguage.googleapis.com/v1beta/interactions");
    expect(sent()).toMatchObject({ model: "gemini-helium", store: false, response_format: { type: "text", mime_type: "application/json" } });
    const input = JSON.stringify(sent().input);
    expect(input).toContain('{"type":"image","data":"/9j/abc","mime_type":"image/jpeg"}');
    expect(input).toContain("Rice: estimated 150 g, corrected to 220 g");
  });

  it("retries once with the reason when the answer is unusable", async () => {
    fetcher.mockResolvedValueOnce(answer({ isFood: true }));
    expect((await post({ text: "rice" })).status).toBe(200);
    expect(JSON.stringify(sent(1).input)).toContain("previous answer was rejected");
    fetcher.mockImplementation(async () => answer("nonsense"));
    const failed = await post({ text: "rice" });
    expect(failed.body.error).toMatchObject({ code: "BAD_ANSWER", retryable: true });
    expect(fetcher).toHaveBeenCalledTimes(4);
  });

  it.each([[429, "PROVIDER_BUSY", true], [403, "SETUP_REQUIRED", false], [500, "PROVIDER_ERROR", true]])(
    "explains provider status %i without leaking details", async (status, code, retryable) => {
      fetcher.mockResolvedValue(new Response("internal: secret-key", { status }));
      const { body } = await post({ text: "rice" });
      expect(body.error).toMatchObject({ code, retryable });
      expect(JSON.stringify(body)).not.toContain("secret-key");
    });

  it("reports a timeout", async () => {
    const timeout = vi.spyOn(AbortSignal, "timeout").mockReturnValue(AbortSignal.abort());
    fetcher.mockRejectedValue(new DOMException("aborted", "AbortError"));
    expect((await post({ text: "rice" })).body.error?.code).toBe("TIMEOUT");
    timeout.mockRestore();
  });
});

describe("protection", () => {
  it("refuses to run live without a key or an access code", async () => {
    for (const missing of ["AI_API_KEY", "APP_ACCESS_CODE"] as const) {
      expect((await post({ text: "rice" }, { settings: { ...live, [missing]: "" } })).body.error?.code).toBe("SETUP_REQUIRED");
    }
    expect((await post({ text: "rice" }, { settings: { ...live, AI_PROVIDER: "other" } })).body.error?.code).toBe("SETUP_REQUIRED");
    expect(fetcher).not.toHaveBeenCalled();
  });

  it("locks out guessing for an hour, per address, even with the right code", async () => {
    const from = (ip: string, code: string) => post({ text: "rice" }, { code, headers: { "CF-Connecting-IP": ip } });
    expect((await from("1.1.1.1", "")).status).toBe(401);
    for (let i = 0; i < 10; i += 1) expect((await from("1.1.1.1", "guess")).status).toBe(401);
    expect((await from("1.1.1.1", "open sesame")).body.error?.code).toBe("LOCKED");
    expect((await from("2.2.2.2", "open sesame")).status).toBe(200);
    now = new Date("2026-12-26T13:00:00Z");
    expect((await from("1.1.1.1", "open sesame")).status).toBe(200);
  });

  it("stops at the daily limit and starts again the next day", async () => {
    for (let i = 0; i < 3; i += 1) expect((await post({ text: "rice" })).status).toBe(200);
    expect((await post({ text: "rice" })).body.error).toMatchObject({ code: "DAILY_LIMIT", retryable: false });
    now = new Date("2026-12-27T00:00:00Z");
    expect((await post({ text: "rice" })).status).toBe(200);
  });

  it("doesn't use up the limit on bad requests", async () => {
    for (const body of ["not json", {}, { text: "  " }, { text: "a".repeat(501) }, { photo: "iVBORw0" }]) {
      expect((await post(body)).status).toBe(400);
    }
    expect((await post("x".repeat(2_000_001))).status).toBe(413);
    expect(counts.size).toBe(0);
  });

  it("refuses other sites and unknown routes", async () => {
    expect((await post({ text: "rice" }, { headers: { Origin: "https://evil.test" } })).status).toBe(403);
    expect((await post({ text: "rice" }, { headers: { Origin: "https://app.test" } })).status).toBe(200);
    const response = await handleApi(new Request("https://app.test/api/nope"), live, { counter, fetcher, now: () => now });
    expect(response.status).toBe(404);
  });
});
