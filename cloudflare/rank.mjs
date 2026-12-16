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
