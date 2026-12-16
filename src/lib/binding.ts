/**
 * Which book the site is drawn as, chosen at build time (PAMI_BINDING), so the
 * owner can compare the options side by side:
 *
 *   coptic | blanket | kagari   the cloth cover's outside on the home page,
 *                               sewn in three different ways (A, B, C)
 *   endpaper                    D: the inside of the front board, lined with a
 *                               green endpaper; cloth only round its edges, and
 *                               the board sewn on with a blanket stitch
 */
export type BindingPattern = 'coptic' | 'blanket' | 'kagari' | 'endpaper';

const PATTERNS: BindingPattern[] = ['coptic', 'blanket', 'kagari', 'endpaper'];
const fromEnv = (typeof process !== 'undefined' ? process.env.PAMI_BINDING : undefined) as BindingPattern | undefined;

export const bindingPattern: BindingPattern = fromEnv && PATTERNS.includes(fromEnv) ? fromEnv : 'blanket';
