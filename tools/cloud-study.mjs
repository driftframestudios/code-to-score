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

export function ranked(answer, options) {
  const p = answer?.probabilities;
  const valid = (n) => Number.isFinite(n) && n >= 0 && n <= 1;
  if (
    answer?.type !== "choice" ||
    !valid(answer.confidence) ||
    !p ||
    Array.isArray(p) ||
    Object.keys(p).length !== options.length ||
    !options.every((k) => Object.hasOwn(p, k) && valid(p[k])) ||
    Math.abs(options.reduce((sum, k) => sum + p[k], 0) - 1) > 0.005 ||
    !options.includes(answer.choice) ||
    options.some((k) => p[k] > p[answer.choice])
  ) {
    throw Error("Check the offered choices and their probabilities.");
  }
  const order = options.filter((k) => k !== answer.choice).sort((a, b) => p[b] - p[a]);
  return { choice: answer.choice, alternative: order[0] };
}
