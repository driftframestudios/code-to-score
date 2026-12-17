// Public status never exposes counters, account details or a visitor's request.
export function availability(sql, today, limit) {
  const row = sql.exec("SELECT day, used FROM quota WHERE id = 1").toArray()[0];
  const left = limit - (row?.day === today ? row.used : 0);
  const paused = sql.exec("SELECT day FROM provider_pause WHERE day >= ?", today).toArray().length;
  return paused || left <= 0 ? "daily" : left === 1 ? "single" : "open";
}

export function pause(sql, day) {
  sql.exec("INSERT OR REPLACE INTO provider_pause VALUES (1, ?)", day);
}

// One transaction owns each receipt. A comparison reserves both places together.
// Advance only to a later UTC day, even after a clock correction.
export function reserve(sql, today, limit, calls, receipt, now) {
  if (!Number.isSafeInteger(limit) || ![1, 2].includes(calls) || calls > limit) return false;
  if (sql.exec("SELECT day FROM provider_pause WHERE day >= ?", today).toArray().length) return false;
  if (receipt) {
    if (now > receipt.expires) return false;
    sql.exec("DELETE FROM receipts WHERE expires < ?", now);
    if (sql.exec("SELECT nonce FROM receipts WHERE nonce = ?", receipt.nonce).toArray().length) return false;
  }
  const result = sql.exec(
    `INSERT INTO quota (id, day, used) VALUES (1, ?, ?)
     ON CONFLICT(id) DO UPDATE SET
       used = CASE WHEN excluded.day > day THEN excluded.used ELSE used + excluded.used END,
       day = excluded.day
     WHERE excluded.day > day OR (excluded.day = day AND used + excluded.used <= ?)
     RETURNING used`,
    today,
    calls,
    limit,
  );
  if (result.toArray().length !== 1) return false;
  if (receipt) sql.exec("INSERT INTO receipts VALUES (?, ?)", receipt.nonce, receipt.expires);
  return true;
}
