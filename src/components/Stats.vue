<script setup lang="ts">
import stats from 'virtual:stats';
import StatBars from '@/components/StatBars.vue';
import LineChart from '@/components/LineChart.vue';
import StarChart from '@/components/StarChart.vue';
import WordChart from '@/components/WordChart.vue';
import VideoChart from '@/components/VideoChart.vue';
import { Chart } from 'chart.js';
import { RouterLink } from 'vue-router';
import { plural, youtubeSearchURL, youtubeURL } from '@/utils/format.ts';

const { defaultWords, series, sweariest, uniqueWordCount, videos, weekdays, wordCount, wordGrowth, years } = stats;

Chart.defaults.font = { family: "'Josefin Sans', sans-serif", size: 14 };

const streamCount = videos.filter(({ isStream }) => isStream).length;
const hours = videos.reduce((total, { duration }) => total + duration, 0) / 3600;

const seriesBars = series.map(({ title, duration, videos: count }) => ({
	title,
	value: duration / 3600,
	unit: 'hours',
	url: youtubeSearchURL(`Jerma985 ${title}`),
	details: plural(count, 'video')
}));

const swearBars = sweariest.map(({ title, rate, count, ...video }) => ({
	title,
	value: rate,
	url: youtubeURL(video.id, 0),
	details: plural(count, 'swear'),
	video
}));

const weekdayBars = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'].map(
	(title, index) => ({ title, value: weekdays[index]! })
);
</script>

<template>
	<div id="stats">
		<dl>
			<div>
				<dt>Videos</dt>
				<dd>{{ videos.length.toLocaleString() }}</dd>
			</div>
			<div>
				<dt>Streams</dt>
				<dd>{{ streamCount.toLocaleString() }}</dd>
			</div>
			<div :title="`${Math.round(hours / 24)} days`">
				<dt>Duration</dt>
				<dd>{{ Math.round(hours).toLocaleString() }} hours</dd>
			</div>
			<div>
				<dt>Words</dt>
				<dd>{{ (wordCount / 1e6).toFixed(1) }} million</dd>
			</div>
			<div>
				<dt>Unique Words</dt>
				<dd>{{ uniqueWordCount.toLocaleString() }}</dd>
			</div>
		</dl>

		<section>
			<h2>Timeline</h2>
			<p>Each dot is a video since 2011, higher up means longer.</p>
			<VideoChart :videos="videos" />
		</section>

		<section>
			<h2>Word trends</h2>
			<p>How many times words are said per hour of video.</p>
			<WordChart :default-words="defaultWords" :years="years" />
		</section>

		<div class="columns">
			<section>
				<h2>Words of the year</h2>
				<p>Said much more often than in other years.</p>
				<ol class="years">
					<li v-for="{ year, words } in years.toReversed()" :key="year">
						<strong>{{ year }}</strong>
						<span>
							<RouterLink
								v-for="{ word, count } in words"
								:key="word"
								:title="`Said ${plural(count, 'time')} in ${year}`"
								:to="{ path: '/', query: { q: word, years: year } }"
								>{{ word }}</RouterLink
							>
						</span>
					</li>
				</ol>
			</section>

			<section>
				<h2>Longest series</h2>
				<p>All parts of a series added together.</p>
				<StatBars :items="seriesBars" />
			</section>

			<section>
				<h2>Most profanity</h2>
				<p>Swears per hour, for videos longer than half an hour.</p>
				<StatBars :items="swearBars" />
			</section>

			<section>
				<h2>Streams by day of the week</h2>
				<p>When they were live, not when they were uploaded.</p>
				<StatBars :items="weekdayBars" />
			</section>

			<section>
				<h2>Words over time</h2>
				<p>Words in dataset, month by month.</p>
				<LineChart
					is-area
					:labels="wordGrowth.months"
					:lines="[{ label: 'Total', color: 0, values: wordGrowth.totals }]"
					:tick-every="12"
					unit="words" />
			</section>

			<section>
				<h2>GitHub stars over time</h2>
				<p>
					If you like the site
					<a href="https://github.com/JermaSites/Jerma-Subtitle-Search" rel="noopener" target="_blank"
						>give it a star!</a
					>
				</p>
				<StarChart />
			</section>
		</div>
	</div>
</template>

<style lang="scss">
#stats {
	color: var(--text-color);
	padding-bottom: 3rem;

	dl {
		background-color: var(--result-item-background-color);
		border: 1px solid var(--result-item-border-color);
		border-radius: 0.25rem;
		display: grid;
		gap: 0.75rem 0.5rem;
		grid-template-columns: repeat(6, auto);
		justify-content: space-around;
		margin: 1rem 0 0;
		padding: 0.75rem 0.5rem;
		text-align: center;

		// 3 on the first line and 2 on the second, or all on one if they fit
		div {
			grid-column: span 2;

			&:nth-child(n + 4) {
				grid-column: span 3;
			}
		}

		@media screen and (min-width: 600px) {
			grid-template-columns: repeat(5, auto);

			div:nth-child(n) {
				grid-column: auto;
			}
		}

		dd {
			font-size: 1.2rem;
			font-weight: 700;
			margin: 0;
		}
	}

	section {
		margin-top: 2rem;
		// lets charts shrink
		min-width: 0;

		+ section,
		+ .columns > section {
			margin-top: 3.5rem;
		}

		h2 {
			margin: 0;
		}

		h2 + p {
			margin: 0.15rem 0 1rem;
		}
	}

	.chart {
		height: 20rem;
		position: relative;

		@media screen and (min-width: 768px) {
			height: 26rem;
		}
	}

	.columns {
		display: grid;
		gap: 0 4rem;

		@media screen and (min-width: 1100px) {
			grid-template-columns: 1fr 1fr;
		}
	}

	ol {
		list-style: none;
		margin: 0;
		padding: 0;
	}

	.years li {
		display: flex;
		gap: 1.25rem;
		padding: 0.35rem 0;

		strong {
			flex: none;
			width: 2.6rem;
		}

		a {
			color: inherit;
			text-decoration-color: var(--hyperlink-color);
		}

		span {
			display: flex;
			flex-wrap: wrap;
			gap: 0 0.9rem;
		}
	}
}
</style>
