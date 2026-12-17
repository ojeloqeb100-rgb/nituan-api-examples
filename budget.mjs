const values = process.argv.slice(2)
if (![0, 5].includes(values.length) || values.some(v => !/^\d{1,6}$/.test(v))) {
  throw Error('Expected five integers: candidates winners extraRenders draftCents finalCents')
}
const [candidates, winners, extra, draft, final] = values.length
  ? values.map(Number) : [12, 3, 0, 6, 15]
if (!candidates || !winners || winners > candidates || !draft || !final) {
  throw Error('Use positive counts and prices. Winners cannot exceed candidates.')
}
const direct = candidates * final
const staged = candidates * draft + (winners + extra) * final
const usd = cents => (cents / 100).toFixed(2)
console.log(`Direct: USD ${usd(direct)} | Draft first: USD ${usd(staged)} | Savings: USD ${usd(direct - staged)}`)
