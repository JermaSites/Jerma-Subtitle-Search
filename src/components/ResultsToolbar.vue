<script setup lang="ts">
import gridSVG from '@/assets/images/grid.svg?raw';
import listSVG from '@/assets/images/list.svg?raw';
import YearFilter from '@/components/YearFilter.vue';
import { ref, watch } from 'vue';
import { useSearchFilters } from '@/composables/useSearchFilters.ts';

const { active, kind, reset, sort, title, view, years } = useSearchFilters();

const titleInput = ref(title.value);
watch(title, (value) => {
	titleInput.value = value;
});
function applyTitle(): void {
	title.value = titleInput.value.trim();
}
</script>

<template>
	<div id="results-toolbar">
		<button v-if="active" id="reset-filters" type="button" @click="reset">Reset</button>
		<input
			v-model="titleInput"
			aria-label="Video title"
			name="title"
			placeholder="Video title"
			type="text"
			@change="applyTitle" />
		<YearFilter v-model="years" />
		<select v-model="kind" aria-label="Type" name="kind">
			<option value="">Any Type</option>
			<option value="stream">Streams</option>
			<option value="video">Videos</option>
		</select>
		<select v-model="sort" aria-label="Sort by" name="sort">
			<option value="relevance">Most Relevant</option>
			<option value="newest">Newest</option>
			<option value="oldest">Oldest</option>
			<option value="longest">Longest</option>
			<option value="shortest">Shortest</option>
		</select>
		<div id="view-switch">
			<button :class="{ selected: view === 'cards' }" title="Card View" type="button" @click="view = 'cards'">
				<span class="icon" v-html="gridSVG" />
			</button>
			<button :class="{ selected: view === 'list' }" title="List View" type="button" @click="view = 'list'">
				<span class="icon" v-html="listSVG" />
			</button>
		</div>
	</div>
</template>

<style lang="scss">
#results-toolbar {
	align-items: center;
	display: flex;
	flex-wrap: wrap;
	gap: 0.5rem;
	position: relative;

	@media screen and (min-width: 768px) {
		justify-content: flex-end;
		margin-left: auto;
	}

	input,
	select {
		background-color: var(--input-background-color);
		border-radius: 0.25rem;
		border: 1px solid var(--form-border-color);
		color: var(--input-text-color);
		font-family: inherit;
		font-size: 1rem;
		padding: 0.4rem;
	}

	input {
		width: 8rem;
	}
}

// more specific than the style other buttons in the results have
#results #results-toolbar #view-switch {
	border-radius: 0.25rem;
	border: 1px solid var(--form-border-color);
	display: flex;
	overflow: hidden;

	button {
		border-radius: 0;
		border: none;
		display: flex;
		padding: 0.4rem 0.5rem;

		&:not(.selected):not(:hover) {
			background-color: var(--input-background-color);
		}
	}

	.icon svg {
		height: 1.25rem;
	}
}
</style>
