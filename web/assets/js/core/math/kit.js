/** Import this for its effect on a page that shows questions; see core/mathkit.js. */
import { provideMathKit } from '../mathkit.js';
import { answerProblem, bestCheck } from './answer.js';
import { graphProblem } from './graph.js';
import { parseShown, toTex } from './syntax.js';
import { mathProblem, parseTex, plainText } from './tex.js';

provideMathKit(Object.freeze({ answerProblem, bestCheck, graphProblem, mathProblem, parse: parseShown, parseTex, plainText, toTex }));
