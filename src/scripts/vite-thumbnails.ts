import fs from 'node:fs';
import path from 'node:path';
import type { Plugin } from 'vite-plus';

const ASSETS = path.resolve(import.meta.dirname, '../assets');
const DIRECTORY = path.join(ASSETS, 'images/thumbnails');
const MODULE = 'virtual:missing-thumbnails';

/**
 * makes thumbnails available as `/thumbnails/<video ID>.avif`
 *
 * importing them would need a list of thousands of URLs in the page, and Vite can't handle some characters in titles
 */
export function thumbnails(): Plugin {
	const files = new Map(
		fs
			.readdirSync(DIRECTORY)
			.map((name) => [/\[(?<id>[\w-]{11})\]\.avif$/.exec(name)?.groups?.id, path.join(DIRECTORY, name)] as const)
			.filter((entry): entry is [string, string] => entry[0] !== undefined)
	);

	return {
		name: 'thumbnails',
		configureServer({ middlewares }): void {
			middlewares.use('/thumbnails', (request, response, next) => {
				const file = files.get(path.basename(request.url ?? '', '.avif'));
				if (!file) {
					next();
					return;
				}
				response.setHeader('Content-Type', 'image/avif');
				fs.createReadStream(file).pipe(response);
			});
		},
		generateBundle(): void {
			for (const [id, file] of files) {
				this.emitFile({ type: 'asset', fileName: `thumbnails/${id}.avif`, source: fs.readFileSync(file) });
			}
		},
		resolveId: (id) => (id === MODULE ? `\0${MODULE}` : undefined),
		load(id): string | undefined {
			if (id !== `\0${MODULE}`) {
				return undefined;
			}
			const videos = JSON.parse(fs.readFileSync(path.join(ASSETS, 'videos.json'), 'utf8')) as { id: string }[];
			const missing = videos.map((video) => video.id).filter((video) => !files.has(video));
			return `export default ${JSON.stringify(missing)}`;
		}
	};
}
