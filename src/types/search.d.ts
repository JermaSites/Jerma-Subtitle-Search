export type VideoKind = 'stream' | 'video';
export type ResultsView = 'cards' | 'list';
export type SearchMode = 'vector' | 'words';
export type SearchSort = 'longest' | 'newest' | 'oldest' | 'relevance' | 'shortest';

export interface Highlight {
	start: number;
	end: number;
}

export interface TranscriptLine {
	/** seconds from the start of the video */
	time: number;
	text: string;
	highlights?: Highlight[];
}

export interface SearchResult {
	id: string;
	title: string;
	/** in seconds */
	duration: number;
	upload_date: string;
	stream_title: string | null;
	stream_date: string | null;
	subtitle_filename: string;
	matchCount: number;
	/** the lines with matches in them, or segments of about a minute for vector search */
	lines: TranscriptLine[];
	/** whether there are more matches than the ones in `lines`, happens with very common words */
	truncated: boolean;
}

export interface SearchResponse {
	results: SearchResult[];
	/** number of matching videos, an upper limit when `exact` is false */
	total: number;
	/** wildcard searches can only be counted exactly by reading every candidate */
	exact: boolean;
	/** offset of the next page, `null` on the last one */
	next: number | null;
}
