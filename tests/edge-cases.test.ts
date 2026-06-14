/**
 * T5: エッジケース群
 */

import { describe, it, expect } from 'vitest';
import { jsonToYaml, yamlToJson, jsonToToml } from '../src/js/convert.js';

describe('T5: エッジケース群', () => {
  it('空オブジェクト {} をエラーなくYAML変換できる', () => {
    expect(() => jsonToYaml('{}')).not.toThrow();
    const yaml = jsonToYaml('{}');
    const back = yamlToJson(yaml);
    expect(JSON.parse(back)).toEqual({});
  });

  it('空オブジェクト {} をエラーなくTOML変換できる', () => {
    expect(() => jsonToToml('{}')).not.toThrow();
  });

  it('10階層ネストをYAML変換できる', () => {
    const deep = JSON.stringify({ a: { b: { c: { d: { e: { f: { g: { h: { i: { j: 1 } } } } } } } } } });
    expect(() => jsonToYaml(deep)).not.toThrow();
    const yaml = jsonToYaml(deep);
    const back = yamlToJson(yaml);
    expect(JSON.parse(back)).toEqual(JSON.parse(deep));
  });

  it('10階層ネストをTOML変換できる', () => {
    const deep = JSON.stringify({ a: { b: { c: { d: { e: { f: { g: { h: { i: { j: 1 } } } } } } } } } });
    expect(() => jsonToToml(deep)).not.toThrow();
  });

  it('Unicode と改行を含む文字列をYAML変換できる', () => {
    const input = '{"key":"日本語\\n改行"}';
    const yaml = jsonToYaml(input);
    const back = yamlToJson(yaml);
    expect(JSON.parse(back)).toEqual(JSON.parse(input));
  });

  it('{"n":null} のYAML変換は成功する', () => {
    expect(() => jsonToYaml('{"n":null}')).not.toThrow();
    const yaml = jsonToYaml('{"n":null}');
    const back = yamlToJson(yaml);
    expect(JSON.parse(back)).toEqual({ n: null });
  });

  it('{"n":null} のTOML変換は TOMLはnull を含むエラーをスローする', () => {
    expect(() => jsonToToml('{"n":null}')).toThrow(/TOML.*null/);
  });

  it('浮動小数点 1.23456789e10 を正しく保持する（YAML経由）', () => {
    const input = '{"f":1.23456789e10}';
    const yaml = jsonToYaml(input);
    const back = yamlToJson(yaml);
    expect(JSON.parse(back).f).toBeCloseTo(1.23456789e10, 0);
  });
});
