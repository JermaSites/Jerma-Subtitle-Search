import { computed } from 'vue';
import { useRouteQuery } from '@vueuse/router';
import type { ComputedRef, Ref } from 'vue';
import type { ResultsView, SearchMode, SearchSort, VideoKind } from '@/types/search.d.ts';

interface UseSearchFiltersReturn {
	/** whether anything is being filtered out */
	active: ComputedRef<boolean>;
	kind: Ref<VideoKind | ''>;
	/** `vector` searches by meaning instead of by words */
	mode: Ref<SearchMode>;
	/** the filters and sorting as API parameters */
	params: ComputedRef<Record<string, string>>;
	reset: () => void;
	sort: Ref<SearchSort>;
	title: Ref<string>;
	view: Ref<ResultsView>;
	/** e.g. `2007-2010,2012` */
	years: Ref<string>;
}

/** sorting and filtering of results, kept in the URL so that searches can be shared */
export function useSearchFilters(): UseSearchFiltersReturn {
	const sort = useRouteQuery<SearchSort>('sort', 'relevance');
	const mode = useRouteQuery<SearchMode>('mode', 'words', { mode: 'push' });
	const kind = useRouteQuery<VideoKind | ''>('kind', '');
	const years = useRouteQuery<string>('years', '');
	const title = useRouteQuery<string>('title', '');
	const view = useRouteQuery<ResultsView>('view', 'cards', {
		transform: (value) => (value === 'list' ? 'list' : 'cards')
	});

	const filters = { kind, title, years };

	const params = computed(() =>
		Object.fromEntries(
			Object.entries({ sort, ...filters })
				.map(([name, { value }]) => [name, value] as const)
				.filter(([, value]) => value)
		)
	);
	const active = computed(() => Object.values(filters).some(({ value }) => value));

	function reset(): void {
		for (const filter of Object.values(filters)) {
			filter.value = '';
		}
	}

	return { active, kind, mode, params, reset, sort, title, view, years };
}
