import { env } from 'cloudflare:workers';
import { parseYears } from '@/utils/years.ts';
import { errorResponse, searchResponse } from './request.ts';
import { findMatches, parseQuery, toFTS, toRegex, wildcardWords } from './query.ts';
import type { SearchResult, SearchSort } from '@/types/search.d.ts';

const PAGE_SIZE = 20;
const MAX_PAGE_SIZE = 50;
/** wildcard searches go through up to this many candidates to fill a page */
const MAX_SCANNED = 100;
/** per video, the rest can be requested with `video` */
const MAX_MATCHES = 200;
const MAX_WILDCARD_LIMIT = 500;
const MAX_WILDCARD_WORDS = 500;

const ORDER: Record<SearchSort, string> = {
	longest: 'v.duration DESC',
	newest: 'v.date DESC',
	oldest: 'v.date',
	relevance: 'rank',
	shortest: 'v.duration'
};

type VideoRow = Omit<SearchResult, 'lines' | 'matchCount' | 'truncated'> & { transcript: string };

const toInteger = (value: string | null, fallback: number, max: number): number => {
	const number = Number.parseInt(value ?? '', 10);
	return Number.isNaN(number) ? fallback : Math.min(Math.max(number, 0), max);
};

/** the indexed words matching each of `wildcardWords` */
async function expandWildcards(phrases: string[][]): Promise<string[][]> {
	const wildcards = wildcardWords(phrases);
	if (wildcards.length === 0) {
		return [];
	}
	const results = await env.DB.batch<{ term: string }>(
		wildcards
			.flat()
			.map(({ prefix, pattern }) =>
				env.DB.prepare(
					'SELECT term FROM terms WHERE term >= ?1 AND term < ?2 AND term GLOB ?3 ORDER BY doc DESC LIMIT ?4'
				).bind(prefix, `${prefix}\u{10FFFF}`, pattern, MAX_WILDCARD_WORDS)
			)
	);
	const words = results.map(({ results: rows }) => rows.map(({ term }) => term));
	return wildcards.map((patterns) => words.splice(0, patterns.length).flat());
}

function buildFilters(params: URLSearchParams, match: string): { conditions: string[]; bindings: string[] } {
	const years = parseYears(params.get('years') ?? '');
	const filters: [condition: string, value: string | null][] = [
		['transcripts MATCH ?', match],
		['v.id = ?', params.get('video')],
		[
			'CAST(substr(v.date, 1, 4) AS INTEGER) IN (SELECT value FROM json_each(?))',
			years.length > 0 ? JSON.stringify(years) : null
		],
		["instr(lower(v.title || ' ' || coalesce(v.stream_title, '')), lower(?)) > 0", params.get('title')]
	];
	const active = filters.filter((filter): filter is [string, string] => Boolean(filter[1]));
	const conditions = active.map(([condition]) => condition);

	const kind = params.get('kind');
	if (kind === 'stream' || kind === 'video') {
		// the date isn't known for every stream
		conditions.push(`coalesce(v.stream_title, v.stream_date) IS ${kind === 'stream' ? 'NOT NULL' : 'NULL'}`);
	}
	return { conditions, bindings: active.map(([, value]) => value) };
}

/**
 * `GET /search`
 *
 * - `q`: the search query, `*` matches anything
 * - `words`: `1` to only match whole words
 * - `wildcard`: how many characters a `*` can match
 * - `sort`, `kind`, `years` (e.g. `2007-2010,2012`), `title`: sorting and filtering
 * - `offset`: `next` from the previous page
 * - `limit`: how many videos to return
 * - `video`: only search this video, without a limit on matches
 */
export async function handleSearch(params: URLSearchParams): Promise<Response> {
	const query = params.get('q') ?? '';
	const phrases = parseQuery(query);
	if (phrases.length === 0) {
		return errorResponse('Search for at least one letter or number', 400);
	}

	const wholeWords = params.get('words') === '1';
	const wildcardLimit = toInteger(params.get('wildcard'), 100, MAX_WILDCARD_LIMIT);
	const pageSize = toInteger(params.get('limit'), PAGE_SIZE, MAX_PAGE_SIZE) || PAGE_SIZE;
	const sort = params.get('sort') ?? 'relevance';
	const video = params.get('video');
	const exact = phrases.length === 1;
	const regex = toRegex(phrases, wholeWords, wildcardLimit);

	const { conditions, bindings } = buildFilters(params, toFTS(phrases, wholeWords, await expandWildcards(phrases)));
	const matching = `FROM transcripts JOIN videos v ON v.rowid = transcripts.rowid WHERE ${conditions.join(' AND ')}`;
	const order = ORDER[sort as SearchSort] ?? ORDER.relevance;
	// transcripts are only read for the rows that end up on the page
	const page = env.DB.prepare(
		`SELECT v.id, v.title, v.duration, v.upload_date, v.stream_title, v.stream_date, v.subtitle_filename, v.transcript
		 FROM (
			SELECT v.rowid AS id, row_number() OVER (ORDER BY ${order}, v.rowid) AS position
			${matching}
			ORDER BY position LIMIT ? OFFSET ?
		 ) page JOIN videos v ON v.rowid = page.id
		 ORDER BY page.position`
	);

	const results: SearchResult[] = [];
	let offset = toInteger(params.get('offset'), 0, Number.MAX_SAFE_INTEGER);
	const lastOffset = offset + MAX_SCANNED;
	let total = 0;

	// without wildcards every candidate is a match, so this only goes around once
	do {
		// eslint-disable-next-line no-await-in-loop -- depends on how many of the previous candidates matched
		const [count, rows] = await env.DB.batch([
			env.DB.prepare(`SELECT count(*) AS total ${matching}`).bind(...bindings),
			page.bind(...bindings, pageSize, offset)
		]);
		[{ total }] = count!.results as [{ total: number }];

		for (const { transcript, ...row } of rows!.results as VideoRow[]) {
			offset++;
			const found = findMatches(transcript, regex, video ? Infinity : MAX_MATCHES);
			if (found.matchCount > 0) {
				results.push({ ...row, ...found });
			}
			if (results.length === pageSize) {
				break;
			}
		}
	} while (results.length < pageSize && offset < Math.min(total, lastOffset));

	return searchResponse({ results, total, exact, next: offset < total ? offset : null });
}
