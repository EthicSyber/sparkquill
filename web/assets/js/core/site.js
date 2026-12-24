/**
 * What makes this site its own. `sparkquill init` writes a new site's answers here; everything else is shared.
 * The build reads SITE_NAME from this file for the Academy's pages, so keep each value a plain string on its line.
 */

/** The name in page titles, notes and the terminal. */
export const SITE_NAME = 'SparkQuill';

/** The GitHub repository that "Report a problem with this question" opens an issue in, as owner/name. Empty: no such link. */
export const REPOSITORY = 'EthicSyber/sparkquill';

/**
 * In front of every key in the browser's storage. Sites on one address (all of a person's GitHub Pages) share that storage,
 * so each needs its own. Changing it hides everybody's progress. ui/guard.js repeats it.
 */
export const NAMESPACE = 'sparkquill:v1:';
