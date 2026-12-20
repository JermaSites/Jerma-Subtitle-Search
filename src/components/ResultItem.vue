<script setup lang="ts">
import SubtitleLine from '@/components/SubtitleLine.vue';
import chevronUpSVG from '@/assets/images/chevron-up.svg?raw';
import chevronDownSVG from '@/assets/images/chevron-down.svg?raw';
import { computed } from 'vue';
import { seekEmbed } from '@/utils/embed.ts';
import { formatStreamTitle } from '@/utils/format.ts';
import type { SearchResult } from 'jerma-subtitle-search-types';

/** matches shown before "show more" is pressed */
const COLLAPSED_MATCHES = 3;

const { result, query, expanded } = defineProps<{
	result: SearchResult;
	query: string;
	expanded: boolean;
}>();

const emit = defineEmits<{ toggle: [] }>();

const displayedMatches = computed(() => (expanded ? result.matches : result.matches.slice(0, COLLAPSED_MATCHES)));
const streamTitle = computed(() => (result.stream_title ? formatStreamTitle(result.stream_title) : []));
</script>

<template>
	<li class="result-item">
		<!-- https://developers.google.com/youtube/player_parameters -->
		<lite-youtube
			:key="`${result.id}${query}`"
			class="video-embed"
			js-api
			params="color=white"
			:style="`background-image: url('${result.thumbnail}')`"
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
			<p class="duration" :title="result.duration.split(':').length - 1 === 2 ? 'H:MM:SS' : 'M:SS'">
				<b>Duration: </b>{{ result.duration.includes(':') ? result.duration : `0:${result.duration}` }}
			</p>
		</div>
		<ul class="subtitle-matches">
			<li v-for="(match, matchIndex) in displayedMatches" :key="matchIndex" class="match">
				<SubtitleLine
					v-for="(line, lineIndex) in match.lines"
					:key="lineIndex"
					:line="line"
					:videoID="result.id"
					:subtitleFilename="result.subtitle_filename" />
				<hr />
			</li>
		</ul>
		<button v-if="result.matches.length > COLLAPSED_MATCHES" class="show-more" @click="emit('toggle')">
			<span v-if="expanded" class="icon" v-html="chevronUpSVG" />
			<template v-else
				>{{ `${result.matches.length - COLLAPSED_MATCHES} more` }}<span class="icon" v-html="chevronDownSVG"
			/></template>
		</button>
	</li>
</template>
