<script setup lang="ts">
import { computed } from 'vue';
import { thumbnailURL } from '@/utils/thumbnails.ts';
import { formatDuration, youtubeURL } from '@/utils/format.ts';

const WIDTH = 224;

const {
	x,
	containerWidth,
	details = '',
	title = ''
} = defineProps<{
	video: { id: string; date: string; duration: number };
	title?: string;
	details?: string;
	/** what it points at, in pixels from the container's left */
	x: number;
	containerWidth: number;
	/** below what it points at instead of above */
	isBelow: boolean;
}>();

const left = computed(() => Math.max(Math.min(x - WIDTH / 2, containerWidth - WIDTH), 0));
</script>

<template>
	<a
		class="video-card"
		:class="{ below: isBelow }"
		:href="youtubeURL(video.id, 0)"
		:style="{ left: `${left}px`, width: `${WIDTH}px` }"
		rel="noreferrer"
		target="_blank">
		<img :key="video.id" :src="thumbnailURL(video.id)" alt="" />
		<strong v-if="title">{{ title }}</strong>
		<span>{{ video.date }}, {{ formatDuration(video.duration) }}</span>
		<span v-if="details">{{ details }}</span>
	</a>
</template>

<style lang="scss">
.video-card {
	background-color: var(--result-item-background-color);
	border: 1px solid var(--result-item-border-color);
	border-radius: 0.25rem;
	box-sizing: border-box;
	color: var(--result-text-color);
	display: flex;
	flex-direction: column;
	gap: 0.15rem;
	padding-bottom: 0.4rem;
	position: absolute;
	text-decoration: none;
	transform: translateY(calc(-100% - 0.75rem));
	z-index: 1;

	&.below {
		transform: translateY(0.75rem);
	}

	@media (hover: hover) {
		pointer-events: none;
	}

	img {
		aspect-ratio: 16 / 9;
		object-fit: cover;
		width: 100%;
	}

	span,
	strong {
		overflow-wrap: anywhere;
		padding: 0 0.5rem;
	}
}
</style>
