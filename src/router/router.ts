import Search from '@/views/Search.vue';
import { nextTick } from 'vue';
import { normalizeQuery } from '@/utils/query.ts';
import { navigation } from '@/utils/navigation.ts';
import { createRouter, createWebHistory } from 'vue-router';
import type { LocationQuery, RouteLocationRaw } from 'vue-router';

/**
 * reads the query out of the links the site used before, e.g. `/?/foo-bar*baz` (parsed by the router as a query key
 * named `/foo-bar*baz`). these can't be handled by `_redirects`, which doesn't match on query strings
 *
 * @returns `undefined` when the URL isn't an old link
 */
function legacyQuery(query: LocationQuery): string | undefined {
	const key = Object.keys(query).find((name) => name.startsWith('/'));
	if (key === undefined) {
		return undefined;
	}
	const path = key
		.split(/[?#]/, 1)[0]!
		.replace(/\/{2,}/g, '/')
		.replace(/^\/|\/$/g, '');
	// only `/:query` was a valid route, anything deeper went to the index page
	return path.includes('/') ? '' : normalizeQuery(path.replace(/-/g, ' '));
}

const router = createRouter({
	history: createWebHistory(),
	routes: [
		{
			name: 'Search',
			path: '/',
			component: Search
		},
		{
			path: '/:pathMatch(.*)*',
			redirect: (to): RouteLocationRaw => ({ path: '/', query: to.query })
		}
	]
});

router.beforeEach((to) => {
	const legacy = legacyQuery(to.query);
	if (legacy !== undefined) {
		return { path: '/', query: legacy ? { q: legacy } : {}, replace: true };
	}

	const raw = to.query.q;
	if (raw === undefined) {
		return undefined;
	}

	const q = typeof raw === 'string' ? normalizeQuery(raw) : '';
	if (q === raw) {
		return undefined;
	}
	return { ...to, query: { ...to.query, q: q || undefined }, replace: true };
});

// `useSearch` does this, the results have to be there first
history.scrollRestoration = 'manual';
router.options.history.listen(() => {
	navigation.isTraversal = true;
});
router.afterEach(() => {
	// after components have reacted to the change
	void nextTick(() => {
		navigation.isTraversal = false;
	});
});

export default router;
