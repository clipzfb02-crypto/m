import { handleApi } from "./api";
import type { CounterObject } from "./counter";

export { CounterObject } from "./counter";

declare global {
  interface Env {
    COUNTER: DurableObjectNamespace<CounterObject>;
    AI_PROVIDER?: string;
    AI_MODEL?: string;
    AI_API_KEY?: string;
    APP_ACCESS_CODE?: string;
    DAILY_AI_LIMIT?: string;
    USDA_API_KEY?: string;
  }
}

export default {
  fetch(request, env) {
    const at = (name: string) => env.COUNTER.get(env.COUNTER.idFromName(name));
    return handleApi(request, env, {
      now: () => new Date(),
      fetcher: (input, init) => fetch(input, init),
      counter: {
        take: async (name, period, limit) => at(name).take(period, limit),
        count: async (name, period) => at(name).count(period),
      },
    });
  },
} satisfies ExportedHandler<Env>;
