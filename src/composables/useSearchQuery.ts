import { useRouteQuery } from '@vueuse/router';
import type { Ref } from 'vue';

/**
 * the current search, kept in the URL as `?q=` (empty on homepage)
 *
 * setting it navigates (with a new history entry); the router normalizes the value
 */
export function useSearchQuery(): Ref<string> {
	return useRouteQuery<string>('q', '', { mode: 'push' });
}
