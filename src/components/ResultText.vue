<script setup lang="ts">
import { onBeforeUnmount, useTemplateRef } from 'vue';
import { useSearchFilters } from '@/composables/useSearchFilters.ts';
import { formatTimestamp, highlightLine, plural, youtubeURL } from '@/utils/format.ts';
import type { SearchResult } from '@/types/search.d.ts';

const { heights, results } = defineProps<{
	heights: Map<string, number>;
	results: SearchResult[];
}>();

const emit = defineEmits<{ showAll: [id: string] }>();

const { mode } = useSearchFilters();

const root = useTemplateRef('root');
onBeforeUnmount(() => {
	for (const [index, { offsetHeight }] of root.value!.querySelectorAll('section').entries()) {
		heights.set(results[index]!.id, offsetHeight);
	}
});
</script>

<template>
	<div id="results-text" ref="root">
		<section
			v-for="result in results"
			:key="result.id"
			v-memo="[result, mode]"
			:style="heights.has(result.id) && { containIntrinsicHeight: `auto ${heights.get(result.id)}px` }">
			<h3>
				<a :href="youtubeURL(result.id, 0)" rel="noopener" target="_blank">{{ result.title }}</a>
				<small>
					{{ result.stream_date ?? result.upload_date }} ·
					{{ plural(result.matchCount, mode === 'vector' ? 'segment' : 'match') }}
				</small>
			</h3>
			<ol>
				<li v-for="(line, index) in result.lines" :key="index">
					<a class="seek" :href="youtubeURL(result.id, line.time)" rel="noopener" target="_blank">{{
						formatTimestamp(line.time)
					}}</a>
					<span>
						<template v-for="(segment, segmentIndex) in highlightLine(line)" :key="segmentIndex">
							<mark v-if="segment.highlighted">{{ segment.text }}</mark>
							<template v-else>{{ segment.text }}</template>
						</template>
					</span>
				</li>
			</ol>
			<button v-if="result.truncated" @click="emit('showAll', result.id)">
				{{ `Show all ${result.matchCount.toLocaleString()} matches` }}
			</button>
		</section>
	</div>
</template>

<style lang="scss">
#results-text {
	overflow-wrap: anywhere;

	section {
		background-color: var(--result-item-background-color);
		border-radius: 0.25rem;
		border: 1px solid var(--result-item-border-color);
		// skips rendering offscreen videos, their text can still be found with Ctrl+F
		contain-intrinsic-size: auto 20rem;
		content-visibility: auto;
		margin-bottom: 1rem;

		> button {
			margin: 0 0.75rem 0.75rem;
		}
	}

	h3 {
		align-items: baseline;
		background-color: var(--result-title-background-color);
		display: flex;
		flex-wrap: wrap;
		gap: 0 1rem;
		justify-content: space-between;
		margin: 0;
		padding: 0.6rem 0.75rem;

		a {
			color: inherit;
			text-decoration: none;

			&:hover {
				text-decoration: underline 1px;
			}
		}

		small {
			font-weight: normal;
			opacity: 0.69;
		}
	}

	ol {
		list-style: none;
		margin: 0;
		padding: 0.4rem 0.75rem;
	}

	li {
		align-items: baseline;
		display: flex;
		gap: 0.3rem;
		line-height: 1.5;
		padding: 0.3rem 0;

		& + li {
			border-top: 1px solid color-mix(in srgb, var(--match-seperator-color) 25%, transparent);
		}
	}

	a.seek {
		// the font's digits differ in width, this lines up the text
		box-sizing: border-box;
		flex: 0 0 5rem;
		text-align: center;
	}
}
</style>
