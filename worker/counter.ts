import { DurableObject } from "cloudflare:workers";

/** One small counter. Requests to it run one at a time, so a limit can't be overshot. */
export class CounterObject extends DurableObject {
  constructor(ctx: DurableObjectState, env: Env) {
    super(ctx, env);
    ctx.storage.sql.exec("CREATE TABLE IF NOT EXISTS counts (period TEXT PRIMARY KEY, n INTEGER NOT NULL)");
  }

  count(period: string): number {
    const [row] = this.ctx.storage.sql.exec<{ n: number }>("SELECT n FROM counts WHERE period = ?", period).toArray();
    return row?.n ?? 0;
  }

  take(period: string, limit: number): boolean {
    if (this.count(period) >= limit) return false;
    this.ctx.storage.sql.exec("DELETE FROM counts WHERE period <> ?", period);
    this.ctx.storage.sql.exec("INSERT INTO counts VALUES (?, 1) ON CONFLICT (period) DO UPDATE SET n = n + 1", period);
    return true;
  }
}
