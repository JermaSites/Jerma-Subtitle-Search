<script setup lang="ts">
import searchSVG from '@/assets/images/search.svg?raw';
import matchWholeWordsSVG from '@/assets/images/match-whole-words.svg?raw';
import { ref, watch } from 'vue';
import { useSettings } from '@/composables/useSettings.ts';
import { useSearchQuery } from '@/composables/useSearchQuery.ts';
import { ILLEGAL_INPUTS, normalizeQuery } from '@/utils/query.ts';

const query = useSearchQuery();
const { useWordBoundaries } = useSettings();

const input = ref(query.value);

// keeps the search bar in sync with back/forward navigation
watch(query, (value) => {
	input.value = value;
});

function onInput(event: Event): void {
	const element = event.target as HTMLInputElement;
	element.value = element.value.replace(ILLEGAL_INPUTS, '');
	input.value = element.value;
}

function onSubmit(): void {
	input.value = normalizeQuery(input.value);
	query.value = input.value;
}
</script>

<template>
	<form id="search-bar" @submit.prevent="onSubmit">
		<input
			autofocus
			name="searchQuery"
			placeholder="Enter search query"
			:spellcheck="false"
			title="Enter search query (Alt+L)"
			type="text"
			:value="input"
			@input="onInput" />
		<button
			id="match-whole-words-toggle"
			:class="{ active: useWordBoundaries }"
			:title="`Match Whole Words: ${useWordBoundaries ? 'On' : 'Off'} (Alt+W)`"
			type="button"
			@click="useWordBoundaries = !useWordBoundaries">
			<span class="icon" v-html="matchWholeWordsSVG" />
		</button>
		<button id="search" title="Search" type="submit">
			<span class="icon" v-html="searchSVG" />
		</button>
	</form>
</template>

<style lang="scss">
form#search-bar {
	accent-color: var(--form-accent-color);
	caret-color: var(--form-caret-color);
	display: flex;
	justify-content: center;
	margin: 2rem auto;
	position: relative;
	width: 100%;

	input {
		background-color: var(--input-background-color);
		border-radius: 0.25rem 0 0 0.25rem;
		border-right: none;
		border: 1px solid var(--form-border-color);
		color: var(--input-text-color);
		flex: 1;
		font-family: inherit;
		font-size: 1rem;
		min-width: 0;
		padding: 0.5rem;

		&:focus {
			box-shadow: inset 0 0 0 0.2rem var(--form-accent-color);
			outline: none;
		}

		&:focus,
		&:hover {
			background-color: var(--input-hover-background-color);
		}
	}

	button {
		background-color: var(--button-background-color);
		border: 1px solid var(--form-border-color);
		cursor: pointer;

		&:hover {
			background-color: var(--button-hover-background-color);
		}

		.icon svg {
			height: 1.4rem;
		}
	}

	button#match-whole-words-toggle {
		border-radius: 0.25rem;
		height: 69%;
		opacity: 0.5;
		position: absolute;
		right: 3.9rem;
		top: 50%;
		transform: translateY(-50%);

		&.active {
			opacity: 1;
		}
	}

	button#search {
		border-left: none;
		border-radius: 0 0.25rem 0.25rem 0;
		padding: 0.5rem 1rem;
		width: 3.525rem;
	}
}
</style>
