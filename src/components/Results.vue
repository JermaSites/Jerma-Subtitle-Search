<script setup lang="ts">
import Secrets from '@/components/Secrets.vue';
import ResultText from '@/components/ResultText.vue';
import ResultsToolbar from '@/components/ResultsToolbar.vue';
import ProgressSpinner from '@/components/ProgressSpinner.vue';
import { useSearch } from '@/composables/useSearch.ts';
import { useSearchFilters } from '@/composables/useSearchFilters.ts';
import { useEventListener, useResizeObserver, useThrottleFn } from '@vueuse/core';
import { computed, defineAsyncComponent, nextTick, useTemplateRef, watch } from 'vue';

const ResultCards = defineAsyncComponent(async () => import('@/components/ResultCards.vue'));

/** larger than usual, loading everything could reach the server's rate limit otherwise */
const LOAD_ALL_PAGE_SIZE = 50;
/** how far from the end of the results to start loading more, in pixels */
const LOAD_MARGIN = 800;

const { query } = defineProps<{ query: string }>();

const { active, mode, params, reset, view } = useSearchFilters();
const {
	canRetry,
	errorMessage,
	hasMore,
	key,
	loadAllMatches,
	loading,
	loadMore,
	restoredScroll,
	results,
	retry,
	search,
	summary
} = useSearch(() => query, params, mode);

const quotedQuery = computed(() => `"${query}"`);
const isEmpty = computed(() => !loading.value && !errorMessage.value && !hasMore.value && results.value.length === 0);

const root = useTemplateRef('root');
/** columns don't have the same height, so this is about the shortest one */
function isEndVisible(): boolean {
	const isCards = view.value === 'cards' && results.value.length > 0;
	const elements = isCards ? [...root.value!.querySelectorAll('#results-list > .column')] : [root.value!];
	const bounds = elements.map((element) => element.getBoundingClientRect());
	// cards that aren't laid out yet don't have a height
	return (
		bounds.some(({ height }) => height > 0) &&
		Math.min(...bounds.map(({ bottom }) => bottom)) < window.innerHeight + LOAD_MARGIN
	);
}

/** a page can be too short to fill the screen, wildcard searches can even return empty ones */
async function fillPage(): Promise<void> {
	await nextTick();
	if (root.value && hasMore.value && !loading.value && !errorMessage.value && isEndVisible()) {
		await loadMore();
	}
}
useEventListener(window, ['resize', 'scroll'], useThrottleFn(fillPage, 100, true), { passive: true });
watch([loading, view], fillPage);

/** scrolls back to where the search was left, once the page is long enough for that */
function restoreScroll(): void {
	const { clientHeight, scrollHeight } = document.documentElement;
	if (restoredScroll.value !== null && scrollHeight - clientHeight >= Math.floor(restoredScroll.value)) {
		window.scrollTo(0, restoredScroll.value);
		restoredScroll.value = null;
	}
}
useResizeObserver(root, () => {
	restoreScroll();
	void fillPage();
});
useEventListener(
	window,
	['keydown', 'touchmove', 'wheel'],
	() => {
		restoredScroll.value = null;
	},
	{ passive: true }
);

async function loadAll(): Promise<void> {
	const startedFor = key.value;
	while (hasMore.value && startedFor === key.value) {
		// eslint-disable-next-line no-await-in-loop -- every page starts where the previous one ended
		await loadMore(LOAD_ALL_PAGE_SIZE);
		if (errorMessage.value) {
			return;
		}
	}
}
</script>

<template>
	<div id="results" ref="root">
		<header class="heading">
			<h1>{{ `Results for ${quotedQuery}` }}</h1>
			<ResultsToolbar />
		</header>
		<ProgressSpinner v-if="loading && results.length === 0" :phase="`Searching for ${quotedQuery}`" />
		<template v-else-if="results.length > 0 || isEmpty">
			<h2>{{ summary }}</h2>
			<ResultCards
				v-if="view === 'cards'"
				:key="key"
				:expanded="search.expanded"
				:heights="search.heights.cards"
				:results="results"
				:query="query" />
			<template v-else>
				<p v-if="hasMore">
					<button id="load-all" @click="loadAll">
						{{ `Load all ${search.total.toLocaleString()} videos` }}
					</button>
					to search through everything with Ctrl+F
				</p>
				<ResultText :key="key" :heights="search.heights.list" :results="results" @show-all="loadAllMatches" />
			</template>
		</template>
		<p v-if="errorMessage && canRetry" class="load-more">
			{{ errorMessage }}
			<button @click="retry">Try again</button>
		</p>
		<p v-else-if="loading && results.length > 0" class="load-more">Loading more...</p>
		<div v-if="isEmpty || !canRetry" id="page-info">
			<section v-if="isEmpty && active">
				<h2>Nothing matches with the current filters</h2>
				<p><button @click="reset">Reset filters</button></p>
			</section>
			<section v-else>
				<h2>{{ errorMessage || "Not finding what you're looking for?" }}</h2>
				<p v-if="mode === 'words'">
					Don't remember the exact words?
					<button @click="mode = 'vector'">Search by description instead</button>
				</p>
				<section id="query-tips">
					<ul>
						<li>For numbers: try different combinations of typing out and digitizing.</li>
						<li>Substitute potential special characters with spaces or a wildcard (*).</li>
						<li>
							Generally American spelling should be used (<a
								href="https://en.wikipedia.org/wiki/Wikipedia:List_of_spelling_variants"
								>list of spelling variants</a
							>).
						</li>
					</ul>
					<p>
						Wildcard characters (*) match zero or more characters.<br />Spaces match non-alphanumeric
						characters.
					</p>
				</section>
				<details id="advanced-usage">
					<summary>Advanced Usage</summary>
					<p>
						The subtitle files are downloadable if you'd like to search through them externally.<br />They're
						on
						<a href="https://github.com/JermaSites/Jerma-Subtitle-Search/tree/main/src/assets/subtitles"
							>GitHub</a
						>.
					</p>
				</details>
			</section>
		</div>
		<Secrets v-if="results.length > 0 || isEmpty" :key="query" :query="query" />
	</div>
</template>

<style lang="scss">
#results {
	color: var(--result-text-color);
	display: block;

	.heading {
		align-items: center;
		display: flex;
		flex-wrap: wrap;
		gap: 0.75rem 1.5rem;
		margin-bottom: 1.5rem;

		h1 {
			margin: 0;
			min-width: 0;
			overflow: hidden;
			text-overflow: ellipsis;

			@media screen and (max-width: 767px) {
				flex: 1;
			}
		}
	}

	h2 {
		margin-bottom: 2rem;
	}

	.load-more {
		text-align: center;
	}

	#results-text > section > button,
	#results-toolbar button,
	.load-more button,
	#page-info button,
	#load-all {
		background-color: var(--button-background-color);
		border-radius: 0.25rem;
		border: 1px solid var(--form-border-color);
		color: var(--button-text-color);
		cursor: pointer;
		font-family: inherit;
		font-size: 1rem;
		padding: 0.4rem;

		&:hover {
			background-color: var(--button-hover-background-color);
		}
	}

	a.seek {
		background-color: var(--button-background-color);
		border-radius: 0.42rem;
		color: var(--button-text-color);
		display: inline-block;
		line-height: normal;
		margin-right: 0.3rem;
		padding: 0.2rem 0.42rem;
		text-decoration: none;

		&:hover {
			background-color: var(--button-hover-background-color);
		}
	}

	#results-list {
		align-items: flex-start;
		display: flex;
		gap: 1.6rem;

		.column {
			flex: 1;
			list-style: none;
			margin: 0;
			min-width: 0;
			padding: 0;
			position: relative;

			> li {
				// margins aren't included when the virtual scroller measures cards
				padding-bottom: 1.6rem;
				position: absolute;
				width: 100%;
			}
		}

		.cut-off {
			opacity: 0.69;
			text-align: center;
		}

		.result-item {
			background-color: var(--result-item-background-color);
			border-radius: 0.25rem;
			border: 1px solid var(--result-item-border-color);
			display: flex;
			flex-direction: column;
			overflow: hidden;
			padding: 1px;

			.video-embed {
				aspect-ratio: 16 / 9;
				max-width: none;
				width: 100%;

				.lty-playbtn {
					background-image: var(--embed-icon);
				}

				&::before {
					content: none;
				}
			}

			.video-info {
				padding: 0.5rem;

				.title {
					background-color: var(--result-title-background-color);
					font-weight: bold;
					margin: -0.5rem;
					padding: 0.6rem;
					text-align: center;
				}

				.duration {
					margin-bottom: 0;
				}
			}

			.subtitle-matches {
				line-height: 1.6rem;
				list-style-type: none;
				margin: 0 0.25rem 0.5rem;
				padding: 0;

				&.scrolls {
					max-height: 24rem;
					overflow-y: auto;
				}

				&.shortened .line {
					-webkit-box-orient: vertical;
					-webkit-line-clamp: 4;
					line-clamp: 4;
					display: -webkit-box;
					// the next line would be visible in the padding
					margin-bottom: 0.3rem;
					padding-bottom: 0;
				}

				.line {
					overflow: hidden;
					padding: 0.3rem 1.5rem 0.3rem 0.2rem;
					position: relative;
					text-overflow: ellipsis;

					& + .line {
						border-top: 1px solid color-mix(in srgb, var(--match-seperator-color) 25%, transparent);
					}

					&:hover button.edit {
						display: inline-block;
					}
				}

				button.edit {
					background: none;
					border: none;
					cursor: pointer;
					display: none;
					position: absolute;
					right: 0;
					top: 50%;
					transform: translateY(-50%);

					.icon svg {
						width: 1.125rem;
					}
				}
			}

			button.show-more {
				align-items: center;
				background: transparent;
				border: none;
				color: var(--button-text-color);
				cursor: pointer;
				display: flex;
				font-family: inherit;
				font-size: 1rem;
				height: 3rem;
				justify-content: center;
				padding: 0.5rem;
				text-align: center;
				width: 100%;

				.icon svg {
					box-sizing: border-box;
					height: 1.6rem;
					margin-left: 0.5rem;
					padding: 0.3rem;
					width: 1.6rem;
				}
			}
		}
	}

	#page-info {
		ul {
			list-style-position: inside;
		}

		> section:nth-child(1) > p {
			overflow: hidden;
			text-overflow: ellipsis;
		}
	}
}
</style>
