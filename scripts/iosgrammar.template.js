/**
 * The Cisco IOS configuration commands a lab's running configuration knows.
 *
 * Written by scripts/make_fixtures.py from src/sparkquill/iosconf.py and
 * scripts/iosgrammar.template.js. Do not edit the built file: change those two.
 */

/** Section kind -> the commands it takes, in the order `show running-config` prints them. */
export const GRAMMAR = Object.freeze(/*GRAMMAR*/);

/** Settings IOS leaves out of `show running-config` because they are the default. */
export const DEFAULTS = Object.freeze(/*DEFAULTS*/);

/** Two settings of which only one can hold. */
export const INSTEAD = Object.freeze(/*INSTEAD*/);

/** Interface names, in the order IOS lists them. */
export const INTERFACES = Object.freeze(/*INTERFACES*/);

/** Interfaces a player can create. */
export const LOGICAL = Object.freeze(/*LOGICAL*/);
