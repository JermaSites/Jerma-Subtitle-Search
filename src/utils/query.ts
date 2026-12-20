/** characters that can't be typed into the search bar */
export const ILLEGAL_INPUTS = /[^A-Za-z0-9* ]/g;

/**
 * puts a search query into its canonical form: no leading/trailing wildcards or spaces, single spaces, and wildcards
 * absorbing the spaces around them (`foo * bar` searches the same as `foo*bar`)
 */
export function normalizeQuery(value: string): string {
	return value
		.trim()
		.replace(/^[* ]+|[* ]+$/g, '')
		.replace(/\s+/g, ' ')
		.replace(/[* ]*\*[* ]*/g, '*');
}
