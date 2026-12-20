<script setup lang="ts">
import githubSVG from '@/assets/images/github.svg?raw';
import settingsSVG from '@/assets/images/settings.svg?raw';
import SettingsDialog from '@/components/SettingsDialog.vue';
import { useTemplateRef } from 'vue';
import { useSecretState } from '@/composables/useSecretState.ts';

const { logoLink } = useSecretState();
const settings = useTemplateRef('settings');
</script>

<template>
	<nav id="header">
		<div id="left">
			<div id="logo">
				<a :href="logoLink" target="_blank" rel="noreferrer">
					<img id="J" alt="Jerma J Logo" src="@/assets/images/J.avif" />
					<img id="erma985" alt="erma985" src="@/assets/images/erma985.avif" />
				</a>
			</div>
		</div>
		<div id="right">
			<button id="show-settings-modal" title="Settings" @click="settings?.toggle()">
				<span class="icon" v-html="settingsSVG" />
			</button>
			<SettingsDialog ref="settings" />
			<a
				href="https://github.com/JermaSites/Jerma-Subtitle-Search"
				target="_blank"
				title="please consider starring <3"
				rel="noopener">
				<span class="icon" v-html="githubSVG" />
			</a>
		</div>
	</nav>
</template>

<style lang="scss">
#header {
	align-items: center;
	background-color: var(--header-background-color);
	color: var(--header-text-color);
	display: flex;
	justify-content: space-between;
	padding: 0.625rem 1.25rem;

	.icon svg {
		height: 2rem;
	}

	#left {
		align-items: center;
		display: flex;

		#logo {
			align-items: center;
			display: none;
			margin-right: 1.25rem;

			@media screen and (min-width: 180px) {
				display: flex;
			}

			a {
				display: inline-flex;
			}

			img {
				height: 2.5rem;

				&#J {
					margin-right: -0.69rem;
				}

				&#erma985 {
					display: none;

					@media screen and (min-width: 310px) {
						display: flex;
					}
				}
			}
		}
	}

	#right {
		a,
		button#show-settings-modal {
			align-items: center;
			display: inline-flex;
			justify-content: center;
			margin-right: 1rem;
			padding: 0.25rem;
		}

		button#show-settings-modal {
			background: none;
			border: none;
			cursor: pointer;
		}
	}
}
</style>
