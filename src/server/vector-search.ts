import { env } from 'cloudflare:workers';
import { searchResponse } from './request.ts';
import { parseYears } from '@/utils/years.ts';
import { EMBEDDING_MODEL, shortenEmbedding, splitSegments } from './embedding.ts';
import type { SearchResult, SearchSort } from '@/types/search.d.ts';

const INSTRUCTION =
	'Given a vague description of a moment in a livestream, retrieve the transcript passage where it happens';

/** results Vectorize returns */
const MAX_SEGMENTS = 100;
/** how many video IDs fit in a filter, which can be up to 2048 bytes of JSON */
const MAX_FILTER_VIDEOS = 120;
/** characters, longer than any segment */
const MAX_SEGMENT_LENGTH = 8000;
/** how many characters the reranker gets to read of each segment */
const MAX_RERANK_LENGTH = 1500;
/** dampens the difference between the first few places when combining rankings */
const RANK_OFFSET = 60;

type SegmentRow = Omit<SearchResult, 'lines' | 'matchCount' | 'truncated'> & { start: number; excerpt: string };

const date = ({ stream_date, upload_date }: SearchResult): string => stream_date ?? upload_date;
const COMPARE: Partial<Record<SearchSort, (a: SearchResult, b: SearchResult) => number>> = {
	longest: (a, b) => b.duration - a.duration,
	newest: (a, b) => date(b).localeCompare(date(a)),
	oldest: (a, b) => date(a).localeCompare(date(b)),
	shortest: (a, b) => a.duration - b.duration
};

function buildFilter(params: URLSearchParams): VectorizeVectorMetadataFilter {
	const years = parseYears(params.get('years') ?? '');
	const kind = params.get('kind');
	return {
		...(years.length > 0 && { year: { $in: years } }),
		...(kind && { stream: kind === 'stream' })
	};
}

/** Vectorize can't search through titles, so this looks up which videos to search instead */
async function buildFilters(params: URLSearchParams): Promise<VectorizeVectorMetadataFilter[]> {
	const filter = buildFilter(params);
	const title = params.get('title');
	if (!title) {
		return [filter];
	}
	const { results } = await env.DB.prepare(
		"SELECT id FROM videos WHERE instr(lower(title || ' ' || coalesce(stream_title, '')), lower(?)) > 0"
	)
		.bind(title)
		.all<{ id: string }>();
	const ids = results.map(({ id }) => id);
	return Array.from({ length: Math.ceil(ids.length / MAX_FILTER_VIDEOS) }, (_, index) => ({
		...filter,
		video: { $in: ids.slice(index * MAX_FILTER_VIDEOS, (index + 1) * MAX_FILTER_VIDEOS) }
	}));
}

/** the closest segments that match any of the filters, as video IDs and seconds */
async function findNearest(query: string, filters: VectorizeVectorMetadataFilter[]): Promise<[string, number][]> {
	if (filters.length === 0) {
		return [];
	}
	const { data } = await env.AI.run(EMBEDDING_MODEL, { queries: [query], instruction: INSTRUCTION });
	const embedding = shortenEmbedding(data![0]!);
	const found = await Promise.all(
		filters.map(async (filter) => env.VECTORS.query(embedding, { topK: MAX_SEGMENTS, filter }))
	);
	return found
		.flatMap(({ matches }) => matches)
		.toSorted((a, b) => b.score - a.score)
		.slice(0, MAX_SEGMENTS)
		.map(({ id }) => {
			const separator = id.lastIndexOf(':');
			return [id.slice(0, separator), Number(id.slice(separator + 1))];
		});
}

/** combines the order segments are in with that of a model that compares each of them to the query */
async function rerank<T extends { text: string }>(query: string, segments: T[]): Promise<T[]> {
	if (segments.length === 0) {
		return segments;
	}
	try {
		// the generated types are missing `query`, which is only accepted from a variable
		const input = {
			query,
			contexts: segments.map(({ text }) => ({ text: text.slice(0, MAX_RERANK_LENGTH) })),
			top_k: segments.length
		};
		const { response = [] } = await env.AI.run('@cf/baai/bge-reranker-base', input);
		const scores = segments.map((_segment, index) => 1 / (RANK_OFFSET + index));
		for (const [rank, { id }] of response.toSorted((a, b) => (b.score ?? 0) - (a.score ?? 0)).entries()) {
			scores[id!]! += 1 / (RANK_OFFSET + rank);
		}
		return segments
			.map((segment, index) => ({ segment, score: scores[index]! }))
			.toSorted((a, b) => b.score - a.score)
			.map(({ segment }) => segment);
	} catch (error) {
		console.error('Reranking failed:', error);
		return segments;
	}
}

/**
 * `GET /vector`
 *
 * finds the segments closest in meaning to a description
 *
 * - `q`: the description
 * - `sort`, `kind`, `years` (e.g. `2007-2010,2012`), `title`: sorting and filtering
 */
export async function handleVectorSearch(params: URLSearchParams): Promise<Response> {
	const query = params.get('q') ?? '';
	const nearest = await findNearest(query, await buildFilters(params));
	const { results: rows } = await env.DB.prepare(
		`SELECT v.id, v.title, v.duration, v.upload_date, v.stream_title, v.stream_date, v.subtitle_filename,
			segment.value ->> 1 AS start,
			substr(v.transcript, instr(v.transcript, char(10) || (segment.value ->> 1) || char(9)), ?) AS excerpt
		 FROM json_each(?) segment JOIN videos v ON v.id = segment.value ->> 0
		 ORDER BY segment.key`
	)
		.bind(MAX_SEGMENT_LENGTH, JSON.stringify(nearest))
		.all<SegmentRow>();

	const segments = rows.flatMap(({ excerpt, start, ...video }) => {
		const [segment] = splitSegments(excerpt);
		// subtitles can have changed since they were indexed
		return segment?.start === start ? [{ video, start, text: segment.text }] : [];
	});

	const results = new Map<string, SearchResult>();
	for (const { video, start, text } of await rerank(query, segments)) {
		const result = results.get(video.id) ?? { ...video, lines: [], matchCount: 0, truncated: false };
		result.lines.push({ time: start, text });
		result.matchCount++;
		results.set(video.id, result);
	}

	const compare = COMPARE[(params.get('sort') ?? 'relevance') as SearchSort];
	const sorted = compare ? [...results.values()].toSorted(compare) : [...results.values()];
	return searchResponse({ results: sorted, total: sorted.length, exact: true, next: null });
}
