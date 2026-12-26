import { env } from 'cloudflare:workers';
import { TOTAL_HEADER } from './request.ts';
import type { SearchMode } from '@/types/search.d.ts';

/** @param duration - in milliseconds, `null` if the response was cached */
export async function logSearch(
	mode: SearchMode,
	params: URLSearchParams,
	response: Response,
	duration: number | null
): Promise<void> {
	const { offset, q: query, video, ...filters } = Object.fromEntries(params);
	// loading more results isn't another search
	if (video || (offset && offset !== '0')) {
		return;
	}
	if (filters.sort === 'relevance') {
		delete filters.sort;
	}

	try {
		await env.DB.prepare('INSERT INTO searches (mode, query, filters, videos, duration) VALUES (?, ?, ?, ?, ?)')
			.bind(mode, query, JSON.stringify(filters), Number(response.headers.get(TOTAL_HEADER)), duration)
			.run();
	} catch (error) {
		console.error('Logging a search failed:', error);
	}
}
