<script setup lang="ts">
import Secrets from '@/components/Secrets.vue';
import ResultItem from '@/components/ResultItem.vue';
import ProgressSpinner from '@/components/ProgressSpinner.vue';
import { computed, useTemplateRef } from 'vue';
import { useSearch } from '@/composables/useSearch.ts';
import { useIntersectionObserver } from '@vueuse/core';

const { query } = defineProps<{ query: string }>();

const { errorMessage, expanded, finished, loadMore, response, results, summary } = useSearch(() => query);

const quotedQuery = computed(() => `"${query}"`);

function toggleExpanded(id: string): void {
	if (expanded.value.has(id)) {
		expanded.value.delete(id);
	} else {
		expanded.value.add(id);
	}
}

// loads the next page once the last result scrolls into view
const list = useTemplateRef('list');
useIntersectionObserver(
	() => {
		void results.value.length;
		return list.value?.lastElementChild as HTMLElement | null | undefined;
	},
	([entry]) => {
		if (entry?.isIntersecting) {
			loadMore();
		}
	},
	{ rootMargin: '0px', threshold: 0.1 }
);
</script>

<template>
	<ProgressSpinner v-if="!finished" :phase="`Searching for ${quotedQuery}`" />
	<div v-else-if="errorMessage" id="results">
		<h1>{{ `Results for ${quotedQuery}` }}</h1>
		<ProgressSpinner :phase="errorMessage" />
	</div>
	<div v-else-if="response" id="results">
		<h1>{{ `Results for ${quotedQuery}` }}</h1>
		<h2>{{ summary }}</h2>
		<ul id="results-list" ref="list">
			<ResultItem
				v-for="result in results"
				:key="result.id"
				:result="result"
				:query="query"
				:expanded="expanded.has(result.id)"
				@toggle="toggleExpanded(result.id)" />
		</ul>
		<div v-if="response.totalResults === 0" id="page-info">
			<section>
				<h2>Not finding what you're looking for?</h2>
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
						The subtitle files are downloadable if you'd like to search through them externally.<br />Individual
						files are on
						<a href="https://github.com/JermaSites/Jerma-Subtitle-Search/tree/main/src/assets/subtitles"
							>GitHub</a
						>
						and the bundled JSON is available
						<a href="https://subtitlefiles.jerma.io/file/jerma-subtitles/Subtitles.json">here</a>.
					</p>
				</details>
			</section>
		</div>
		<Secrets :query="query" />
	</div>
</template>

<style lang="scss">
#results {
	color: var(--result-text-color);
	display: block;

	h1 {
		margin-top: 0;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	h2 {
		margin-bottom: 2rem;
	}

	#results-list {
		column-gap: 1.6rem;
		columns: 21rem 4;
		margin: 0;
		padding: 0 0 1rem 0;

		.result-item {
			background-color: var(--result-item-background-color);
			border-radius: 0.25rem;
			border: 1px solid var(--result-item-border-color);
			margin-bottom: 1.6rem;
			overflow: hidden;
			padding: 1px;

			.video-embed {
				aspect-ratio: 16 / 9;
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
				margin: 0 0.25rem 0 0.25rem;
				padding: 0;

				.match {
					border-radius: 3px;
					padding: 0.2rem;

					.line {
						overflow: hidden;
						padding: 0 1.5rem 0.2rem 0;
						position: relative;
						text-overflow: ellipsis;

						&:hover {
							button.edit {
								display: inline-block;
							}
						}
					}

					a.seek {
						background-color: var(--button-background-color);
						border-radius: 0.42rem;
						color: var(--button-text-color);
						display: inline-block;
						line-height: normal;
						margin-right: 0.3rem;
						padding: 0.42rem;
						text-decoration: none;

						&:hover {
							background-color: var(--button-hover-background-color);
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

					hr {
						background-image: linear-gradient(
							to right,
							transparent 0%,
							var(--match-seperator-color) 5%,
							var(--match-seperator-color) 95%,
							transparent 100%
						);
						border: none;
						height: 0.125rem;
						opacity: 0.25;
					}
				}

				.match:last-child {
					margin: 0 0 0.5rem 0;

					hr {
						display: none;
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
					margin-left: 0.5rem;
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
