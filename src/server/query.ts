import type { Highlight, SearchResult, TranscriptLine } from '@/types/search.d.ts';

/** characters that make up words, has to match the tokenizer in `schema.sql` */
const WORD = String.raw`\p{L}\p{N}\p{M}$%`;
/** ignored inside words, so that `dont` finds `don't` and `1000` finds `1,000` */
const IGNORED = String.raw`(?:['’‘"“”]|(?<=\d),(?=\d))*`;
/** transcripts are stored as `\n<second>\t<text>` per line */
const LINE_START = String.raw`\n\d+\t`;

/** replaces accented letters with plain ones. keeps the length the same, so positions also apply to the original */
const foldAccents = (text: string): string =>
	text.replace(/[\u00C0-\u024F\u1E00-\u1EFF]/g, (char) => char.normalize('NFD').charAt(0));

const escapeCharacter = (char: string): string => char.replace('$', () => String.raw`\$`);

/** every `*` adds another level of backtracking */
const MAX_WILDCARDS = 4;

/** the words of a phrase, phrases are separated by wildcards */
type Phrase = string[];

/** drops what the search ignores, also used on transcripts before they're indexed */
export function normalizeText(text: string): string {
	return text.replace(/['’‘"“”]/g, '').replace(/(?<=\d),(?=\d)/g, '');
}

export function parseQuery(query: string): Phrase[] {
	return query
		.split('*')
		.map(
			(phrase) =>
				normalizeText(phrase)
					.normalize('NFD')
					.replace(/\p{M}/gu, '')
					.toLowerCase()
					.match(new RegExp(`[${WORD}]+`, 'gu')) ?? []
		)
		.filter((phrase) => phrase.length > 0)
		.slice(0, MAX_WILDCARDS + 1);
}

/**
 * Glob patterns for single words that contain wildcards, for every phrase after the first
 *
 * e.g. `jer*985` is also a match for `jerma985`, and so is `j*r*985`
 */
export function wildcardWords(phrases: Phrase[]): { prefix: string; pattern: string }[][] {
	return phrases.slice(1).map((phrase, index) => {
		const patterns: { prefix: string; pattern: string }[] = [];
		let rest = `*${phrase[0]!}*`;
		// the word can start at any earlier phrase, as long as the ones in between don't contain spaces
		for (const previous of phrases.slice(0, index + 1).toReversed()) {
			const prefix = previous.at(-1)!;
			patterns.push({ prefix, pattern: `${prefix}${rest}` });
			if (previous.length > 1) {
				break;
			}
			rest = `*${prefix}${rest}`;
		}
		return patterns;
	});
}

/**
 * builds the FTS5 query
 *
 * FTS5 can't limit the distance between phrases by characters, so with wildcards this finds every video that could
 * match and leaves it to `findMatches` to check them
 *
 * @param words - the indexed words matching each of `wildcardWords`
 */
export function toFTS(phrases: Phrase[], wholeWords: boolean, words: string[][]): string {
	return phrases
		.map((phrase, index) => {
			const isLast = index === phrases.length - 1;
			const term = `"${phrase.join(' ')}"${wholeWords && isLast ? '' : '*'}`;
			const alternatives = words[index - 1]?.map((word) => `"${word}"`) ?? [];
			return `(${[term, ...alternatives].join(' OR ')})`;
		})
		.join(' AND ');
}

export function toRegex(phrases: Phrase[], wholeWords: boolean, wildcardLimit: number): RegExp {
	// what's ignored doesn't separate words in the index either, so `s` isn't a word in `let's`
	const wordStart = String.raw`(?<![${WORD}]${IGNORED}|\n)`;
	const wordEnd = `(?!${IGNORED}[${WORD}])`;
	const between = String.raw`${wordEnd}(?:${LINE_START}|[^${WORD}\n])+`;
	// either stays within a word or ends at the start of one
	const wildcard = `(?:[${WORD}'’]{0,${wildcardLimit}}?|(?:${LINE_START}|[^\\n]){0,${wildcardLimit}}?${wordStart})`;

	const pattern = phrases
		.map((phrase) => phrase.map((word) => Array.from(word, escapeCharacter).join(IGNORED)).join(between))
		.join(wildcard);
	return new RegExp(`${wordStart}${pattern}${wholeWords ? wordEnd : ''}`, 'giu');
}

/** finds the lines with matches in them, stops collecting them (but not counting) after `limit` matches */
export function findMatches(
	transcript: string,
	regex: RegExp,
	limit: number
): Pick<SearchResult, 'lines' | 'matchCount' | 'truncated'> {
	const lines: (TranscriptLine & { highlights: Highlight[] })[] = [];
	let lastPosition = -1;
	let matchCount = 0;

	for (const match of foldAccents(transcript).matchAll(regex)) {
		matchCount++;
		if (matchCount > limit) {
			continue;
		}
		const from = match.index;
		const to = from + match[0].length;
		// matches can continue on the next line, and there can be several on the same one
		let position = transcript.lastIndexOf('\n', from);
		while (position !== -1 && position < to) {
			const textStart = transcript.indexOf('\t', position) + 1;
			const nextLine = transcript.indexOf('\n', textStart);
			const textEnd = nextLine === -1 ? transcript.length : nextLine;
			const highlight = {
				start: Math.max(from, textStart) - textStart,
				end: Math.min(to, textEnd) - textStart
			};
			if (highlight.end > highlight.start) {
				if (position === lastPosition) {
					lines.at(-1)!.highlights.push(highlight);
				} else {
					lines.push({
						time: Number(transcript.slice(position + 1, textStart - 1)),
						text: transcript.slice(textStart, textEnd),
						highlights: [highlight]
					});
					lastPosition = position;
				}
			}
			position = nextLine;
		}
	}

	return { lines, matchCount, truncated: matchCount > limit };
}
