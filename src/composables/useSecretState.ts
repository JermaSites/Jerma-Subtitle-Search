import { shallowRef } from 'vue';
import { createGlobalState, useFavicon } from '@vueuse/core';

export const DEFAULT_FAVICON = '/favicon.avif';
export const DEFAULT_LOGO_LINK = 'https://www.twitch.tv/jerma985';

/**
 * page-wide state that easter eggs change temporarily
 *
 * kept global so it can be reset after the component that changed it goes out of scope
 */
export const useSecretState = createGlobalState(() => {
	const favicon = useFavicon(DEFAULT_FAVICON);
	const logoLink = shallowRef(DEFAULT_LOGO_LINK);
	/** replaces the page title while set */
	const title = shallowRef<string | null>(null);

	return { favicon, logoLink, title };
});
