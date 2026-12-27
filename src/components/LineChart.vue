<script setup lang="ts">
import { computed } from 'vue';
import { Line } from 'vue-chartjs';
import { useChartColors } from '@/composables/useChartColors.ts';
import {
	CategoryScale,
	Chart,
	Filler,
	LinearScale,
	LineController,
	LineElement,
	PointElement,
	Tooltip
} from 'chart.js';
import type { ChartOptions } from 'chart.js';

Chart.register(CategoryScale, Filler, LinearScale, LineController, LineElement, PointElement, Tooltip);

const {
	isArea = false,
	tickEvery = 1,
	labels,
	lines,
	unit
} = defineProps<{
	/** fills the space below the lines and hides the points */
	isArea?: boolean;
	/** years or months, e.g. `2011-01` */
	labels: (number | string)[];
	/** how many labels to go forward for each one on the axis, January is shown as the year */
	tickEvery?: number;
	lines: {
		label: string;
		/** index of the theme's chart color */
		color: number;
		values: number[];
	}[];
	/** shown after values when hovering */
	unit: string;
}>();

const colors = useChartColors();

const data = computed(() => ({
	labels,
	datasets: lines.map(({ label, color, values }) => ({
		label,
		data: values,
		backgroundColor: isArea
			? `color-mix(in srgb, ${colors.value.series[color]!} 30%, transparent)`
			: colors.value.series[color]!,
		fill: isArea,
		borderColor: colors.value.series[color]!
	}))
}));

const options = computed<ChartOptions<'line'>>(() => ({
	animation: { duration: 300 },
	maintainAspectRatio: false,
	elements: {
		line: { borderWidth: 3, cubicInterpolationMode: 'monotone' },
		point: { hoverRadius: 5, radius: isArea ? 0 : 3 }
	},
	interaction: { mode: 'index', intersect: false },
	plugins: {
		tooltip: {
			backgroundColor: colors.value.background,
			bodyColor: colors.value.text,
			borderColor: colors.value.grid,
			borderWidth: 1,
			boxPadding: 4,
			callbacks: {
				label: ({ dataset, parsed }): string =>
					` ${dataset.label}: ${(parsed.y ?? 0).toLocaleString(undefined, { maximumFractionDigits: 2 })} ${unit}`
			},
			itemSort: (a, b): number => (b.parsed.y ?? 0) - (a.parsed.y ?? 0),
			titleColor: colors.value.text
		}
	},
	scales: {
		x: {
			afterBuildTicks: (axis): void => {
				axis.ticks = axis.ticks.filter(({ value }) => value % tickEvery === 0);
			},
			grid: { display: false },
			ticks: {
				callback: (value): string => String(labels[Number(value)]).replace(/-01$/, ''),
				color: colors.value.text,
				maxRotation: 0
			}
		},
		y: {
			beginAtZero: true,
			border: { display: false },
			grid: { color: colors.value.grid },
			ticks: { color: colors.value.text, format: { notation: 'compact' }, maxTicksLimit: 6 }
		}
	}
}));
</script>

<template>
	<div class="chart">
		<Line :data="data" :options="options" dataset-id-key="label" />
	</div>
</template>
