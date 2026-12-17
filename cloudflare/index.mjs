import { DurableObject } from "cloudflare:workers";
import { needsSignature, respond } from "./service.mjs";
import { availability, pause, reserve } from "./quota.mjs";

export class DailyBudget extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    ctx.storage.sql.exec(
      "CREATE TABLE IF NOT EXISTS quota (id INTEGER PRIMARY KEY, day INTEGER, used INTEGER)",
    );
    ctx.storage.sql.exec("CREATE TABLE IF NOT EXISTS provider_pause (id INTEGER PRIMARY KEY, day INTEGER)");
    ctx.storage.sql.exec("CREATE TABLE IF NOT EXISTS receipts (nonce TEXT PRIMARY KEY, expires INTEGER)");
  }

  availability() {
    return availability(this.ctx.storage.sql, Math.floor(Date.now() / 86400000), Number(this.env.DAILY_CALLS));
  }

  pause(day) {
    if (day === Math.floor(Date.now() / 86400000)) pause(this.ctx.storage.sql, day);
  }

  reserve(calls, receipt) {
    // Check a signed request and spend its places in the same transaction.
    const now = Math.floor(Date.now() / 1000);
    return this.ctx.storage.transactionSync(() =>
      reserve(this.ctx.storage.sql, Math.floor(now / 86400), Number(this.env.DAILY_CALLS), calls, receipt, now),
    );
  }
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname.startsWith("/api/") || needsSignature(url, env)) return respond(request, env);
    if (!env.ASSETS) return new Response("Not found", { status: 404 });
    if (["GET", "HEAD"].includes(request.method)) {
      if (url.pathname === "/") url.pathname = "/index.html";
      return env.ASSETS.fetch(new Request(url, request));
    }
    return respond(request, env);
  },
};
