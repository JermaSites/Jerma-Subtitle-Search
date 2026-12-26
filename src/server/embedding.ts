export const EMBEDDING_MODEL = '@cf/qwen/qwen3-embedding-0.6b';
/** the model returns 1024, but is trained so that they can be trimmed */
const DIMENSIONS = 512;
/** transcripts are split into segments of about this many seconds */
const SEGMENT_LENGTH = 60;
/** shorter segments are mostly silence */
const MIN_WORDS = 8;

export interface Segment {
	/** seconds from the start of the video */
	start: number;
	text: string;
}

/** cuts an embedding short and scales it back to a length of 1 */
export function shortenEmbedding(embedding: number[]): number[] {
	const short = embedding.slice(0, DIMENSIONS);
	const length = Math.hypot(...short);
	return short.map((value) => value / length);
}

/** joins the lines of a transcript (`\n<second>\t<text>` per line) into segments */
export function splitSegments(transcript: string): Segment[] {
	const segments: Segment[] = [];
	for (const line of transcript.split('\n').slice(1)) {
		const [second, text = ''] = line.split('\t');
		const time = Number(second);
		const current = segments.at(-1);
		if (current && time - current.start < SEGMENT_LENGTH) {
			current.text += ` ${text}`;
		} else {
			segments.push({ start: time, text });
		}
	}
	return segments.filter(({ text }) => text.split(' ').length >= MIN_WORDS);
}

/** has to be unique in the whole index */
export const vectorID = (videoID: string, start: number): string => `${videoID}:${start}`;
