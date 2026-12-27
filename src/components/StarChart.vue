<script lang="ts">
import LineChart from '@/components/LineChart.vue';
import { ref, useTemplateRef } from 'vue';
import { findGrowth } from '@/utils/growth.ts';
import { useIntersectionObserver } from '@vueuse/core';
import type { Growth } from '@/types/stats.d.ts';

const API_URL = 'https://api.github.com/repos/JermaSites/Jerma-Subtitle-Search/stargazers/history';
const FIRST_YEAR = 2025;
/** the most GitHub allows */
const PAGE_SIZE = 30;
/** in seconds */
const DAY = 86_400;

interface Week {
	/** when it started, in seconds */
	week: number;
	/** new stars on each day */
	days: number[];
}

/** kept while the site is open, GitHub only allows 60 requests per hour */
let loaded: Growth | null = null;

async function loadGrowth(): Promise<Growth> {
	const weeks: Week[] = [];
	let page: Week[] = [];
	do {
		// eslint-disable-next-line no-await-in-loop -- the number of pages isn't known
		const response = await fetch(`${API_URL}?per_page=${PAGE_SIZE}&page=${weeks.length / PAGE_SIZE + 1}`);
		if (!response.ok) {
			throw new Error(`GitHub responded with ${response.status}`);
		}
		// eslint-disable-next-line no-await-in-loop
		page = await response.json<Week[]>();
		weeks.push(...page);
	} while (page.length === PAGE_SIZE);

	return findGrowth(
		FIRST_YEAR,
		weeks.flatMap(({ week, days }) =>
			days.map((count, day) => ({ date: new Date((week + day * DAY) * 1000).toISOString(), count }))
		)
	);
}
</script>

<script setup lang="ts">
const growth = ref<Growth | null>(loaded);
const hasFailed = ref(false);

const { stop } = useIntersectionObserver(
	useTemplateRef('placeholder'),
	async ([entry]) => {
		if (!entry?.isIntersecting) {
			return;
		}
		stop();
		try {
			loaded = await loadGrowth();
			growth.value = loaded;
		} catch {
			hasFailed.value = true;
		}
	},
	{ rootMargin: '500px' }
);
</script>

<template>
	<LineChart
		v-if="growth"
		is-area
		:labels="growth.months"
		:lines="[{ label: 'Total', color: 1, values: growth.totals }]"
		:tick-every="3"
		unit="stars" />
	<div v-else ref="placeholder" class="chart">
		<p v-if="hasFailed">Couldn't load the stars from GitHub, try again later</p>
	</div>
</template>
