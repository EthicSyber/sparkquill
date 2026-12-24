/** ESLint: mistakes only. Layout is Prettier's job. */
import js from '@eslint/js';
import globals from 'globals';

export default [
  { ignores: ['_site/', '.venv/', 'build/', 'dist/', 'academy/', 'scripts/', 'playwright-report/', 'test-results/', 'web/assets/vendor/'] },
  js.configs.recommended,
  {
    linterOptions: { reportUnusedDisableDirectives: 'error' },
    rules: {
      eqeqeq: 'error',
      'no-control-regex': 'off', // terminals and data files are full of control characters
      'no-alert': 'error',
      'no-console': 'error',
      'no-eval': 'error',
      'no-implied-eval': 'error',
      'no-new-func': 'error',
      'no-self-compare': 'error',
      'no-template-curly-in-string': 'error',
      'no-unused-vars': ['error', { argsIgnorePattern: '^_', caughtErrors: 'all', ignoreRestSiblings: true }],
      'no-use-before-define': ['error', { functions: false, classes: true, variables: false }],
      'no-var': 'error',
      'prefer-const': ['error', { destructuring: 'all' }],
    },
  },
  { files: ['web/assets/js/{pages,ui}/**/*.js'], languageOptions: { globals: globals.browser } },
  // core/ has no DOM: it runs in Node for the tests, so only what both have is allowed.
  { files: ['web/assets/js/core/**/*.js'], languageOptions: { globals: globals['shared-node-browser'] } },
  { files: ['web/assets/js/{runner/runner,ui/guard}.js'], languageOptions: { sourceType: 'script', globals: globals.browser } },
  { files: ['web/sw.js'], languageOptions: { sourceType: 'script', globals: globals.serviceworker } },
  { files: ['tests/**/*.mjs', '*.config.mjs'], languageOptions: { globals: globals.node }, rules: { 'no-console': 'off' } },
  // Functions given to page.evaluate() run in the page. Playwright's fixtures start with an empty pattern.
  { files: ['tests/browser/**/*.mjs'], languageOptions: { globals: { ...globals.node, ...globals.browser } }, rules: { 'no-empty-pattern': 'off' } },
];
