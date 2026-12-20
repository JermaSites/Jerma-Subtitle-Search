import { useSettings } from '@/composables/useSettings.ts';
import { computed, ref, shallowRef, toValue, watch } from 'vue';
import type { ComputedRef, MaybeRefOrGetter, Ref, ShallowRef } from 'vue';
import type { SearchResult, ServerResponse } from 'jerma-subtitle-search-types';

const API_URL = location.hostname === 'localhost' ? 'http://localhost:3000' : 'https://jerma-search.paulekas.eu';
const CONTEXT_LEVEL = 1;

async function fetchResults(
	query: string,
	useWordBoundaries: boolean,
	wildcardMatchLimit: number,
	start: number,
	limit: number,
	signal: AbortSignal
): Promise<ServerResponse> {
	const params = new URLSearchParams({
		q: query,
		wordBoundaries: useWordBoundaries.toString(),
		wildcardMatchLimit: wildcardMatchLimit.toString(),
		contextLevel: CONTEXT_LEVEL.toString(),
		start: start.toString(),
		limit: limit.toString()
	});

	const response = await fetch(`${API_URL}/search?${params}`, { signal });
	const data = await response.json();

	if (data.error || !response.ok) {
		throw new Error(data.message || 'Search failed');
	}

	return data;
}

interface UseSearchReturn {
	errorMessage: Ref<string>;
	/** IDs of results whose matches are all shown */
	expanded: Ref<Set<string>>;
	/** false while a new search is being retrieved */
	finished: Ref<boolean>;
	loadMore: () => void;
	response: ShallowRef<ServerResponse | null>;
	results: ShallowRef<SearchResult[]>;
	/** e.g. "Found 12 matches across 3 videos" */
	summary: ComputedRef<string>;
}

/** searches the subtitle API, restarting whenever the query or a setting that affects matching changes */
export function useSearch(query: MaybeRefOrGetter<string>): UseSearchReturn {
	const { renderAmount, useWordBoundaries, wildcardMatchLengthLimit } = useSettings();

	const results = shallowRef<SearchResult[]>([]);
	const response = shallowRef<ServerResponse | null>(null);
	const errorMessage = ref('');
	const finished = ref(false);
	const expanded = ref(new Set<string>());

	let controller: AbortController | null = null;
	let nextStart = 0;

	async function search(append: boolean): Promise<void> {
		controller?.abort();
		controller = new AbortController();

		try {
			const limit = renderAmount.value === 0 ? 10_000 : renderAmount.value;
			const data = await fetchResults(
				toValue(query),
				useWordBoundaries.value,
				wildcardMatchLengthLimit.value,
				append ? nextStart : 0,
				limit,
				controller.signal
			);

			response.value = data;
			results.value = append ? [...results.value, ...data.results] : data.results;
			nextStart = Math.min(data.totalResults, data.start + data.limit);
			finished.value = true;
			errorMessage.value = '';
		} catch (error) {
			if ((error as DOMException).name !== 'AbortError') {
				errorMessage.value = (error as Error).message;
				finished.value = true;
			}
		}
	}

	/** fetches the next page, if there is one */
	function loadMore(): void {
		if (response.value && nextStart < response.value.totalResults) {
			void search(true);
		}
	}

	watch(
		[(): string => toValue(query), useWordBoundaries, wildcardMatchLengthLimit],
		() => {
			nextStart = 0;
			finished.value = false;
			response.value = null;
			results.value = [];
			expanded.value.clear();
			void search(false);
		},
		{ immediate: true }
	);

	const summary = computed(() => {
		const total = response.value?.totalResults ?? 0;
		if (total === 0) {
			return 'Found no matches';
		}
		const matchCount = results.value.reduce((count, result) => count + result.matches.length, 0);
		return `Found ${matchCount} ${matchCount > 1 ? 'matches across' : 'match in'} ${total} ${total > 1 ? 'videos' : 'video'}`;
	});

	return { errorMessage, expanded, finished, loadMore, response, results, summary };
}
