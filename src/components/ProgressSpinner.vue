<script setup lang="ts">
import jermaIQ from '@/assets/images/jermaIQ.avif';
import jermaPain from '@/assets/images/jermaPain.avif';
import { computed } from 'vue';

const { phase } = defineProps<{ phase: string }>();

const loading = computed(() => phase.startsWith('Searching'));
</script>

<template>
	<div id="loading-indicator" :title="phase">
		<div id="loading-graphic-container" :class="loading ? 'loading' : 'error'">
			<img id="loading-graphic" alt="loading indicator" :src="loading ? jermaIQ : jermaPain" />
		</div>
		<p>{{ phase }}</p>
	</div>
</template>

<style lang="scss">
@use '@/styles/_animations.scss' as *;
#loading-indicator {
	align-items: center;
	display: flex;
	flex-direction: column;
	justify-content: center;
	text-align: center;

	#loading-graphic-container {
		display: inline-flex;
		padding: 0.25rem;
		position: relative;
		z-index: 1;

		&.loading {
			animation: fade-in 0.4s ease-in-out 0.4s both;

			&::after,
			&::before {
				animation: 3.33s border-spin linear infinite;
				border-radius: 0.2rem;
				content: '';
				height: 100%;
				left: 50%;
				position: absolute;
				top: 50%;
				transform: translate(-50%, -50%);
				width: 100%;
				z-index: -1;
			}

			&::after {
				background-image: conic-gradient(from var(--angle), transparent 90%, var(--loading-spinner-color));
			}

			&::before {
				background-image: conic-gradient(
					from calc(var(--angle) + 180deg),
					transparent 90%,
					var(--loading-spinner-color)
				);
			}
		}

		#loading-graphic {
			border-radius: 0.125rem;
			margin: 0;
			width: clamp(8rem, 20vw, 10rem);
		}
	}

	p {
		animation: fade-in 0.4s ease-in-out 0.4s both;
		color: var(--text-color);
		font-size: 1.2em;
		margin-top: 20px;
	}
}
</style>
