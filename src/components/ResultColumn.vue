<script setup lang="ts">
import ResultItem from '@/components/ResultItem.vue';
import { playedVideos } from '@/utils/embed.ts';
import { useResizeObserver } from '@vueuse/core';
import { useDynamicScroller } from 'vue-virtual-scroller';
import { computed, onBeforeUnmount, shallowRef, useTemplateRef } from 'vue';
import type { SearchResult } from '@/types/search.d.ts';

/** about the height of the smallest card, in pixels */
const MIN_CARD_HEIGHT = 400;
/** how far offscreen cards are kept, in pixels */
const BUFFER = 1000;

const { expanded, heights, results, query } = defineProps<{
	expanded: Set<string>;
	heights: Map<string, number>;
	results: SearchResult[];
	query: string;
}>();

const column = useTemplateRef('column');
const range = shallowRef({ start: 0, end: 0 });

const { getItemOffset, handleResize, totalSize, vDynamicScrollerItem, vscrollData } = useDynamicScroller<SearchResult>({
	buffer: BUFFER,
	el: () => column.value ?? undefined,
	emitUpdate: true,
	items: () => results,
	keyField: 'id',
	minItemSize: MIN_CARD_HEIGHT,
	onUpdate: (start, end) => {
		range.value = { start, end };
	},
	pageMode: true
});
useResizeObserver(column, handleResize);

// the scroller's `cache` option would also overrule newer measurements
Object.assign(vscrollData.sizes, Object.fromEntries(heights));
onBeforeUnmount(() => {
	for (const [id, height] of Object.entries(vscrollData.sizes)) {
		heights.set(id, height);
	}
});

/**
 * the cards near the screen, and every video that has been played because removing those would stop them
 *
 * always in the same order and with the video as key (instead of using the scroller's own pool, which reuses elements
 * for other results), since moving an iframe also reloads it
 */
const cards = computed(() =>
	results
		.map((result, index) => ({ result, index }))
		.filter(
			({ result, index }) =>
				(index >= range.value.start && index < range.value.end) || playedVideos.has(result.id)
		)
);

function toggle(id: string): void {
	if (!expanded.delete(id)) {
		expanded.add(id);
	}
}
</script>

<template>
	<ul ref="column" class="column" :style="{ height: `${totalSize}px` }">
		<li
			v-for="{ result, index } in cards"
			:key="result.id"
			v-dynamic-scroller-item="{ item: result, active: true, index }"
			:style="{ translate: `0 ${getItemOffset(index)}px` }">
			<ResultItem
				:result="result"
				:query="query"
				:expanded="expanded.has(result.id)"
				@toggle="toggle(result.id)" />
		</li>
	</ul>
</template>
