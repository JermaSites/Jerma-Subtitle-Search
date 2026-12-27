export interface StatsVideo {
	id: string;
	title: string;
	/** when it was streamed if known, otherwise when it was uploaded */
	date: string;
	/** in seconds */
	duration: number;
	isStream: boolean;
}

export interface WordTrend {
	word: string;
	/** how often it's said, per year */
	counts: number[];
}

export interface RankedVideo {
	id: string;
	title: string;
	date: string;
	/** in seconds */
	duration: number;
	/** what it's ranked by */
	rate: number;
	count: number;
}

export interface Growth {
	/** e.g. `2011-01` */
	months: string[];
	/** at the end of each month */
	totals: number[];
}

export interface Stats {
	defaultWords: WordTrend[];
	/** games and shows with the most hours, all parts added together */
	series: { title: string; duration: number; videos: number }[];
	/** by swears per hour */
	sweariest: RankedVideo[];
	uniqueWordCount: number;
	videos: StatsVideo[];
	/** number of days with a stream, starting with Monday */
	weekdays: number[];
	wordCount: number;
	wordGrowth: Growth;
	years: { year: number; duration: number; words: { word: string; count: number }[] }[];
}
