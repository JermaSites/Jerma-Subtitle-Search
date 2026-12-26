const FIRST_YEAR = 2005;

export const allYears = (): number[] =>
	Array.from({ length: new Date().getFullYear() - FIRST_YEAR + 1 }, (_, index) => FIRST_YEAR + index);

/** reads years and ranges of them separated by commas, e.g. `2007-2010,2012` */
export function parseYears(text: string): number[] {
	const ranges = Array.from(text.matchAll(/(?<first>\d{4})(?:-(?<last>\d{4}))?/g), ({ groups }) => {
		const first = Number(groups!.first);
		return { first, last: Number(groups!.last ?? first) };
	});
	return allYears().filter((year) => ranges.some(({ first, last }) => year >= first && year <= last));
}

/** the opposite of `parseYears`, expects them to be sorted */
export function formatYears(years: number[]): string {
	const ranges: { first: number; last: number }[] = [];
	for (const year of years) {
		const range = ranges.at(-1);
		if (range?.last === year - 1) {
			range.last = year;
		} else {
			ranges.push({ first: year, last: year });
		}
	}
	return ranges.map(({ first, last }) => (first === last ? first : `${first}-${last}`)).join(',');
}
