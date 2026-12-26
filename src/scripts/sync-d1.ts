/**
 * updates the search database (D1) with every new, changed and removed video
 *
 * uses the local database, `--remote` uses the real one and also updates the Vectorize index
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { normalizeText } from '../server/query.ts';
import { getPlatformProxy, unstable_readConfig } from 'wrangler';
import { EMBEDDING_MODEL, shortenEmbedding, splitSegments, vectorID } from '../server/embedding.ts';

interface Video {
	id: string;
	title: string;
	duration: string;
	upload_date: string;
	stream_title: string | null;
	stream_date: string | null;
}

interface Bindings {
	AI: Ai;
	DB: D1Database;
	VECTORS: Vectorize;
}

const ROOT = path.resolve(import.meta.dirname, '../..');
const ASSETS = path.join(ROOT, 'src/assets');
const SERVER = path.join(ROOT, 'src/server');
const VIDEOS_PER_BATCH = 10;
const VIDEOS_PER_EMBEDDING_BATCH = 40;
/** changing this re-embeds everything, do so after changing anything in `embedding.ts` or the metadata of vectors */
const EMBEDDING_VERSION = 2;
const TEXTS_PER_REQUEST = 64;
const SIMULTANEOUS_REQUESTS = 12;
/** the most Vectorize accepts at once */
const MAX_VECTORS = 1000;
const MAX_TRIES = 6;

const isRemote = process.argv.includes('--remote');

/** the server's config, changed to use the real database */
function writeRemoteConfig(): string {
	const { account_id, ai, compatibility_date, d1_databases, name, vectorize } = unstable_readConfig({
		config: path.join(SERVER, 'wrangler.toml')
	});
	const directory = fs.mkdtempSync(path.join(os.tmpdir(), 'sync-d1-'));
	const config = path.join(directory, 'wrangler.json');
	const databases = d1_databases.map(({ binding, database_id, database_name }) => ({
		binding,
		database_id,
		database_name,
		remote: true
	}));
	fs.writeFileSync(
		config,
		JSON.stringify({ name, account_id, ai, compatibility_date, d1_databases: databases, vectorize })
	);
	return config;
}

async function retry<T>(action: () => Promise<T>): Promise<T> {
	for (let attempt = 1; ; attempt++) {
		try {
			return await action();
		} catch (error) {
			if (attempt === MAX_TRIES) {
				throw error;
			}
			await new Promise((resolve) => {
				setTimeout(resolve, 500 * 2 ** attempt);
			});
		}
	}
}

const chunk = <T>(items: T[], size: number): T[][] =>
	Array.from({ length: Math.ceil(items.length / size) }, (_, index) => items.slice(index * size, (index + 1) * size));

const toSeconds = (duration: string): number =>
	duration.split(':').reduce((total, part) => total * 60 + Number.parseInt(part, 10), 0);

/** the subtitles as `\n<second>\t<text>` per line */
function readTranscript(filename: string): string {
	return fs
		.readFileSync(path.join(ASSETS, 'subtitles', filename), 'utf8')
		.replace(/\r\n?/g, '\n')
		.split(/\n\s*\n/)
		.map((block) => {
			const cue = /(?<h>\d+):(?<m>\d+):(?<s>\d+)[,.]\d+ *-->.*\n(?<text>[^]+)/.exec(block)?.groups;
			return cue
				? `\n${toSeconds(`${cue.h}:${cue.m}:${cue.s}`)}\t${(cue.text ?? '').trim().replace(/\s+/g, ' ')}`
				: '';
		})
		.join('');
}

const { env, dispose } = await getPlatformProxy<Bindings>({
	configPath: isRemote ? writeRemoteConfig() : path.join(SERVER, 'wrangler.toml'),
	persist: isRemote ? false : { path: path.join(SERVER, '.wrangler/state/v3') },
	// embeddings are only needed for the real index, so the local database can be filled without an account
	remoteBindings: isRemote
});

// batches either fully succeed or change nothing, so they can be repeated
const runBatch = async (statements: D1PreparedStatement[]): Promise<D1Result[]> =>
	retry(async () => env.DB.batch(statements));

async function embed(texts: string[]): Promise<number[][]> {
	const requests = chunk(texts, TEXTS_PER_REQUEST);
	const embeddings: number[][][] = [];
	let next = 0;
	await Promise.all(
		Array.from({ length: SIMULTANEOUS_REQUESTS }, async () => {
			while (next < requests.length) {
				const index = next++;
				embeddings[index] = await retry(async () => {
					const { data = [] } = await env.AI.run(EMBEDDING_MODEL, { documents: requests[index]! });
					if (data.length !== requests[index]!.length) {
						throw new Error(`Got ${data.length} embeddings for ${requests[index]!.length} texts`);
					}
					return data.map(shortenEmbedding);
				});
			}
		})
	);
	return embeddings.flat();
}

const parseStarts = (starts: string | null): number[] => JSON.parse(starts ?? '[]') as number[];

/** updates the Vectorize index, which lags behind by up to a few minutes */
async function syncVectors(): Promise<void> {
	const { results: outdated } = await env.DB.prepare(
		`SELECT v.id, v.hash || ? AS hash, e.starts FROM videos v LEFT JOIN embedded e ON e.id = v.id
		 WHERE e.hash IS NOT v.hash || ?`
	)
		.bind(`-${EMBEDDING_VERSION}`, `-${EMBEDDING_VERSION}`)
		.all<{ id: string; hash: string; starts: string | null }>();
	const { results: removed } = await env.DB.prepare(
		'SELECT id, starts FROM embedded WHERE id NOT IN (SELECT id FROM videos)'
	).all<{ id: string; starts: string }>();

	console.log(`${outdated.length} videos to embed, ${removed.length} to remove`);

	const deleteVectors = async (ids: string[]): Promise<void> => {
		for (const part of chunk(ids, MAX_VECTORS)) {
			await retry(async () => env.VECTORS.deleteByIds(part));
		}
	};

	for (const { id, starts } of removed) {
		await deleteVectors(parseStarts(starts).map((start) => vectorID(id, start)));
		await runBatch([env.DB.prepare('DELETE FROM embedded WHERE id = ?').bind(id)]);
	}

	let done = 0;
	for (const videos of chunk(outdated, VIDEOS_PER_EMBEDDING_BATCH)) {
		const { results: rows } = await retry(async () =>
			env.DB.prepare(
				`SELECT id, date, coalesce(stream_title, stream_date) IS NOT NULL AS stream, transcript
				 FROM videos WHERE id IN (SELECT value FROM json_each(?))`
			)
				.bind(JSON.stringify(videos.map(({ id }) => id)))
				.all<{ id: string; date: string; stream: number; transcript: string }>()
		);
		const segments = rows.flatMap(({ id, date, stream, transcript }) =>
			splitSegments(transcript).map(({ start, text }) => ({
				start,
				text,
				id,
				metadata: { video: id, year: Number(date.slice(0, 4)), stream: stream === 1 }
			}))
		);
		const embeddings = await embed(segments.map(({ text }) => text));
		const vectors = segments.map(({ id, metadata, start }, index) => ({
			id: vectorID(id, start),
			metadata,
			values: embeddings[index]!
		}));
		for (const part of chunk(vectors, MAX_VECTORS)) {
			await retry(async () => env.VECTORS.upsert(part));
		}

		const current = new Set(vectors.map(({ id }) => id));
		await deleteVectors(
			videos
				.flatMap(({ id, starts }) => parseStarts(starts).map((start) => vectorID(id, start)))
				.filter((id) => !current.has(id))
		);
		await runBatch(
			videos.map(({ hash, id }) =>
				env.DB.prepare('INSERT OR REPLACE INTO embedded (id, hash, starts) VALUES (?, ?, ?)').bind(
					id,
					hash,
					JSON.stringify(segments.filter((segment) => segment.id === id).map(({ start }) => start))
				)
			)
		);
		done += videos.length;
		console.log(`${done}/${outdated.length}`);
	}
}

try {
	const schema = fs.readFileSync(path.join(SERVER, 'schema.sql'), 'utf8').replace(/^\s*--.*$/gm, '');
	await runBatch(
		schema
			.split(';')
			.filter((sql) => sql.trim())
			.map((sql) => env.DB.prepare(sql))
	);

	const { results: rows } = await env.DB.prepare('SELECT id, hash FROM videos').all<{ id: string; hash: string }>();
	const existing = new Map(rows.map(({ id, hash }) => [id, hash]));

	const filenames = new Map(
		fs
			.readdirSync(path.join(ASSETS, 'subtitles'))
			.map((name) => [/\[(?<id>[\w-]{11})\]\.en\.srt$/.exec(name)?.groups?.id, name])
	);
	const videos = JSON.parse(fs.readFileSync(path.join(ASSETS, 'videos.json'), 'utf8')) as Video[];

	const removeTranscript = env.DB.prepare(
		'DELETE FROM transcripts WHERE rowid = (SELECT rowid FROM videos WHERE id = ?)'
	);
	const changes: D1PreparedStatement[][] = [];
	for (const video of videos) {
		const filename = filenames.get(video.id);
		if (!filename) {
			console.warn(`No subtitles for ${video.id} (${video.title})`);
			continue;
		}
		const transcript = readTranscript(filename);
		const values = [
			video.title,
			toSeconds(video.duration),
			video.upload_date,
			video.stream_title,
			video.stream_date,
			video.stream_date ?? video.upload_date,
			filename
		];
		const hash = createHash('sha256')
			.update(JSON.stringify([values, transcript]))
			.digest('hex');

		if (existing.get(video.id) !== hash) {
			const text = normalizeText(transcript.replace(/\n\d+\t/g, ' '));
			changes.push([
				removeTranscript.bind(video.id),
				env.DB.prepare(
					`INSERT INTO videos (id, title, duration, upload_date, stream_title, stream_date, date, subtitle_filename, hash, transcript)
					 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
					 ON CONFLICT (id) DO UPDATE SET
						title = excluded.title, duration = excluded.duration, upload_date = excluded.upload_date,
						stream_title = excluded.stream_title, stream_date = excluded.stream_date, date = excluded.date,
						subtitle_filename = excluded.subtitle_filename, hash = excluded.hash, transcript = excluded.transcript`
				).bind(video.id, ...values, hash, transcript),
				env.DB.prepare('INSERT INTO transcripts (rowid, text) SELECT rowid, ? FROM videos WHERE id = ?').bind(
					text,
					video.id
				)
			]);
		}
		existing.delete(video.id);
	}
	const updated = changes.length;

	for (const id of existing.keys()) {
		changes.push([removeTranscript.bind(id), env.DB.prepare('DELETE FROM videos WHERE id = ?').bind(id)]);
	}

	console.log(`${updated} videos to add or update, ${existing.size} to remove`);
	let done = 0;
	for (const part of chunk(changes, VIDEOS_PER_BATCH)) {
		await runBatch(part.flat());
		done += part.length;
		console.log(`${done}/${changes.length}`);
	}

	if (isRemote) {
		await syncVectors();
	}
} finally {
	await dispose();
}
