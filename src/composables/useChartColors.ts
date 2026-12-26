import { nextTick, readonly, ref, watch } from 'vue';
import { useSettings } from '@/composables/useSettings.ts';
import type { Ref } from 'vue';

interface ChartColors {
	background: string;
	grid: string;
	series: string[];
	text: string;
}

function readColors(): ChartColors {
	const style = getComputedStyle(document.documentElement);
	const text = style.getPropertyValue('--text-color').trim();
	return {
		background: style.getPropertyValue('--input-background-color').trim(),
		grid: `color-mix(in srgb, ${text} 15%, transparent)`,
		series: [1, 2, 3, 4].map((number) => style.getPropertyValue(`--chart-color-${number}`).trim()),
		text
	};
}

/** the theme's colors, canvases can't use CSS variables */
export function useChartColors(): Readonly<Ref<ChartColors>> {
	const { theme } = useSettings();
	const colors = ref(readColors());
	watch(theme, async () => {
		await nextTick();
		colors.value = readColors();
	});
	return readonly(colors) as Readonly<Ref<ChartColors>>;
}
