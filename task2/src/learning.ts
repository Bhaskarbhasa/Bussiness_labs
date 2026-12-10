export type LearningSignal = { category: string; unchanged: boolean };

export function latestUnchangedRun(feedback: LearningSignal[], category: string): number {
  let count = 0;
  for (const item of feedback.filter((row) => row.category === category).slice(-20).reverse()) {
    if (!item.unchanged) break;
    count += 1;
  }
  return count;
}
