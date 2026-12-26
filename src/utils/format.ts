import type { TranscriptLine } from '@/types/search.d.ts';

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
export function highlightLine(line: TranscriptLine): TextSegment[] {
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

/** e.g. `1 match` or `1,234 matches` */
export const plural = (count: number, word: string): string =>
	`${count.toLocaleString()} ${count === 1 ? word : `${word}${word.endsWith('h') ? 'es' : 's'}`}`;

const pad = (num: number): string => num.toString().padStart(2, '0');

/** formats seconds as `HH:MM:SS` */
export function formatTimestamp(seconds: number): string {
	return [Math.floor(seconds / 3600), Math.floor(seconds / 60) % 60, seconds % 60].map(pad).join(':');
}

/** formats seconds as `H:MM:SS`, or `M:SS` when shorter than an hour */
export function formatDuration(seconds: number): string {
	return formatTimestamp(seconds).replace(/^(?:00:)?0?/, '');
}

/** links to the subtitle file in GitHub's editor */
export function subtitleEditURL(subtitleFilename: string): string {
	return `https://github.com/JermaSites/Jerma-Subtitle-Search/edit/main/src/assets/subtitles/${encodeURIComponent(subtitleFilename)}`;
}

export function youtubeURL(videoID: string, second: number): string {
	return `https://www.youtube.com/watch?v=${videoID}&t=${second}s`;
}

export function youtubeSearchURL(query: string): string {
	return `https://www.youtube.com/results?${new URLSearchParams({ search_query: query }).toString()}`;
}
