<script setup lang="ts">
import omoP from '@/assets/images/omoP.avif';
import spynx from '@/assets/images/spynx.avif';
import osmoAudio from '@/assets/audio/OSMO.opus';
import daxMug from '@/assets/images/daxMug.avif';
import omoJam from '@/assets/images/omoJam.avif';
import patGlu from '@/assets/images/patGlu.avif';
import phloxB from '@/assets/images/phloxB.avif';
import picMin from '@/assets/images/picMin.avif';
import spynxP from '@/assets/images/spynxP.avif';
import scornAudio from '@/assets/audio/SCORN.opus';
import mornReal from '@/assets/images/mornReal.avif';
import spynxSit from '@/assets/images/spynxSit.avif';
import tuvokLUL from '@/assets/images/tuvokLUL.avif';
import bounceDoc from '@/assets/images/bounceDoc.avif';
import bounceDok from '@/assets/images/bounceDok.avif';
import honseWalk from '@/assets/images/honseWalk.avif';
import trollface from '@/assets/images/trollface.avif';
import spynxHeart from '@/assets/images/spynxHeart.avif';
import actualEntertainment from '@/assets/images/actualEntertainment.avif';
import { seekEmbed } from '@/utils/embed.ts';
import { useEventListener } from '@vueuse/core';
import { onBeforeUnmount, useTemplateRef } from 'vue';
import { useSettings } from '@/composables/useSettings.ts';
import { DEFAULT_FAVICON, DEFAULT_LOGO_LINK, useSecretState } from '@/composables/useSecretState.ts';

interface Secret {
	pattern: RegExp;
	/** values for the `secret-theme` attribute on `<html>` */
	themes: (() => string[]) | string[];
	favicon?: string;
	logoLink?: string;
	title?: string;
	audio?: { src: string; volume?: number };
	images?: { id: string; alt: string; src: string }[];
	rickroll?: boolean;
}

const RICKROLL_VIDEO_ID = 'dQw4w9WgXcQ';

const { query } = defineProps<{ query: string }>();

const { useWordBoundaries } = useSettings();
const { favicon, logoLink, title } = useSecretState();

const SECRETS: Secret[] = [
	{ pattern: /\baustralian?s?\b/i, themes: ['australia'] },
	{ pattern: /\bbuffy\b/i, themes: ['buffy'] },
	{
		pattern: /\bgongo\b/i,
		themes: ['gongo'],
		favicon: daxMug,
		logoLink: 'https://www.twitch.tv/greatsphynx',
		title: 'gongo',
		images: [
			{ id: 'mornReal', src: mornReal, alt: 'morn from star-trek spinning' },
			{ id: 'actualEntertainment', src: actualEntertainment, alt: 'description of gongo: actual entertainment' },
			{ id: 'spynxHeart', src: spynxHeart, alt: 'color changing text that reads: sphynx <3' },
			{ id: 'honseWalk', src: honseWalk, alt: 'fat horse walking in a circle around a bottle of glue' },
			{ id: 'spynx', src: spynx, alt: 'super tiny spynx' },
			{ id: 'patGlu', src: patGlu, alt: 'bottle of glue' },
			{ id: 'bounceDoc', src: bounceDoc, alt: 'doc from star-trek bouncing up and down' },
			{ id: 'bounceDok', src: bounceDok, alt: 'doc from star-trek bouncing up and down' },
			{ id: 'phloxB', src: phloxB, alt: 'phlox from star-trek suppressing his laughter' },
			{ id: 'tuvokLUL', src: tuvokLUL, alt: 'tuvok from star-trek looking up' },
			{ id: 'daxMug', src: daxMug, alt: 'mug of jadzia dax from star-trek staring at you from behind tuvok' }
		]
	},
	{ pattern: /\bminecraft\b/i, themes: ['minecraft'] },
	{
		pattern: /\bos?mo\b/i,
		themes: () => (useWordBoundaries.value ? ['osmo'] : ['osmo', 'repeat-background']),
		favicon: omoJam,
		logoLink: 'https://www.twitch.tv/greatsphynx/clip/RamshackleUnsightlyBulgogiTwitchRPG-Uzk-4z1kJvKa_KVI',
		title: 'OSMO',
		audio: { src: osmoAudio, volume: 0.5 },
		images: [
			{ id: 'omoJam', src: omoJam, alt: 'osmo from gongo jamming' },
			{ id: 'omoP', src: omoP, alt: 'osmo from gongo looking happy' }
		]
	},
	{
		pattern: /\bpicmin|pikmin\b/i,
		themes: ['picmin'],
		images: [{ id: 'picMin', src: picMin, alt: 'picard from star-trek as a pikmin in a dress' }]
	},
	{ pattern: /\brickroll\b/i, themes: ['rickroll'], rickroll: true },
	{ pattern: /\bscorn\b/i, themes: ['SCORN'], audio: { src: scornAudio } },
	{
		pattern: /\bsphynx|spynx\b/i,
		themes: ['sphynx'],
		favicon: spynx,
		logoLink: 'https://www.twitch.tv/greatsphynx',
		images: [
			{ id: 'spynxSit', src: spynxSit, alt: 'sphynx from gongo sitting awkwardly' },
			{ id: 'spynxP', src: spynxP, alt: 'sphynx from gongo looking happy' }
		]
	},
	{ pattern: /\bandy|terraria\b/i, themes: ['terraria'] }
];

const secret = SECRETS.find(({ pattern }) => pattern.test(query));
const sound = secret?.audio && playSound(secret.audio.src, secret.audio.volume);

if (secret) {
	const themes = typeof secret.themes === 'function' ? secret.themes() : secret.themes;
	document.documentElement.setAttribute('secret-theme', themes.join('  '));
	if (secret.favicon) {
		favicon.value = secret.favicon;
	}
	if (secret.logoLink) {
		logoLink.value = secret.logoLink;
	}
	if (secret.title) {
		title.value = secret.title;
	}
}

const rickrollEmbed = useTemplateRef('rickrollEmbed');
let rickrollPlaying = false;

if (secret?.rickroll) {
	useEventListener(document, 'click', (event) => {
		if (!(event.target instanceof Element) || !event.target.closest('a.seek')) {
			return;
		}
		rickrollEmbed.value?.classList.remove('hidden');
		if (!rickrollPlaying) {
			void seekEmbed(RICKROLL_VIDEO_ID, 0);
			favicon.value = trollface;
			rickrollPlaying = true;
		}
	});
}

onBeforeUnmount(() => {
	sound?.unload();
	document.documentElement.removeAttribute('secret-theme');
	favicon.value = DEFAULT_FAVICON;
	logoLink.value = DEFAULT_LOGO_LINK;
	title.value = null;
});
</script>

<script lang="ts">
import over9000Audio from "@/assets/audio/IT'S-OVER-9000.opus";
import { Howl } from 'howler';

function playSound(src: string, volume = 1): Howl {
	return new Howl({ src, volume, format: ['opus'], autoplay: true });
}

let over9000Played = false;

/** plays once per page load */
export function playOver9000(value: number): void {
	if (value > 9000 && !over9000Played) {
		playSound(over9000Audio, 0.69);
		over9000Played = true;
	}
}
</script>

<template>
	<div id="secrets">
		<img v-for="image in secret?.images" :id="image.id" :key="image.id" :alt="image.alt" :src="image.src" />
	</div>
	<Teleport v-if="secret?.rickroll" to="body">
		<lite-youtube
			id="secret-embed"
			ref="rickrollEmbed"
			class="video-embed hidden"
			js-api="true"
			params="color=white"
			:videoid="RICKROLL_VIDEO_ID" />
	</Teleport>
</template>

<style lang="scss">
.hidden {
	display: none;
}

:root {
	&[secret-theme='australia'] {
		#logo,
		#github,
		.video-embed,
		#search-bar .icon svg,
		input[name='searchQuery'] {
			transform: scaleY(-1);
		}
	}

	&[secret-theme*='buffy'] {
		#settings-dialog {
			background-image: url('@/assets/images/buffyBleh.avif');
			background-position: center;
			background-repeat: no-repeat;
			background-size: cover;

			> *:not(#close-button) {
				opacity: 0;
			}
		}
	}

	&[secret-theme='gongo'] {
		#page-container {
			background-image: url('@/assets/images/gongoCrystal.avif');
			background-position: center;
			background-repeat: no-repeat;
			background-size: cover;
			position: relative;
			overflow: hidden;
			width: 100%;

			form#search-bar {
				width: 95%;
				z-index: 1;
				opacity: 0.25;

				@media screen and (min-width: 768px) {
					width: 80%;
				}
			}

			img {
				&#mornReal {
					left: 4rem;
					position: absolute;
					top: 0;
					transform: scale(1, -1);
					width: 4rem;
					z-index: 0;
				}

				&#actualEntertainment {
					right: 0;
					position: absolute;
					top: 0;
					height: 2rem;
				}

				&#spynxHeart {
					position: absolute;
					right: 0.69rem;
					top: 2rem;
				}

				&#spynx {
					bottom: 0;
					left: 0;
					position: absolute;
					width: 0.5rem;
				}

				&#honseWalk {
					bottom: 0.42rem;
					left: 0.5rem;
					position: absolute;
					width: 12rem;
					z-index: 1;
				}

				&#patGlu {
					bottom: 0;
					left: 4.2rem;
					position: absolute;
					width: 3rem;
					z-index: 0;
				}

				&#bounceDoc {
					bottom: -2rem;
					position: absolute;
					right: 11rem;
					width: 5rem;
				}

				&#bounceDok {
					bottom: -1rem;
					height: 4.2rem;
					position: absolute;
					right: 15.45rem;
					width: 3rem;
				}

				&#phloxB {
					bottom: 0;
					position: absolute;
					right: 5.75rem;
					width: 5rem;
				}

				&#tuvokLUL {
					bottom: 0;
					position: absolute;
					right: -0.6rem;
					width: 6.5rem;
					z-index: 1;
				}

				&#daxMug {
					bottom: -0.3rem;
					position: absolute;
					right: -0.5rem;
					width: 2rem;
					z-index: 0;
				}
			}
		}

		#page-info,
		#results .heading,
		#results > h2,
		#header #left #logo img#erma985 {
			display: none;
		}

		#results #results-list {
			margin: 0 auto;
			opacity: 0.5;
			position: relative;
			width: 95%;
			z-index: 1;

			@media screen and (min-width: 768px) {
				width: 80%;
			}
		}

		img#J {
			content: url('@/assets/images/gongo.avif');
		}
	}

	&[secret-theme='minecraft'] {
		font-family: 'Minecraft', monospace;
	}

	&[secret-theme*='osmo'] {
		--button-background-color: #320032 !important;
		--button-hover-background-color: #682b70 !important;
		--button-text-color: #ff00ff !important;
		--form-accent-color: #753175 !important;
		--form-border-color: #772f77 !important;
		--header-background-color: #160016 !important;
		--highlight-background-color: #a100a1 !important;
		--highlight-text-color: #ffffff !important;
		--icon-color: #a100a1 !important;
		--icon-hover-color: #ff00ff !important;
		--input-background-color: #915f91 !important;
		--input-hover-background-color: #b165b1 !important;
		--result-item-border-color: #a100a170 !important;
		--result-text-color: #ffffff !important;
		--result-title-background-color: #160016be !important;

		body {
			background-image: url('@/assets/images/omoReal.avif');
			background-position: center;
			background-repeat: no-repeat;
			background-size: cover;
			height: 100%;
			min-height: 100dvh;
		}

		form#search-bar {
			opacity: 0.5;
		}

		#page-container {
			position: relative;

			#results {
				.video-embed,
				.video-info > h3#title {
					opacity: 0.5;
				}

				.result-item {
					background-image: url('@/assets/images/omoStare.avif');
					background-position: center;
					background-repeat: no-repeat;
					background-size: cover;
				}
			}

			img {
				&#omoJam {
					bottom: 0;
					left: 0;
					position: absolute;
					width: 5%;
					z-index: 0;
				}

				&#omoP {
					bottom: 0;
					position: absolute;
					right: 0;
					width: 2%;
					z-index: 1;
				}
			}
		}

		#header #left #logo img {
			&#J {
				content: url('@/assets/images/babaOsmo.avif');
			}

			&#erma985 {
				display: none;
			}
		}
	}

	&[secret-theme='picmin'] {
		#page-container {
			overflow: hidden;
			position: relative;

			img {
				&#picMin {
					bottom: 0;
					left: 50%;
					position: absolute;
					transform: translateX(-50%);
					width: 4.2%;
				}
			}
		}
	}

	&[secret-theme*='repeat-background'] {
		body {
			background-repeat: repeat;
			background-size: auto;
		}
	}

	&[secret-theme='rickroll'] {
		.video-embed[videoid='dQw4w9WgXcQ'] {
			height: 100dvh;
			left: 0;
			max-width: unset;
			position: fixed;
			top: 0;
			width: 100dvw;
			z-index: -1;
		}

		iframe[title='Rick Astley - Never Gonna Give You Up (Official Music Video)'] {
			pointer-events: none;
		}
	}

	&[secret-theme='SCORN'] {
		#header #left #logo img#erma985 {
			display: none;
		}

		img#J {
			content: url('@/assets/images/SCORN.avif');
		}
	}

	&[secret-theme='sphynx'] {
		#page-container {
			position: relative;
			overflow: hidden;

			img {
				&#spynxSit {
					position: absolute;
					bottom: 0;
					left: 0;
					width: 21%;
				}

				&#spynxP {
					position: absolute;
					bottom: 0;
					right: 0;
					width: 3%;
				}
			}
		}

		#header #left #logo img#erma985 {
			display: none;
		}

		img#J {
			content: url('@/assets/images/gongo.avif');
		}
	}

	&[secret-theme='terraria'] {
		font-family: 'Andy', sans-serif;
	}
}
</style>
