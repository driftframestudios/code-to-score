// Single conditional statement. A two-part comparison gets both places or neither.
// Advance only to a later UTC day, even after a clock correction.
export function reserve(sql, today, limit, calls) {
  if (!Number.isSafeInteger(limit) || ![1, 2].includes(calls) || calls > limit) return false;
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
  return result.toArray().length === 1;
}
