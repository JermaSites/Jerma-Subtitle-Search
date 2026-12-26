import { shallowReactive } from 'vue';
import { useSettings } from '@/composables/useSettings.ts';

interface LiteYouTubeElement extends HTMLElement {
	getYTPlayer: () => Promise<YT.Player>;
}

/** IDs of videos that have been started, their embeds have to stay in the page to keep playing */
export const playedVideos = shallowReactive(new Set<string>());

let latestPlayedVideoID = '';

/** pauses every activated embed except the one that's meant to be playing */
function pauseOtherEmbeds(): void {
	for (const iframe of document.querySelectorAll<HTMLIFrameElement>('lite-youtube > iframe')) {
		const liteYtEmbed = iframe.closest('lite-youtube');
		if (liteYtEmbed && liteYtEmbed.getAttribute('videoid') !== latestPlayedVideoID) {
			iframe.contentWindow?.postMessage(JSON.stringify({ event: 'command', func: 'pauseVideo', args: [] }), '*');
		}
	}
}

/** activates the `<lite-youtube>` embed for a video (if needed) and plays it from the given second */
export async function seekEmbed(videoID: string, second: number): Promise<void> {
	const { onePlayerLimit } = useSettings();
	latestPlayedVideoID = videoID;
	playedVideos.add(videoID);
	const embed = document.querySelector<LiteYouTubeElement>(`lite-youtube[videoid='${videoID}']`);

	try {
		const player = await embed!.getYTPlayer();

		player.addEventListener('onStateChange', (event: YT.OnStateChangeEvent) => {
			if (event.data === YT.PlayerState.BUFFERING) {
				latestPlayedVideoID = videoID;
			}

			if (event.data === YT.PlayerState.PLAYING && onePlayerLimit.value) {
				if (videoID === latestPlayedVideoID) {
					pauseOtherEmbeds();
				} else {
					player.pauseVideo();
				}
			}
		});

		player.seekTo(second, true);
		player.playVideo();
	} catch {
		console.error('Failed to seek video', videoID);
	}
}
