import { SC_A } from './sc_a.js';
import { SC_B } from './sc_b.js';
export const DURATION = 89.33;
export const SCENES = [...SC_A, ...SC_B].sort((a, b) => a.start - b.start);
