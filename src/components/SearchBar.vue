<script setup lang="ts">
import searchSVG from '@/assets/images/search.svg?raw';
import vectorSearchSVG from '@/assets/images/vector-search.svg?raw';
import matchWholeWordsSVG from '@/assets/images/match-whole-words.svg?raw';
import { useRouter } from 'vue-router';
import { computed, ref, watch } from 'vue';
import { normalizeQuery } from '@/utils/query.ts';
import { useSettings } from '@/composables/useSettings.ts';
import { useSearchQuery } from '@/composables/useSearchQuery.ts';
import { useSearchFilters } from '@/composables/useSearchFilters.ts';

const router = useRouter();
const query = useSearchQuery();
const { mode } = useSearchFilters();
const { useWordBoundaries } = useSettings();

const isVectorSearch = computed(() => mode.value === 'vector');

const input = ref(query.value);

// keeps the search bar in sync with back/forward navigation
watch(query, (value) => {
	input.value = value;
});

function onSubmit(): void {
	input.value = normalizeQuery(input.value);
	if (input.value) {
		query.value = input.value;
	} else {
		void router.push('/');
	}
}
</script>

<template>
	<form id="search-bar" @submit.prevent="onSubmit">
		<div class="field">
			<input
				v-model="input"
				autofocus
				maxlength="200"
				name="searchQuery"
				:placeholder="isVectorSearch ? 'Describe what happens' : 'Enter search query'"
				:spellcheck="false"
				title="Enter search query (Alt+L)"
				type="text" />
			<button
				id="match-whole-words-toggle"
				:aria-pressed="useWordBoundaries"
				:title="`${isVectorSearch ? 'Highlight' : 'Match'} Whole Words: ${useWordBoundaries ? 'On' : 'Off'} (Alt+W)`"
				type="button"
				@click="useWordBoundaries = !useWordBoundaries">
				<span class="icon" v-html="matchWholeWordsSVG" />
			</button>
			<button
				id="vector-search-toggle"
				:aria-pressed="isVectorSearch"
				:title="`Search by Description: ${isVectorSearch ? 'On' : 'Off'}`"
				type="button"
				@click="mode = isVectorSearch ? 'words' : 'vector'">
				<span class="icon" v-html="vectorSearchSVG" />
			</button>
		</div>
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

	.field {
		align-items: center;
		background-color: var(--input-background-color);
		border-radius: 0.25rem 0 0 0.25rem;
		border: 1px solid var(--form-border-color);
		display: flex;
		flex: 1;
		gap: 0.25rem;
		min-width: 0;
		padding-right: 0.35rem;

		&:has(input:focus) {
			box-shadow: inset 0 0 0 0.2rem var(--form-accent-color);
		}

		&:has(input:focus),
		&:hover {
			background-color: var(--input-hover-background-color);
		}

		button {
			align-items: center;
			background-color: transparent;
			border-color: transparent;
			border-radius: 0.25rem;
			display: flex;
			padding: 0.2rem 0.35rem;

			&[aria-pressed='true'] {
				background-color: var(--button-background-color);
				border-color: var(--form-border-color);
			}
		}
	}

	input {
		background: none;
		border: none;
		color: var(--input-text-color);
		flex: 1;
		font-family: inherit;
		font-size: 1rem;
		min-width: 0;
		padding: 0.5rem;

		&:focus {
			outline: none;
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

	button#search {
		border-left: none;
		border-radius: 0 0.25rem 0.25rem 0;
		padding: 0.5rem 1rem;
		width: 3.525rem;
	}
}
</style>
