<script setup lang="ts">
import VideoCard from '@/components/VideoCard.vue';
import { computed, ref } from 'vue';
import { Scatter } from 'vue-chartjs';
import { useMediaQuery } from '@vueuse/core';
import { youtubeURL } from '@/utils/format.ts';
import { useChartColors } from '@/composables/useChartColors.ts';
import { Chart, LinearScale, LogarithmicScale, PointElement, ScatterController, Tooltip } from 'chart.js';
import type { StatsVideo } from '@/types/stats.d.ts';
import type { ChartOptions, TooltipModel } from 'chart.js';

Chart.register(LinearScale, LogarithmicScale, PointElement, ScatterController, Tooltip);

/** in seconds */
const DURATION_TICKS = { 60: '1 min', 600: '10 min', 3600: '1 hour', 36_000: '10 hours' };
const FIRST_YEAR = 2011;

const { videos } = defineProps<{ videos: StatsVideo[] }>();

const colors = useChartColors();
const canHover = useMediaQuery('(hover: hover)');

const groups = computed(() => [videos.filter(({ isStream }) => !isStream), videos.filter(({ isStream }) => isStream)]);
const data = computed(() => ({
	datasets: groups.value.map((group, index) => ({
		data: group.map(({ date, duration }) => ({ x: Date.parse(date), y: duration })),
		backgroundColor: `color-mix(in srgb, ${colors.value.series[index]!} 65%, transparent)`,
		hoverBackgroundColor: colors.value.text
	}))
}));

const selected = ref<{
	video: StatsVideo;
	x: number;
	y: number;
	containerWidth: number;
	isBelow: boolean;
} | null>(null);

function select({ chart, tooltip }: { chart: Chart; tooltip: TooltipModel<'scatter'> }): void {
	const point = tooltip.dataPoints?.[0];
	if (tooltip.opacity === 0 || !point) {
		// tapping the card also takes the pointer off the chart
		if (canHover.value) {
			selected.value = null;
		}
		return;
	}
	selected.value = {
		video: groups.value[point.datasetIndex]![point.dataIndex]!,
		x: tooltip.caretX,
		y: tooltip.caretY,
		containerWidth: chart.width,
		isBelow: tooltip.caretY < chart.height / 2
	};
}

const options = computed<ChartOptions<'scatter'>>(() => ({
	animation: false,
	maintainAspectRatio: false,
	elements: { point: { borderWidth: 0, hitRadius: 5, hoverRadius: 5, radius: 2.5 } },
	interaction: { mode: 'nearest', intersect: true },
	onClick: (_event, elements): void => {
		const [element] = elements;
		if (element && canHover.value) {
			window.open(youtubeURL(groups.value[element.datasetIndex]![element.index]!.id, 0), '_blank', 'noopener');
		}
	},
	onHover: (_event, elements, { canvas }): void => {
		canvas.style.cursor = elements.length > 0 ? 'pointer' : '';
	},
	plugins: { tooltip: { enabled: false, external: select } },
	scales: {
		x: {
			type: 'linear',
			min: Date.UTC(FIRST_YEAR, 0),
			max: Date.UTC(new Date().getFullYear() + 1, 0),
			afterBuildTicks: (axis): void => {
				const years = new Date().getFullYear() - FIRST_YEAR + 1;
				axis.ticks = Array.from({ length: years }, (_, index) => ({ value: Date.UTC(FIRST_YEAR + index, 0) }));
			},
			grid: { color: colors.value.grid },
			ticks: {
				color: colors.value.text,
				callback: (value): number => new Date(value).getUTCFullYear(),
				maxRotation: 0
			}
		},
		y: {
			type: 'logarithmic',
			min: 5,
			max: 60_000,
			afterBuildTicks: (axis): void => {
				axis.ticks = Object.keys(DURATION_TICKS).map((value) => ({ value: Number(value) }));
			},
			grid: { color: colors.value.grid },
			ticks: {
				color: colors.value.text,
				callback: (value): string => DURATION_TICKS[value as keyof typeof DURATION_TICKS]
			}
		}
	}
}));
</script>

<template>
	<p class="legend">
		<span class="uploads">Uploads</span>
		<span class="streams">Streams</span>
	</p>
	<div id="video-chart" class="chart">
		<Scatter :data="data" :options="options" />
		<VideoCard
			v-if="selected"
			:container-width="selected.containerWidth"
			:is-below="selected.isBelow"
			:style="{ top: `${selected.y}px` }"
			:title="selected.video.title"
			:video="selected.video"
			:x="selected.x" />
	</div>
</template>

<style lang="scss">
#stats .legend {
	display: flex;
	gap: 1.25rem;
	margin: 0 0 0.5rem;

	span::before {
		background: var(--chart-color-1);
		border-radius: 50%;
		content: '';
		display: inline-block;
		height: 0.7rem;
		margin-right: 0.4rem;
		width: 0.7rem;
	}

	.streams::before {
		background: var(--chart-color-2);
	}
}
</style>
