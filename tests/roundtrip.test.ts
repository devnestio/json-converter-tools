/**
 * T1: JSON → YAML ラウンドトリップ
 * T2: JSON → TOML ラウンドトリップ
 */

import { describe, it, expect } from 'vitest';
import { jsonToYaml, yamlToJson, jsonToToml, tomlToJson } from '../src/js/convert.js';

// ----------------------------------------------------------------
// T1: JSON → YAML ラウンドトリップ
// ----------------------------------------------------------------
describe('T1: JSON → YAML ラウンドトリップ', () => {
  const cases = [
    { label: '基本オブジェクト',     input: '{"name":"Alice","age":30}' },
    { label: 'ネスト＋配列',         input: '{"nested":{"a":1,"b":[1,2,3]}}' },
    { label: 'Unicode（日本語）',    input: '{"unicode":"日本語テスト"}' },
    { label: 'float と null',        input: '{"float":3.14,"null_val":null}' },
    { label: '空オブジェクト',        input: '{}' },
  ];

  for (const { label, input } of cases) {
    it(label, () => {
      const yaml = jsonToYaml(input);
      const backJson = yamlToJson(yaml);
      expect(JSON.parse(backJson)).toEqual(JSON.parse(input));
    });
  }
});

// ----------------------------------------------------------------
// T2: JSON → TOML ラウンドトリップ
// ----------------------------------------------------------------
describe('T2: JSON → TOML ラウンドトリップ', () => {
  const cases = [
    { label: '基本オブジェクト',   input: '{"name":"Alice","age":30}' },
    { label: 'ネストオブジェクト', input: '{"nested":{"a":1}}' },
    { label: '配列',               input: '{"list":[1,2,3]}' },
  ];

  for (const { label, input } of cases) {
    it(label, () => {
      const toml = jsonToToml(input);
      const backJson = tomlToJson(toml);
      expect(JSON.parse(backJson)).toEqual(JSON.parse(input));
    });
  }
});
