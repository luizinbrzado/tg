import { customAlphabet } from 'nanoid';

// Alfabeto sem caracteres ambiguos (0/O, 1/I/l) para reduzir erro de digitacao manual do slug.
const ALPHABET = '23456789abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ';
const SLUG_LENGTH = 8;

const generate = customAlphabet(ALPHABET, SLUG_LENGTH);

export function generateSlug(): string {
  return generate();
}
