<script setup lang="ts">
import VideoCard from '@/components/VideoCard.vue';
import { computed, ref } from 'vue';
import { useMediaQuery } from '@vueuse/core';

/** in pixels, about how tall the card is */
const CARD_SPACE = 220;

const { items } = defineProps<{
	items: {
		title: string;
		value: number;
		unit?: string;
		url?: string;
		/** shown when hovering */
		details?: string;
		video?: { id: string; date: string; duration: number };
	}[];
}>();

const max = computed(() => Math.max(...items.map(({ value }) => value)));

const canHover = useMediaQuery('(hover: hover)');
const hovered = ref<{ index: number; x: number; containerWidth: number; isBelow: boolean } | null>(null);

function hover(event: MouseEvent, index: number): void {
	if (!canHover.value) {
		return;
	}
	const { left, top, width } = (event.currentTarget as HTMLElement).getBoundingClientRect();
	hovered.value = { index, x: event.clientX - left, containerWidth: width, isBelow: top < CARD_SPACE };
}
</script>

<template>
	<ol class="stat-bars">
		<li
			v-for="({ title, value, unit, url, details, video }, index) in items"
			:key="video?.id ?? title"
			:title="video ? undefined : details"
			@mouseleave="hovered = null"
			@mousemove="hover($event, index)">
			<a v-if="url" :href="url" rel="noreferrer" target="_blank">{{ title }}</a>
			<span v-else>{{ title }}</span>
			<strong>{{ Math.round(value).toLocaleString() }} {{ unit }}</strong>
			<div :style="{ width: `${(value / max) * 100}%` }" />
			<VideoCard
				v-if="video && hovered?.index === index"
				:container-width="hovered.containerWidth"
				:details="details"
				:is-below="hovered.isBelow"
				:video="video"
				:x="hovered.x" />
		</li>
	</ol>
</template>

<style lang="scss">
.stat-bars li {
	display: grid;
	gap: 0.2rem 1rem;
	grid-template-columns: 1fr auto;
	padding-bottom: 0.9rem;
	position: relative;

	> a:not(.video-card) {
		color: inherit;
		justify-self: start;
		text-decoration-color: var(--hyperlink-color);
	}

	> div {
		background-color: var(--chart-color-1);
		border-radius: 0.15rem;
		grid-column: 1 / -1;
		height: 0.6rem;
	}

	> .video-card {
		top: 0;

		&.below {
			top: 100%;
		}
	}
}
</style>
