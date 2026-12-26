<script setup lang="ts">
import SubtitleLine from '@/components/SubtitleLine.vue';
import chevronUpSVG from '@/assets/images/chevron-up.svg?raw';
import chevronDownSVG from '@/assets/images/chevron-down.svg?raw';
import { computed } from 'vue';
import { seekEmbed } from '@/utils/embed.ts';
import { thumbnailURL } from '@/utils/thumbnails.ts';
import { useSearchFilters } from '@/composables/useSearchFilters.ts';
import { formatDuration, formatStreamTitle, plural } from '@/utils/format.ts';
import type { SearchResult } from '@/types/search.d.ts';

const COLLAPSED_LINES = 3;
/** in characters, longer segments from vector search are cut short until then */
const LONG_LINE = 160;

const { result, query, expanded } = defineProps<{
	result: SearchResult;
	query: string;
	expanded: boolean;
}>();

const emit = defineEmits<{ toggle: [] }>();

const displayedLines = computed(() => (expanded ? result.lines : result.lines.slice(0, COLLAPSED_LINES)));
const hiddenLines = computed(() => result.lines.length - COLLAPSED_LINES);
const { mode } = useSearchFilters();
const isVectorSearch = computed(() => mode.value === 'vector');
const hasLongLines = computed(() => isVectorSearch.value && result.lines.some(({ text }) => text.length > LONG_LINE));
const showMoreLabel = computed(() => {
	if (hiddenLines.value <= 0) {
		return 'Show more';
	}
	const count = plural(result.matchCount, isVectorSearch.value ? 'segment' : 'match');
	return result.truncated ? `Show more of ${count}` : `Show all ${count}`;
});
// without one `lite-youtube` uses YouTube's
const thumbnail = computed(() => {
	const url = thumbnailURL(result.id);
	return url && { backgroundImage: `url('${url}')` };
});
const streamTitle = computed(() => (result.stream_title ? formatStreamTitle(result.stream_title) : []));
</script>

<template>
	<article class="result-item">
		<!-- https://developers.google.com/youtube/player_parameters -->
		<lite-youtube
			:key="`${result.id}${query}`"
			class="video-embed"
			js-api
			params="color=white"
			:style="thumbnail"
			:title="result.title"
			:videoid="result.id"
			@click.prevent="seekEmbed(result.id, 0)" />
		<div class="video-info">
			<h3 class="title">{{ result.title }}</h3>
			<p v-if="result.stream_title" class="stream-title">
				<b>Stream Title: </b>
				<template v-for="(segment, index) in streamTitle" :key="index">
					<a
						v-if="segment.username"
						:href="`https://www.twitch.tv/${segment.username}`"
						target="_blank"
						rel="noopener noreferrer"
						>{{ segment.text }}</a
					>
					<template v-else>{{ segment.text }}</template>
				</template>
			</p>
			<p
				v-if="result.stream_date"
				class="stream-date"
				:title="result.stream_date.length === 4 ? 'YYYY' : 'YYYY-MM-DD'">
				<b>Streamed: </b>{{ result.stream_date }}
			</p>
			<p class="upload-date" title="YYYY-MM-DD"><b>Uploaded: </b>{{ result.upload_date }}</p>
			<p class="duration" :title="result.duration < 3600 ? 'M:SS' : 'H:MM:SS'">
				<b>Duration: </b>{{ formatDuration(result.duration) }}
			</p>
		</div>
		<ul
			class="subtitle-matches"
			:class="{ scrolls: expanded && !hasLongLines, shortened: hasLongLines && !expanded }">
			<SubtitleLine
				v-for="(line, index) in displayedLines"
				:key="index"
				:line="line"
				:videoID="result.id"
				:subtitleFilename="result.subtitle_filename" />
		</ul>
		<p v-if="expanded && result.truncated" class="cut-off">
			{{ `Not all ${result.matchCount.toLocaleString()} matches are shown, use the list view to see the rest` }}
		</p>
		<button v-if="hiddenLines > 0 || hasLongLines" class="show-more" @click="emit('toggle')">
			{{ expanded ? 'Show less' : showMoreLabel }}
			<span class="icon" v-html="expanded ? chevronUpSVG : chevronDownSVG" />
		</button>
	</article>
</template>
