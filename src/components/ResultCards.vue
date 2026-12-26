<script setup lang="ts">
import ResultColumn from '@/components/ResultColumn.vue';
import { useElementSize } from '@vueuse/core';
import { playedVideos } from '@/utils/embed.ts';
import { computed, onUnmounted, ref, useTemplateRef, watch } from 'vue';
import type { SearchResult } from '@/types/search.d.ts';

const MAX_COLUMNS = 4;
/** in rem */
const MIN_COLUMN_WIDTH = 21;
const GAP = 1.6;

const { expanded, heights, results, query } = defineProps<{
	expanded: Set<string>;
	heights: Map<string, number>;
	results: SearchResult[];
	query: string;
}>();

const columnCount = ref(0);
const { width } = useElementSize(useTemplateRef('list'));
watch(width, (value) => {
	// phones rotate for fullscreen videos, moving cards to other columns would stop the video
	if (value === 0 || document.fullscreenElement) {
		return;
	}
	const rem = Number.parseFloat(getComputedStyle(document.documentElement).fontSize);
	const fitting = Math.floor((value / rem + GAP) / (MIN_COLUMN_WIDTH + GAP));
	columnCount.value = Math.min(Math.max(fitting, 1), MAX_COLUMNS);
});

/** dealt out from left to right, so a result never changes columns when others grow or get added */
const columns = computed(() =>
	Array.from({ length: columnCount.value }, (_column, column) =>
		results.filter((_result, index) => index % columnCount.value === column)
	)
);

onUnmounted(() => {
	playedVideos.clear();
});
</script>

<template>
	<div id="results-list" ref="list">
		<ResultColumn
			v-for="(column, index) in columns"
			:key="index"
			:expanded="expanded"
			:heights="heights"
			:results="column"
			:query="query" />
	</div>
</template>
