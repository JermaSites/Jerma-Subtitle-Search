import { createGlobalState, useColorMode, useLocalStorage } from '@vueuse/core';

export const THEMES = ['light', 'dark-blue', 'dark'] as const;

export const MAX_RENDER_AMOUNT = 1500;
export const MAX_WILDCARD_MATCH_LENGTH_LIMIT = 500;

const isMobile = (): boolean => window.innerWidth <= 768;

export const defaultRenderAmount = (): number => (isMobile() ? 100 : 200);
export const defaultWildcardMatchLengthLimit = (): number => (isMobile() ? 50 : 100);

export const useSettings = createGlobalState(() => {
	const onePlayerLimit = useLocalStorage('one-player-limit', true);
	const renderAmount = useLocalStorage('render-amount', defaultRenderAmount());
	const useWordBoundaries = useLocalStorage('use-word-boundaries', false);
	const wildcardMatchLengthLimit = useLocalStorage('wildcard-match-length-limit', defaultWildcardMatchLengthLimit());
	const theme = useColorMode<(typeof THEMES)[number]>({
		attribute: 'data-theme',
		disableTransition: false,
		initialValue: 'dark-blue',
		modes: { 'dark-blue': 'dark-blue' },
		storageKey: 'color-theme'
	});

	if (renderAmount.value > MAX_RENDER_AMOUNT) {
		renderAmount.value = MAX_RENDER_AMOUNT;
	}

	if (wildcardMatchLengthLimit.value > MAX_WILDCARD_MATCH_LENGTH_LIMIT) {
		wildcardMatchLengthLimit.value = MAX_WILDCARD_MATCH_LENGTH_LIMIT;
	}

	return { onePlayerLimit, renderAmount, theme, useWordBoundaries, wildcardMatchLengthLimit };
});
