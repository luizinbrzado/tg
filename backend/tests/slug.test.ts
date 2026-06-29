import { generateSlug } from '../src/services/slug';

describe('generateSlug', () => {
  it('gera um slug com 8 caracteres', () => {
    expect(generateSlug()).toHaveLength(8);
  });

  it('usa apenas caracteres do alfabeto sem ambiguidade (sem 0, O, 1, I, l)', () => {
    const slug = generateSlug();
    expect(slug).toMatch(/^[23456789abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ]+$/);
  });

  it('gera slugs diferentes em chamadas sucessivas (extremamente improvavel colidir)', () => {
    const slugs = new Set(Array.from({ length: 1000 }, () => generateSlug()));
    expect(slugs.size).toBe(1000);
  });
});
