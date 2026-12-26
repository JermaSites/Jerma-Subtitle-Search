import { env } from 'cloudflare:workers';
import type { SearchResponse } from '@/types/search.d.ts';

const MAX_QUERY_LENGTH = 200;

/** the number of results, so that they can be logged without having to read the response */
export const TOTAL_HEADER = 'Search-Total';

const CORS = { 'Access-Control-Allow-Origin': '*' };

export const errorResponse = (message: string, status: number): Response =>
	Response.json({ message }, { status, headers: { ...CORS, 'Cache-Control': 'no-store' } });

export const searchResponse = (data: SearchResponse): Response =>
	Response.json(data, {
		headers: {
			...CORS,
			'Cache-Control': 'public, max-age=300, s-maxage=3600',
			[TOTAL_HEADER]: data.total.toString()
		}
	});

export async function isWithinLimit(limiter: RateLimit, request: Request): Promise<boolean> {
	const { success } = await limiter.limit({ key: request.headers.get('CF-Connecting-IP') ?? 'local' });
	return success;
}

export async function checkRequest(request: Request, query: string): Promise<Response | null> {
	if (!query.trim()) {
		return errorResponse('Enter something to search for', 400);
	}
	if (query.length > MAX_QUERY_LENGTH) {
		return errorResponse('That search is too long', 400);
	}
	return (await isWithinLimit(env.SEARCH_RATE_LIMIT, request))
		? null
		: errorResponse('Too many searches, try again in a minute', 429);
}
