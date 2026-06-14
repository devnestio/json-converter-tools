/**
 * T3: JSON Schema 検証・合格ケース
 * T4: JSON Schema 検証・不合格ケース
 */

import { describe, it, expect } from 'vitest';
import { validateJsonSchema } from '../src/js/convert.js';

const schema = JSON.stringify({
  type: 'object',
  properties: {
    name: { type: 'string' },
    age:  { type: 'integer' },
  },
  required: ['name', 'age'],
});

describe('T3: JSON Schema 検証・合格ケース', () => {
  it('有効なJSONは valid === true を返す', () => {
    const result = validateJsonSchema('{"name":"Alice","age":30}', schema);
    expect(result.valid).toBe(true);
    expect(result.errors).toHaveLength(0);
  });
});

describe('T4: JSON Schema 検証・不合格ケース', () => {
  it('age が string の場合 valid === false でエラーに "must be integer" を含む', () => {
    const result = validateJsonSchema('{"name":"Alice","age":"thirty"}', schema);
    expect(result.valid).toBe(false);
    expect(result.errors.some((e) => e.includes('must be integer'))).toBe(true);
  });

  it('required フィールド欠落時は valid === false', () => {
    const result = validateJsonSchema('{"name":"Alice"}', schema);
    expect(result.valid).toBe(false);
    expect(result.errors.length).toBeGreaterThan(0);
  });
});
