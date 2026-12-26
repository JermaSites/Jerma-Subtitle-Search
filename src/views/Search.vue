<script setup lang="ts">
import Results from '@/components/Results.vue';
import { onBeforeRouteUpdate } from 'vue-router';
import { defineAsyncComponent, watch } from 'vue';
import { navigation } from '@/utils/navigation.ts';
import { useSearchQuery } from '@/composables/useSearchQuery.ts';

const Stats = defineAsyncComponent(async () => {
	// charts don't update by themselves once the font is loaded
	const [component] = await Promise.all([
		import('@/components/Stats.vue'),
		document.fonts.load("1em 'Josefin Sans'")
	]);
	return component;
});

const query = useSearchQuery();

let homeScroll = 0;
onBeforeRouteUpdate((_to, from) => {
	if (!from.query.q) {
		homeScroll = window.scrollY;
	}
});
watch(
	query,
	() => {
		// `Results` does this for searches
		if (!query.value || !navigation.isTraversal) {
			window.scrollTo(0, navigation.isTraversal ? homeScroll : 0);
		}
	},
	{ flush: 'post' }
);
</script>

<template>
	<Results v-if="query" :query="query" />
	<Stats v-else />
</template>
