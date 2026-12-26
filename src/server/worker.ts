import { logSearch } from './log.ts';
import { handleSearch } from './search.ts';
import { env, waitUntil } from 'cloudflare:workers';
import { handleVectorSearch } from './vector-search.ts';
import { checkRequest, errorResponse, isWithinLimit } from './request.ts';

export default {
	async fetch(request: Request): Promise<Response> {
		if (request.method !== 'GET') {
			return new Response(null, { status: 405, headers: { Allow: 'GET' } });
		}
		const { pathname, searchParams: params } = new URL(request.url);
		const isVectorSearch = pathname === '/vector';
		if (!isVectorSearch && pathname !== '/search') {
			return new Response('daxMug', { status: 404 });
		}

		try {
			const rejection = await checkRequest(request, params.get('q') ?? '');
			if (rejection) {
				return rejection;
			}

			const cacheKey = `${request.url}&version=${env.VERSION.id}`;
			const cache = await caches.open('searches');
			const cached = await cache.match(cacheKey);
			if (!cached && isVectorSearch && !(await isWithinLimit(env.VECTOR_RATE_LIMIT, request))) {
				return errorResponse('Too many searches by description, try again in a minute', 429);
			}
			const start = Date.now();
			const response = cached ?? (await (isVectorSearch ? handleVectorSearch(params) : handleSearch(params)));
			if (response.ok) {
				if (!cached) {
					waitUntil(cache.put(cacheKey, response.clone()));
				}
				const duration = cached ? null : Date.now() - start;
				waitUntil(logSearch(isVectorSearch ? 'vector' : 'words', params, response, duration));
			}
			return response;
		} catch (error) {
			console.error('Search failed:', error);
			return errorResponse('Search failed, try again later', 503);
		}
	}
} satisfies ExportedHandler<Env>;
