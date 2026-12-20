// Bar length as a percentage of the longest bar in the list (0 when there is nothing to scale by).
export function barPercent(contribution: number, largest: number): number {
  if (largest <= 0) return 0
  return Math.min(100, (Math.abs(contribution) / largest) * 100)
}

// "+1.23" or "-0.45": the sign is written out so direction is never only a colour or a position.
export function signed(n: number): string {
  return `${n >= 0 ? '+' : ''}${n.toFixed(2)}`
}
