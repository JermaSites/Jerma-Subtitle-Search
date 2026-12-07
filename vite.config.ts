import oxfmtConfig from '@bergbok/oxfmt-config';
import { defineConfig } from 'vite-plus';

// https://vite.dev/config
export default defineConfig({
	appType: 'spa',
	build: {
		rolldownOptions: {
			output: {
				// Removes hashes from filenames:
				// assetFileNames: 'assets/[name][extname]',
				// chunkFileNames: '[name].js',
				// entryFileNames: '[name].js'
			}
		}
	},
	css: {
		preprocessorOptions: {
			scss: {
				api: 'modern-compiler',
				silenceDeprecations: ['legacy-js-api']
			}
		}
	},
	esbuild: {
		// Enables JSX:
		// jsx: 'transform',
		// jsxFactory: 'm',
		// jsxFragment: ''['',
	},
	// https://oxc.rs/docs/guide/usage/formatter/config-file-reference.html
	fmt: {
		...oxfmtConfig,
		ignorePatterns: [
			'/LICENSE.md',
			'/public/',
			'/src/assets/',
			'/src/scripts/get_subtitles/*.txt',
			'/src/styles/_variables.scss'
		]
	},
	// https://oxc.rs/docs/guide/usage/linter/config-file-reference.html
	lint: {
		categories: {
			correctness: 'warn',
			perf: 'warn',
			restriction: 'warn',
			style: 'warn',
			suspicious: 'warn'
		},
		env: {
			browser: true
		},
		ignorePatterns: ['**/*.js', '**/*.jsx', '**/*.mjs', '/public/', '/src/assets/'],
		jsPlugins: [
			{ name: 'perfectionist', specifier: 'eslint-plugin-perfectionist' },
			{ name: 'vite-plus', specifier: 'vite-plus/oxlint-plugin' }
		],
		options: {
			typeAware: true,
			typeCheck: true
		},
		overrides: [
			{
				files: ['*.config.ts'],
				rules: {
					'import/no-nodejs-modules': 'off',
					'unicorn/import-style': 'off'
				}
			}
		],
		plugins: ['eslint', 'oxc', 'import', 'jsdoc', 'promise', 'typescript', 'unicorn'],
		rules: {
			'eslint/capitalized-comments': 'off',
			'eslint/func-style': 'off',
			'eslint/id-length': 'off',
			'eslint/max-params': 'off',
			'eslint/max-statements': 'off',
			'eslint/no-console': 'off',
			'eslint/no-continue': 'off',
			'eslint/no-duplicate-imports': ['warn', { allowSeparateTypeImports: true }],
			'eslint/no-magic-numbers': 'off',
			'eslint/no-plusplus': 'off',
			'eslint/no-ternary': 'off',
			'eslint/no-undefined': 'off',
			'eslint/no-void': 'off',
			'eslint/one-var': 'off',
			'eslint/sort-imports': ['warn', { ignoreCase: true, ignoreDeclarationSort: true }],
			'eslint/sort-keys': 'off',
			'import/exports-last': 'off',
			'import/group-exports': 'off',
			'import/no-default-export': 'off',
			'import/no-named-export': 'off',
			'import/no-unassigned-import': 'off',
			'import/prefer-default-export': 'off',
			'import/unambiguous': 'off',
			'oxc/no-async-await': 'off',
			'oxc/no-optional-chaining': 'off',
			'oxc/no-rest-spread-properties': 'off',
			'perfectionist/sort-imports': [
				'error',
				{
					type: 'line-length',
					order: 'asc',
					fallbackSort: { type: 'alphabetical' },
					groups: [
						'side-effect-import',
						['default-import', 'wildcard-import'],
						'named-import',
						'type-import'
					],
					newlinesBetween: 0
				}
			],
			'typescript/no-non-null-assertion': 'off',
			'typescript/no-unsafe-type-assertion': 'off',
			'unicorn/filename-case': 'off',
			'unicorn/no-null': 'off',
			'unicorn/number-literal-case': 'off',
			'unicorn/prefer-global-this': 'off',
			'unicorn/prefer-node-protocol': 'off',
			'vite-plus/prefer-vite-plus-imports': 'error'
		}
	},
	staged: {
		'*': 'vp fmt --no-error-on-unmatched-pattern',
		'*.{js,ts,vue}': 'vp lint --no-error-on-unmatched-pattern'
	}
});
