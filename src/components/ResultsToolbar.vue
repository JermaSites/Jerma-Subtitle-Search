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
		<div class="filters">
			<input
				v-model="titleInput"
				aria-label="Video title"
				name="title"
				placeholder="Title"
				type="text"
				@change="applyTitle" />
			<YearFilter v-model="years" />
			<div class="dropdown">
				<select v-model="kind" aria-label="Type" name="kind">
					<option value="">Any Type</option>
					<option value="stream">Streams</option>
					<option value="video">Videos</option>
				</select>
			</div>
			<div class="dropdown">
				<select v-model="sort" aria-label="Sort by" name="sort">
					<option value="relevance">Most Relevant</option>
					<option value="newest">Newest</option>
					<option value="oldest">Oldest</option>
					<option value="longest">Longest</option>
					<option value="shortest">Shortest</option>
				</select>
			</div>
		</div>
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
	display: flex;
	gap: 0.5rem;
	margin-left: auto;
	min-width: 0;

	.filters {
		display: flex;
		gap: 0.5rem;
		min-width: 0;
		position: relative;
	}

	// the filters get their own row, everything else goes next to the heading
	@media screen and (max-width: 767px) {
		display: contents;

		.filters {
			gap: 0.3rem;
			order: 1;
			width: 100%;
		}
	}

	.dropdown {
		color: var(--input-text-color);
		min-width: 0;
	}

	select {
		height: 100%;
		width: 100%;
	}

	input,
	select {
		background-color: var(--input-background-color);
		border-radius: 0.25rem;
		border: 1px solid var(--form-border-color);
		color: var(--input-text-color);
		font-family: inherit;
		font-size: 1rem;
		min-width: 0;
		padding: 0.4rem;
		text-overflow: ellipsis;
	}

	input {
		flex: 1 1000 8rem;
		box-sizing: border-box;
		min-width: 3rem;
		width: 8rem;
	}

	@media screen and (max-width: 767px) {
		input {
			flex: 20 1000 3rem;
		}

		.dropdown,
		#year-filter {
			flex-grow: 1;
		}

		select {
			font-size: 0.8125rem;
			padding: 0.4rem 0.15rem;
		}
	}
}

// browsers draw their own arrows on dropdowns, which the year filter can't match
#results #results-toolbar .filters {
	select,
	.current {
		appearance: none;
		padding-right: 1.4rem;

		@media screen and (max-width: 767px) {
			padding-left: 0.3rem;
			padding-right: 1.1rem;
		}
	}

	.dropdown,
	.current {
		position: relative;

		&::after {
			background-color: currentcolor;
			content: '';
			height: 0.5rem;
			mask: url('@/assets/images/chevron-down.svg') center / contain no-repeat;
			pointer-events: none;
			position: absolute;
			right: 0.4rem;
			top: calc(50% - 0.25rem);
			width: 0.75rem;

			@media screen and (max-width: 767px) {
				right: 0.25rem;
			}
		}
	}
}

#results #results-toolbar #view-switch {
	border-radius: 0.25rem;
	border: 1px solid var(--form-border-color);
	display: flex;
	flex: none;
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
