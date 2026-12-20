import type { SubtitleLine } from 'jerma-subtitle-search-types';

export interface TextSegment {
	text: string;
	/** Twitch username for `@mentions` */
	username?: string;
	/** whether the text matched the search query */
	highlighted?: boolean;
}

/** splits a stream title so `@username` mentions can be linked to their Twitch channels */
export function formatStreamTitle(title: string): TextSegment[] {
	const segments: TextSegment[] = [];
	const usernameRegex = /@(?<username>\w+)/g;
	let lastIndex = 0;

	for (const match of title.matchAll(usernameRegex)) {
		if (match.index > lastIndex) {
			segments.push({ text: title.slice(lastIndex, match.index) });
		}
		const username = match.groups!.username!;
		segments.push({ text: `@${username}`, username: username.toLowerCase() });
		lastIndex = match.index + match[0].length;
	}

	if (lastIndex < title.length) {
		segments.push({ text: title.slice(lastIndex) });
	}

	return segments;
}

/** splits a subtitle line into plain and highlighted segments */
export function highlightLine(line: SubtitleLine): TextSegment[] {
	const segments: TextSegment[] = [];
	let offset = 0;

	for (const { start, end } of line.highlights ?? []) {
		if (start > offset) {
			segments.push({ text: line.text.slice(offset, start) });
		}
		segments.push({ text: line.text.slice(start, end), highlighted: true });
		offset = end;
	}

	if (offset < line.text.length) {
		segments.push({ text: line.text.slice(offset) });
	}

	return segments;
}

/** converts an `MM:SS.xx` subtitle timestamp to whole seconds */
export function timestampToSeconds(timestamp: string): number {
	const [minutes = '', seconds = ''] = timestamp.split(':');
	return Number.parseInt(minutes, 10) * 60 + Number.parseInt(seconds, 10);
}

const pad = (num: number): string => num.toString().padStart(2, '0');

/** converts an `MM:SS.xx` subtitle timestamp to `HH:MM:SS` */
export function formatTimestamp(timestamp: string): string {
	const [minutes = 0, seconds = 0] = timestamp.split(':').map(Number);
	let totalSeconds = Math.floor(minutes * 60 + seconds);
	const hours = Math.floor(totalSeconds / 3600);
	totalSeconds %= 3600;
	const mins = Math.floor(totalSeconds / 60);
	const secs = totalSeconds % 60;
	return `${pad(hours)}:${pad(mins)}:${pad(secs)}`;
}

/** links to the subtitle file in GitHub's editor */
export function subtitleEditURL(subtitleFilename: string): string {
	return `https://github.com/JermaSites/Jerma-Subtitle-Search/edit/main/src/assets/subtitles/${encodeURIComponent(subtitleFilename)}`;
}

export function youtubeURL(videoID: string, second: number): string {
	return `https://www.youtube.com/watch?v=${videoID}&t=${second}s`;
}
