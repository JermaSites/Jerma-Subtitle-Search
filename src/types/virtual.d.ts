declare module 'virtual:missing-thumbnails' {
	/** IDs of videos without a thumbnail */
	const missingThumbnails: string[];
	export default missingThumbnails;
}

declare module 'virtual:stats' {
	import type { Stats } from '@/types/stats.d.ts';

	const stats: Stats;
	export default stats;
}

/** a line per word, e.g. `pizza 0,4,12` with the counts per year */
declare module 'virtual:word-counts' {
	const wordCounts: string;
	export default wordCounts;
}

/** the years that have videos */
declare module 'virtual:video-years' {
	const videoYears: number[];
	export default videoYears;
}
