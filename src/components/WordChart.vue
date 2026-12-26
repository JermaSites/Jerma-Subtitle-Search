<script setup lang="ts">
import closeSVG from '@/assets/images/close.svg?raw';
import { Line } from 'vue-chartjs';
import { computed, ref } from 'vue';
import { RouterLink } from 'vue-router';
import { useChartColors } from '@/composables/useChartColors.ts';
import { CategoryScale, Chart, LinearScale, LineController, LineElement, PointElement, Tooltip } from 'chart.js';
import type { ChartOptions } from 'chart.js';
import type { Stats, WordTrend } from '@/types/stats.d.ts';

Chart.register(CategoryScale, LinearScale, LineController, LineElement, PointElement, Tooltip);

const MAX_WORDS = 4;

const { defaultWords, years } = defineProps<Pick<Stats, 'defaultWords' | 'years'>>();

const colors = useChartColors();

const shown = ref<(WordTrend & { color: number })[]>(
	defaultWords.map(({ word, counts }, color) => ({ word, counts, color }))
);

const input = ref('');
const message = ref('');

function show(trend: WordTrend): void {
	message.value = '';
	const kept = shown.value.slice(-(MAX_WORDS - 1));
	const color = Array.from({ length: MAX_WORDS }, (_, index) => index).find(
		(index) => !kept.some((other) => other.color === index)
	)!;
	shown.value = [...kept, { ...trend, color }];
}

function hide(word: string): void {
	message.value = '';
	shown.value = shown.value.filter((trend) => trend.word !== word);
}

async function add(): Promise<void> {
	const word = input.value.trim().toLowerCase().replaceAll('’', "'");
	message.value = '';
	if (!word || shown.value.some((trend) => trend.word === word)) {
		input.value = '';
		return;
	}
	if (/\s/.test(word)) {
		message.value = 'Only single words can be compared';
		return;
	}
	try {
		const { default: wordCounts } = await import('virtual:word-counts');
		const start = `\n${wordCounts}`.indexOf(`\n${word} `);
		if (start === -1) {
			message.value = `"${word}" isn't said often enough`;
			return;
		}
		const counts = wordCounts.slice(start + word.length + 1).split('\n', 1)[0]!;
		show({ word, counts: counts.split(',').map(Number) });
		input.value = '';
	} catch {
		message.value = "Couldn't load the words, try again";
	}
}

const data = computed(() => ({
	labels: years.map(({ year }) => year),
	datasets: shown.value.map(({ word, counts, color }) => ({
		label: word,
		data: counts.map((count, index) => count / (years[index]!.duration / 3600)),
		backgroundColor: colors.value.series[color]!,
		borderColor: colors.value.series[color]!
	}))
}));

const options = computed<ChartOptions<'line'>>(() => ({
	animation: { duration: 300 },
	maintainAspectRatio: false,
	elements: { line: { borderWidth: 3, cubicInterpolationMode: 'monotone' }, point: { hoverRadius: 5, radius: 3 } },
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
					` ${dataset.label}: ${(parsed.y ?? 0).toLocaleString(undefined, { maximumFractionDigits: 2 })} per hour`
			},
			itemSort: (a, b): number => (b.parsed.y ?? 0) - (a.parsed.y ?? 0),
			titleColor: colors.value.text
		}
	},
	scales: {
		x: { grid: { display: false }, ticks: { color: colors.value.text, maxRotation: 0 } },
		y: {
			beginAtZero: true,
			border: { display: false },
			grid: { color: colors.value.grid },
			ticks: { color: colors.value.text, maxTicksLimit: 6 }
		}
	}
}));
</script>

<template>
	<div id="word-chart">
		<div class="words">
			<span
				v-for="{ word, color } in shown"
				:key="word"
				class="word"
				:style="{ '--color': `var(--chart-color-${color + 1})` }">
				<RouterLink :to="{ path: '/', query: { q: word } }" :title="`Search for &quot;${word}&quot;`">{{
					word
				}}</RouterLink>
				<button :title="`Remove &quot;${word}&quot;`" type="button" @click="hide(word)">
					<span class="icon" v-html="closeSVG" />
				</button>
			</span>
			<form @submit.prevent="add">
				<input
					v-model="input"
					autocapitalize="off"
					autocomplete="off"
					maxlength="40"
					placeholder="Add a word"
					type="text" />
				<button type="submit">Add</button>
			</form>
		</div>
		<p v-if="message" class="message">{{ message }}</p>
		<div class="chart">
			<Line :data="data" :options="options" dataset-id-key="label" />
		</div>
	</div>
</template>

<style lang="scss">
#word-chart {
	.words {
		align-items: center;
		display: flex;
		flex-wrap: wrap;
		gap: 0.5rem;
	}

	.chart {
		margin-top: 1rem;
	}

	.message {
		margin: 0.5rem 0 0;
	}

	.word {
		align-items: center;
		border: 2px solid var(--color);
		border-radius: 0.25rem;
		display: inline-flex;
		gap: 0.25rem;
		padding: 0 0.15rem 0 0.6rem;

		a {
			color: inherit;
			text-decoration: none;

			&:hover {
				text-decoration: underline;
			}
		}

		button {
			background: none;
			display: flex;
			padding: 0.3rem;
		}

		svg {
			height: 0.9rem;
			width: 0.9rem;
		}
	}

	form {
		display: flex;
	}

	button,
	input {
		border: 1px solid transparent;
		border-radius: 0.25rem;
		font: inherit;
		padding: 0.3rem 0.6rem;
	}

	input {
		background-color: var(--input-background-color);
		border-color: var(--form-border-color);
		border-radius: 0.25rem 0 0 0.25rem;
		color: var(--input-text-color);
		width: 8rem;

		+ button {
			border-radius: 0 0.25rem 0.25rem 0;
		}
	}

	button {
		background-color: var(--button-background-color);
		color: var(--button-text-color);
		cursor: pointer;

		&:hover {
			background-color: var(--button-hover-background-color);
		}
	}
}
</style>
