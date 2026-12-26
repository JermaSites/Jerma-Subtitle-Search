import { plural } from '@/utils/format.ts';
import { navigation } from '@/utils/navigation.ts';
import { useSettings } from '@/composables/useSettings.ts';
import { findMatches, parseQuery, toRegex } from '@/server/query.ts';
import { computed, onScopeDispose, reactive, ref, shallowReactive, shallowRef, toValue, watch } from 'vue';
import type { ComputedRef, MaybeRefOrGetter, Ref, ShallowRef } from 'vue';
import type { ResultsView, SearchMode, SearchResponse, SearchResult } from '@/types/search.d.ts';

const API_URL = location.hostname === 'localhost' ? 'http://localhost:3000' : 'https://search.bergbok.computer';

const MAX_RECENT = 10;

interface SearchState extends SearchResponse {
	/** IDs of results whose matches are all shown */
	expanded: Set<string>;
	/** measured heights of results by video ID, so that offscreen ones take up the right amount of space */
	heights: Record<ResultsView, Map<string, number>>;
	scroll: number;
}

const createState = (): SearchState =>
	shallowReactive({
		exact: true,
		expanded: reactive(new Set<string>()),
		heights: { cards: new Map(), list: new Map() },
		next: 0,
		results: [],
		scroll: 0,
		total: 0
	});

const recentSearches = new Map<string, SearchState>();

interface UseSearchReturn {
	/** false if the search itself is the problem, trying again would give the same error */
	canRetry: Ref<boolean>;
	errorMessage: Ref<string>;
	hasMore: ComputedRef<boolean>;
	/** identifies the search, including its filters */
	key: ComputedRef<string>;
	/** replaces a result whose matches were cut off with the full version */
	loadAllMatches: (id: string) => Promise<void>;
	loading: Ref<boolean>;
	/** @param limit - how many videos to load, the server decides by default */
	loadMore: (limit?: number) => Promise<void>;
	/** where to scroll to once the results are there, after going back to a search */
	restoredScroll: Ref<number | null>;
	/** `search.results`, with matches marked */
	results: ComputedRef<SearchResult[]>;
	retry: () => Promise<void>;
	search: ShallowRef<SearchState>;
	/** e.g. "Found 12 matches across 3 videos" */
	summary: ComputedRef<string>;
}

function describeError(error: unknown): string {
	// `fetch` throws these when the server can't be reached at all
	if (error instanceof TypeError) {
		return "Couldn't reach the search server";
	}
	return error instanceof Error ? error.message : String(error);
}

/** searches the subtitles, restarting whenever the query, filters or a setting that affects matching changes */
export function useSearch(
	query: MaybeRefOrGetter<string>,
	filters: MaybeRefOrGetter<Record<string, string>>,
	mode: MaybeRefOrGetter<SearchMode>
): UseSearchReturn {
	const { useWordBoundaries, wildcardMatchLengthLimit } = useSettings();

	const search = shallowRef(createState());
	const errorMessage = ref('');
	const canRetry = ref(true);
	const loading = ref(false);
	const restoredScroll = ref<number | null>(null);

	let controller = new AbortController();
	let failed: (() => Promise<void>) | null = null;
	/** the page that's being loaded while `loading` is true */
	let pending = Promise.resolve();

	const isVectorSearch = computed(() => toValue(mode) === 'vector');
	const endpoint = computed(() => (isVectorSearch.value ? 'vector' : 'search'));
	const params = computed(() => ({
		q: toValue(query),
		...toValue(filters),
		...(!isVectorSearch.value && useWordBoundaries.value && { words: '1' }),
		...(!isVectorSearch.value &&
			toValue(query).includes('*') && { wildcard: wildcardMatchLengthLimit.value.toString() })
	}));
	const key = computed(() => `${endpoint.value}?${new URLSearchParams(params.value)}`);
	const hasMore = computed(() => search.value.next !== null);

	async function request(extra: Record<string, string>): Promise<SearchResponse> {
		const response = await fetch(
			`${API_URL}/${endpoint.value}?${new URLSearchParams({ ...params.value, ...extra })}`,
			{
				signal: controller.signal
			}
		);
		const data = await response.json<SearchResponse & { message?: string }>().catch(() => null);
		if (!data) {
			throw new Error(`The search server had a problem (${response.status}), try again later`);
		}
		if (!response.ok) {
			canRetry.value = response.status !== 400;
			throw new Error(data.message ?? 'Search failed');
		}
		return data;
	}

	async function loadPage(limit?: number): Promise<void> {
		const current = search.value;
		if (current.next === null) {
			return;
		}
		const { signal } = controller;
		loading.value = true;
		errorMessage.value = '';

		try {
			const data = await request({
				offset: current.next.toString(),
				...(limit && { limit: limit.toString() })
			});
			Object.assign(current, data, { results: [...current.results, ...data.results] });
		} catch (error) {
			if (!signal.aborted) {
				errorMessage.value = describeError(error);
				// eslint-disable-next-line no-use-before-define -- they need each other
				failed = loadMore;
			}
		} finally {
			// a newer search has its own loading state
			if (!signal.aborted) {
				loading.value = false;
			}
		}
	}

	/** waits for the page that's already being loaded, if there is one */
	async function loadMore(limit?: number): Promise<void> {
		if (!loading.value) {
			pending = loadPage(limit);
		}
		await pending;
	}

	async function loadAllMatches(id: string): Promise<void> {
		const current = search.value;
		const { signal } = controller;
		errorMessage.value = '';
		try {
			const { results: full } = await request({ video: id });
			current.results = current.results.map((result) => (result.id === id ? (full[0] ?? result) : result));
		} catch (error) {
			if (!signal.aborted) {
				errorMessage.value = describeError(error);
				failed = async (): Promise<void> => loadAllMatches(id);
			}
		}
	}

	/** the key `search` belongs to, `key` can already be for the next page when this one is left */
	let searchKey = key.value;

	/** has to be called before the page changes, to get the right scroll position */
	function remember(previousKey: string): void {
		if (search.value.results.length === 0) {
			return;
		}
		search.value.scroll = window.scrollY;
		// moves it to the end if it was already there
		recentSearches.delete(previousKey);
		recentSearches.set(previousKey, search.value);
		if (recentSearches.size > MAX_RECENT) {
			recentSearches.delete(recentSearches.keys().next().value!);
		}
	}

	watch(
		key,
		(current, previous) => {
			if (previous !== undefined) {
				remember(previous);
			}
			controller.abort();
			controller = new AbortController();
			loading.value = false;
			errorMessage.value = '';
			canRetry.value = true;

			searchKey = current;
			const recent = recentSearches.get(current);
			search.value = recent ?? createState();
			restoredScroll.value = recent && navigation.isTraversal ? recent.scroll : null;
			if (!recent) {
				void loadMore();
			}
		},
		{ immediate: true }
	);
	onScopeDispose(() => {
		remember(searchKey);
		controller.abort();
	});

	/** vector search doesn't look for the words themselves, so matches are only marked here */
	const results = computed(() => {
		const { results: plain } = search.value;
		const phrases = parseQuery(toValue(query));
		if (!isVectorSearch.value || phrases.length === 0) {
			return plain;
		}
		const regex = toRegex(phrases, useWordBoundaries.value, wildcardMatchLengthLimit.value);
		// oxlint-disable-next-line oxc/no-map-spread
		return plain.map((result) => ({
			...result,
			lines: result.lines.map(
				(line) => findMatches(`\n${line.time}\t${line.text}`, regex, Infinity).lines[0] ?? line
			)
		}));
	});

	const summary = computed(() => {
		const { exact, results: found, total } = search.value;
		const count = found.length;
		if (hasMore.value) {
			return `Found in ${exact ? '' : 'up to '}${plural(total, 'video')}, showing the first ${count}`;
		}
		const matches = found.reduce((sum, result) => sum + result.matchCount, 0);
		if (isVectorSearch.value && count > 0) {
			return `Closest ${plural(matches, 'segment')}, from ${plural(count, 'video')}`;
		}
		return count === 0 ? 'Found no matches' : `Found ${plural(matches, 'match')} across ${plural(count, 'video')}`;
	});

	async function retry(): Promise<void> {
		errorMessage.value = '';
		await failed?.();
	}

	return {
		canRetry,
		errorMessage,
		hasMore,
		key,
		loadAllMatches,
		loading,
		loadMore,
		restoredScroll,
		results,
		retry,
		search,
		summary
	};
}
