import fs from 'node:fs';
import path from 'node:path';
import { findGrowth } from '../utils/growth.ts';
import { englishDataset, englishRecommendedTransformers, RegExpMatcher } from 'obscenity';
import type { Plugin } from 'vite-plus';
import type { RankedVideo, Stats, StatsVideo } from '@/types/stats.d.ts';

const ASSETS = path.resolve(import.meta.dirname, '../assets');
const STATS_MODULE = 'virtual:stats';
const WORDS_MODULE = 'virtual:word-counts';
const YEARS_MODULE = 'virtual:video-years';

/** there are only 4 videos before this */
const FIRST_YEAR = 2011;
const MAX_SERIES = 10;
const MAX_SWEARIEST = 10;
const WORDS_PER_YEAR = 6;
/** words that can be looked up, there are over 100,000 others */
const MIN_WORD = { count: 50, videos: 5 };
/** how much more common than in other years a word has to be to stand out */
const MIN_RATIO = 3;
/** short videos would win with only a few words */
const MIN_RANKED_DURATION = 1800;
/** shown in the word chart at first */
const DEFAULT_WORDS = ['andy', 'sus', 'rats', 'shpee'];

const swears = new RegExpMatcher({ ...englishDataset.build(), ...englishRecommendedTransformers });

interface WordCount {
	/** per year */
	counts: number[];
	isSwear: boolean;
	/** number of videos per year */
	videos: number[];
}

const sum = (numbers: number[]): number => numbers.reduce((total, number) => total + number, 0);

const toSeconds = (duration: string): number =>
	duration.split(':').reduce((total, part) => total * 60 + Number.parseInt(part, 10), 0);

interface Video {
	id: string;
	title: string;
	duration: string;
	upload_date: string;
	stream_title: string | null;
	/** sometimes only a year */
	stream_date: string | null;
}

const readVideos = (): Video[] => JSON.parse(fs.readFileSync(path.join(ASSETS, 'videos.json'), 'utf8')) as Video[];

/** the number of days with a stream, starting with Monday */
function countWeekdays(videos: Video[]): number[] {
	const counts = [0, 0, 0, 0, 0, 0, 0];
	for (const date of new Set(videos.map(({ stream_date }) => stream_date))) {
		if (date?.length === 10) {
			counts[(new Date(date).getUTCDay() + 6) % 7]!++;
		}
	}
	return counts;
}

function toStatsVideos(videos: Video[]): StatsVideo[] {
	return videos.map(({ id, title, duration, upload_date, stream_date, stream_title }) => ({
		id,
		title,
		date: stream_date ?? upload_date,
		duration: toSeconds(duration),
		isStream: (stream_title ?? stream_date) !== null
	}));
}

/** the years that have videos */
const findYears = (): number[] =>
	[...new Set(toStatsVideos(readVideos()).map(({ date }) => Number.parseInt(date, 10)))].toSorted((a, b) => a - b);

function countSeries(videos: StatsVideo[]): Stats['series'] {
	const series = new Map<string, { duration: number; videos: number }>();
	for (const { title, duration } of videos) {
		const name = title.replace(/ \(?(?:Part \d|2nd Playthrough).*$/, '');
		const entry = series.get(name) ?? { duration: 0, videos: 0 };
		entry.duration += duration;
		entry.videos++;
		series.set(name, entry);
	}
	return Array.from(series, ([title, entry]) => ({ title, ...entry }))
		.toSorted((a, b) => b.duration - a.duration)
		.slice(0, MAX_SERIES);
}

/** the words that stand out the most compared to other years */
function findYearWords(words: Map<string, WordCount>, totals: number[], year: number): Stats['years'][number]['words'] {
	const others = sum(totals) - totals[year]!;
	const candidates = Array.from(words, ([word, { counts, videos }]) => {
		const count = counts[year]!;
		// the added numbers keep words that are rare everywhere from winning
		const ratio = (count + 1) / totals[year]! / ((sum(counts) - count + 5) / others);
		return { word, count, ratio, videos: videos[year]!, score: Math.log(ratio) * Math.sqrt(count) };
	})
		.filter(({ word, ratio, videos }) => ratio >= MIN_RATIO && videos >= MIN_RATIO && /^\p{L}{3,14}$/u.test(word))
		.toSorted((a, b) => b.score - a.score);

	const picked: Stats['years'][number]['words'] = [];
	for (const { word, count } of candidates) {
		// e.g. both singular and plural
		if (!picked.some((other) => other.word.startsWith(word) || word.startsWith(other.word))) {
			picked.push({ word, count });
		}
		if (picked.length === WORDS_PER_YEAR) {
			break;
		}
	}
	return picked;
}

function createStats(): { stats: Stats; wordCounts: string } {
	const rawVideos = readVideos();
	const videos = toStatsVideos(rawVideos);
	const files = new Map(
		fs.readdirSync(path.join(ASSETS, 'subtitles')).map((name) => [name.slice(-19, -8), name] as const)
	);
	const yearCount = Math.max(...videos.map(({ date }) => Number.parseInt(date, 10))) - FIRST_YEAR + 1;
	const perYear = (): number[] => Array.from({ length: yearCount }, () => 0);

	const words = new Map<string, WordCount>();
	const totals = perYear();
	const durations = perYear();
	const spoken: Parameters<typeof findGrowth>[1] = [];
	const sweariest: RankedVideo[] = [];
	let wordCount = 0;

	for (const { id, title, date, duration } of videos) {
		const filename = files.get(id);
		if (!filename) {
			continue;
		}
		const text = fs
			.readFileSync(path.join(ASSETS, 'subtitles', filename), 'utf8')
			.replace(/^\d[\d:,.> -]*\r?$/gm, '')
			.toLowerCase()
			.replaceAll('’', "'");
		const videoWordCount = text.match(/\S+/g)?.length ?? 0;
		wordCount += videoWordCount;
		spoken.push({ date, count: videoWordCount });

		const year = Number.parseInt(date, 10) - FIRST_YEAR;
		if (year < 0) {
			continue;
		}
		durations[year]! += duration;
		const seen = new Set<string>();
		let swearCount = 0;
		for (const word of text.match(/[a-z\dß-ɏ]+(?:'[a-z\dß-ɏ]+)*/g) ?? []) {
			let entry = words.get(word);
			if (!entry) {
				entry = { counts: perYear(), isSwear: swears.hasMatch(word), videos: perYear() };
				words.set(word, entry);
			}
			entry.counts[year]!++;
			totals[year]!++;
			swearCount += entry.isSwear ? 1 : 0;
			if (!seen.has(word)) {
				seen.add(word);
				entry.videos[year]!++;
			}
		}
		if (duration >= MIN_RANKED_DURATION) {
			sweariest.push({ id, title, date, duration, rate: swearCount / (duration / 3600), count: swearCount });
		}
	}

	const common = new Map(
		[...words].filter(([, entry]) => sum(entry.counts) >= MIN_WORD.count && sum(entry.videos) >= MIN_WORD.videos)
	);
	return {
		stats: {
			defaultWords: DEFAULT_WORDS.flatMap((word) => {
				const entry = words.get(word);
				return entry ? [{ word, counts: entry.counts }] : [];
			}),
			sweariest: sweariest.toSorted((a, b) => b.rate - a.rate).slice(0, MAX_SWEARIEST),
			series: countSeries(videos),
			uniqueWordCount: words.size,
			videos,
			weekdays: countWeekdays(rawVideos),
			wordCount,
			wordGrowth: findGrowth(FIRST_YEAR, spoken),
			years: durations.map((duration, year) => ({
				year: FIRST_YEAR + year,
				duration,
				words: findYearWords(common, totals, year)
			}))
		},
		wordCounts: Array.from(common, ([word, { counts }]) => `${word} ${counts.join(',')}`).join('\n')
	};
}

/** makes statistics about the videos and subtitles available to the site */
export function stats(): Plugin {
	let created: ReturnType<typeof createStats> | null = null;

	return {
		name: 'stats',
		resolveId: (id) => ([STATS_MODULE, WORDS_MODULE, YEARS_MODULE].includes(id) ? `\0${id}` : undefined),
		load(id): string | undefined {
			if (id === `\0${YEARS_MODULE}`) {
				return `export default ${JSON.stringify(findYears())}`;
			}
			if (id !== `\0${STATS_MODULE}` && id !== `\0${WORDS_MODULE}`) {
				return undefined;
			}
			// takes a few seconds
			created ??= createStats();
			return `export default ${JSON.stringify(id === `\0${STATS_MODULE}` ? created.stats : created.wordCounts)}`;
		}
	};
}
