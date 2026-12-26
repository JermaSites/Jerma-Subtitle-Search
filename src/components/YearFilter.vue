<script setup lang="ts">
import { computed, ref, useTemplateRef } from 'vue';
import { onClickOutside, onKeyStroke } from '@vueuse/core';
import { allYears, formatYears, parseYears } from '@/utils/years.ts';

const YEARS = allYears();

/** e.g. `2007-2010,2012`, empty for any year */
const model = defineModel<string>({ required: true });

const open = ref(false);
const selected = computed(() => new Set(parseYears(model.value)));
const label = computed(
	() =>
		formatYears([...selected.value])
			.replaceAll('-', '–')
			.replaceAll(',', ', ') || 'Any Year'
);

let lastClicked: number | null = null;

function toggle(year: number, event: MouseEvent): void {
	const years = new Set(selected.value);
	if (event.shiftKey && lastClicked !== null) {
		const [first, last] = [Math.min(lastClicked, year), Math.max(lastClicked, year)];
		for (const current of parseYears(`${first}-${last}`)) {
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
				v-for="year in YEARS"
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
	// on small screens it's positioned in the toolbar instead, to fit
	@media screen and (min-width: 768px) {
		position: relative;
	}

	.current {
		max-width: 11rem;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;

		&:not(:hover) {
			background-color: var(--input-background-color);
			color: var(--input-text-color);
		}

		&::after {
			content: ' ▾';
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
