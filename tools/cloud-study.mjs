import "../hosting/runtime.cjs";
export { ranked } from "../cloudflare/rank.mjs";

// Research commands have their own small budget. The Worker uses its existing daily limit.
export function studyClient(maxCalls) {
  const { CLOUDFLARE_ACCOUNT_ID: account, CLOUDFLARE_API_TOKEN: token } = process.env;
  if (!/^[a-f0-9]{32}$/.test(account ?? "") || !token) {
    throw Error("Set the Cloudflare account and API token in the study environment.");
  }
  const origin = "https://api.cloudflare.com/client/v4/accounts/" + account;
  let left = maxCalls;
  return async function request(path, data, method = "POST") {
    if (left-- <= 0) throw Error("Study call limit reached.");
    const lines = typeof data === "string";
    const response = await fetch(origin + path, {
      method,
      headers: {
        Authorization: "Bearer " + token,
        "Content-Type": lines ? "application/x-ndjson" : "application/json",
      },
      body: lines ? data : JSON.stringify(data),
      redirect: "error",
      signal: AbortSignal.timeout(15000),
    });
    const reply = await response.json().catch(() => null);
    if (!response.ok || reply?.success !== true || reply.result === undefined) {
      const code = reply?.errors?.[0]?.code;
      throw Error(
        `Cloudflare returned HTTP ${response.status}, code ${Number.isSafeInteger(code) ? code : "unknown"}. Check model and account access.`,
      );
    }
    return reply.result;
  };
}
