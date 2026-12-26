<script setup lang="ts">
import videoYears from 'virtual:video-years';
import { computed, ref, useTemplateRef } from 'vue';
import { formatYears, parseYears } from '@/utils/years.ts';
import { onClickOutside, onKeyStroke } from '@vueuse/core';

/** e.g. `2007-2010,2012`, empty for any year */
const model = defineModel<string>({ required: true });

const open = ref(false);
const selected = computed(() => new Set(parseYears(model.value).filter((year) => videoYears.includes(year))));
const label = computed(
	() => formatYears(parseYears(model.value)).replaceAll('-', '–').replaceAll(',', ', ') || 'Any Year'
);

let lastClicked: number | null = null;

function toggle(year: number, event: MouseEvent): void {
	const years = new Set(selected.value);
	if (event.shiftKey && lastClicked !== null) {
		const [first, last] = [Math.min(lastClicked, year), Math.max(lastClicked, year)];
		for (const current of videoYears.filter((other) => other >= first && other <= last)) {
			years.add(current);
		}
	} else if (!years.delete(year)) {
		years.add(year);
	}
	lastClicked = year;
	model.value = formatYears([...years].toSorted((a, b) => a - b));
}

function close(): void {
	open.value = false;
}
onClickOutside(useTemplateRef('root'), close);
onKeyStroke('Escape', close);
</script>

<template>
	<div id="year-filter" ref="root">
		<button class="current" :title="label" type="button" @click="open = !open">
			{{ label }}
		</button>
		<div v-if="open" class="years">
			<button
				v-for="year in videoYears"
				:key="year"
				:aria-pressed="selected.has(year)"
				type="button"
				@click="toggle(year, $event)">
				{{ year }}
			</button>
		</div>
	</div>
</template>

<style lang="scss">
#results #year-filter {
	max-width: 11rem;
	min-width: 0;

	@media screen and (max-width: 767px) {
		max-width: 5.5rem;
	}

	// on small screens it's positioned in the toolbar instead, to fit
	@media screen and (min-width: 768px) {
		position: relative;
	}

	.current {
		height: 100%;
		max-width: 100%;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;

		&:not(:hover) {
			background-color: var(--input-background-color);
			color: var(--input-text-color);
		}

		&::after {
			content: ' ⌄';
			line-height: 0;
		}

		@media screen and (max-width: 767px) {
			font-size: 0.8125rem;
			padding: 0.4rem 0.3rem;
		}
	}

	.years {
		background-color: var(--modal-background-color);
		border-radius: 0.25rem;
		border: 1px solid var(--form-border-color);
		display: grid;
		gap: 0.3rem;
		grid-template-columns: repeat(4, 3.4rem);
		padding: 0.6rem;
		position: absolute;
		right: 0;
		top: calc(100% + 0.3rem);
		user-select: none;
		z-index: 2;

		@media screen and (max-width: 767px) {
			left: 0;
			right: auto;
		}

		button[aria-pressed='false'] {
			background-color: transparent;
			border-color: transparent;

			&:hover {
				border-color: var(--form-border-color);
			}
		}
	}
}
</style>
