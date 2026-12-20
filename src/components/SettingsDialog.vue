<script setup lang="ts">
import closeSVG from '@/assets/images/close.svg?raw';
import { useTemplateRef } from 'vue';
import { playOver9000 } from '@/components/Secrets.vue';
import {
	defaultRenderAmount,
	defaultWildcardMatchLengthLimit,
	MAX_RENDER_AMOUNT,
	MAX_WILDCARD_MATCH_LENGTH_LIMIT,
	THEMES,
	useSettings
} from '@/composables/useSettings.ts';

const { onePlayerLimit, renderAmount, theme, wildcardMatchLengthLimit } = useSettings();

const dialog = useTemplateRef('dialog');

function toggle(): void {
	if (!dialog.value) {
		return;
	}
	if (dialog.value.open) {
		dialog.value.close();
	} else {
		dialog.value.showModal();
	}
}

defineExpose({ toggle });

/** clamps a number input's value, then writes it back so the input shows what was actually saved */
function readNumberInput(event: Event, fallback: number, min: number, max: number): number {
	const input = event.target as HTMLInputElement;
	let value = Number.parseInt(input.value, 10);

	if (Number.isNaN(value)) {
		value = fallback;
	}

	if (value < min) {
		value = min;
	} else {
		playOver9000(value);
	}

	value = Math.min(value, max);
	input.value = value.toString();
	return value;
}

function onRenderAmountChange(event: Event): void {
	renderAmount.value = readNumberInput(event, defaultRenderAmount(), 25, MAX_RENDER_AMOUNT);
}

function onWildcardMatchLengthLimitChange(event: Event): void {
	wildcardMatchLengthLimit.value = readNumberInput(
		event,
		defaultWildcardMatchLengthLimit(),
		1,
		MAX_WILDCARD_MATCH_LENGTH_LIMIT
	);
}
</script>

<template>
	<dialog id="settings-dialog" ref="dialog" @click.self="dialog?.close()">
		<div class="dialog-container" @click.stop>
			<button id="close-button" autofocus @click="toggle">
				<span class="icon" v-html="closeSVG" />
			</button>
			<h2>Settings</h2>
			<div id="general-settings">
				<label for="one-player-limit">
					<input id="one-player-limit" v-model="onePlayerLimit" type="checkbox" />One player limit<br />
					<small class="setting-description">Pauses embeds so that only one plays at a time.</small>
				</label>
				<br />
				<label for="render-amount">
					<input
						id="render-amount"
						min="0"
						step="25"
						title=""
						type="number"
						:value="renderAmount"
						@change="onRenderAmountChange" />{{ `Render ${renderAmount} results at once` }}<br />
					<small class="setting-description">Max is 1500.</small>
				</label>
				<br />
				<label for="wildcard-match-length-limit">
					<input
						id="wildcard-match-length-limit"
						min="0"
						step="25"
						title=""
						type="number"
						:value="wildcardMatchLengthLimit"
						@change="onWildcardMatchLengthLimitChange" />{{
						`Limit * matches to ${wildcardMatchLengthLimit} characters`
					}}<br />
					<small class="setting-description"
						>Lower this to prevent overly long wildcard (*) matches.<br />Max is 500.</small
					>
				</label>
			</div>
			<h3>Theme</h3>
			<div id="theme-choice">
				<button
					v-for="choice in THEMES"
					:id="choice"
					:key="choice"
					class="circle"
					:class="{ selected: choice === theme }"
					@click="theme = choice" />
			</div>
		</div>
	</dialog>
</template>

<style lang="scss">
#settings-dialog {
	accent-color: var(--form-accent-color);
	background-color: var(--modal-background-color);
	border-radius: 8px;
	border: 1px solid var(--form-border-color);
	box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
	caret-color: var(--form-caret-color);
	color: var(--text-color);
	font-size: 1.2rem;
	padding: 0;
	position: relative;
	width: clamp(20rem, 70%, 32rem);

	.dialog-container {
		padding: 1.5rem;
	}

	.setting-description {
		display: block;
		font-size: 0.87rem;
		opacity: 0.69;
		padding-top: 0.5rem;
	}

	#close-button {
		background: none;
		border: none;
		cursor: pointer;
		position: absolute;
		right: 0.5rem;
		top: 0.5rem;

		.icon svg {
			height: 1.2rem;

			&:hover {
				fill: var(--close-icon-hover-color);
			}
		}
	}

	#general-settings {
		input {
			background-color: var(--input-background-color);
			border-radius: 0.25rem;
			border: 1px solid var(--form-border-color);
			color: var(--input-text-color);
			font-family: inherit;
			font-size: 1rem;
			padding: 0.125rem;

			&[type='checkbox'] {
				height: 1.125rem;
				margin-right: 0.5rem;
				width: 3.125rem;
			}

			&[type='number'] {
				height: 1.125rem;
				margin-right: 0.5rem;
				width: 3.6rem;
			}
		}
	}

	#theme-choice {
		display: flex;
		gap: 0.5rem;
		justify-content: space-evenly;
		margin-bottom: 1rem;

		.circle {
			border-radius: 50%;
			border: 2px solid var(--inactive-theme-border-color);
			cursor: pointer;
			height: 1.5rem;
			width: 1.5rem;

			&:hover {
				transform: scale(1.1);
			}

			&.selected {
				border: 0.2rem solid var(--active-theme-border-color);
				transform: scale(1.2);
			}

			&#light {
				background-color: #f5f5f5;
			}

			&#dark {
				background-color: #191919;
			}

			&#dark-blue {
				background-color: #012846;
			}
		}
	}

	&::backdrop {
		background-color: var(--modal-backdrop-color);
	}
}
</style>
