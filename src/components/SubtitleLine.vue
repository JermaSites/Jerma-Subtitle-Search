<script setup lang="ts">
import editSVG from '@/assets/images/edit.svg?raw';
import { computed } from 'vue';
import { seekEmbed } from '@/utils/embed.ts';
import { formatTimestamp, highlightLine, subtitleEditURL, youtubeURL } from '@/utils/format.ts';
import type { TranscriptLine } from '@/types/search.d.ts';

const { line, videoID, subtitleFilename } = defineProps<{
	line: TranscriptLine;
	videoID: string;
	subtitleFilename: string;
}>();

const segments = computed(() => highlightLine(line));

function openEditor(): void {
	window.open(subtitleEditURL(subtitleFilename), '_blank');
}
</script>

<template>
	<li class="line">
		<a
			class="seek"
			:href="youtubeURL(videoID, line.time)"
			rel="noopener"
			target="_blank"
			title="HH:MM:SS"
			@click.exact.prevent="seekEmbed(videoID, line.time)"
			>{{ formatTimestamp(line.time) }}</a
		>
		<template v-for="(segment, index) in segments" :key="index">
			<mark v-if="segment.highlighted">{{ segment.text }}</mark>
			<template v-else>{{ segment.text }}</template>
		</template>
		<button class="edit" title="Edit on GitHub" @click="openEditor">
			<span class="icon" v-html="editSVG" />
		</button>
	</li>
</template>
