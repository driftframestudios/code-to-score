import { DurableObject } from "cloudflare:workers";
import { respond } from "./service.mjs";
import { reserve } from "./quota.mjs";

export class DailyBudget extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    ctx.storage.sql.exec(
      "CREATE TABLE IF NOT EXISTS quota (id INTEGER PRIMARY KEY, day INTEGER, used INTEGER)",
    );
  }

  reserve(calls) {
    // One object owns the whole studio's allowance, independent of hostname or location.
    return reserve(
      this.ctx.storage.sql,
      Math.floor(Date.now() / 86400000),
      Number(this.env.DAILY_CALLS),
      calls,
    );
  }
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (!env.ASSETS && !url.pathname.startsWith("/api/")) {
      return new Response("Not found", { status: 404 });
    }
    if (url.pathname === "/" && ["GET", "HEAD"].includes(request.method)) {
      url.pathname = "/index.html";
      return env.ASSETS.fetch(new Request(url, request));
    }
    return respond(request, env);
  },
};
