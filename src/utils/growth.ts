import type { Growth } from '@/types/stats.d.ts';

/** adds up counts by month until now, anything before `firstYear` is part of the first month */
export function findGrowth(firstYear: number, entries: { date: string; count: number }[]): Growth {
	const now = new Date();
	const perMonth = Array.from({ length: (now.getUTCFullYear() - firstYear) * 12 + now.getUTCMonth() + 1 }, () => 0);
	for (const { date, count } of entries) {
		// some dates are only a year
		const [year, month = 1] = date.split('-').map(Number);
		const index = (year! - firstYear) * 12 + month - 1;
		perMonth[Math.min(Math.max(index, 0), perMonth.length - 1)]! += count;
	}
	let total = 0;
	return {
		months: perMonth.map((_count, index) => new Date(Date.UTC(firstYear, index)).toISOString().slice(0, 7)),
		totals: perMonth.map((count) => (total += count))
	};
}
