/**
 * JSON変換ツール — 変換ロジック
 * テスト対象の純関数群。DOM依存なし。
 * ブラウザ側HTMLはesm.sh CDN経由で同等ロジックをインライン実装する。
 */

import jsYaml from 'js-yaml';
import * as TOML from 'smol-toml';
import Ajv from 'ajv';

// ----------------------------------------------------------------
// JSON → YAML
// ----------------------------------------------------------------

/**
 * JSON文字列をYAML文字列に変換する。
 * @throws {Error} JSONパース失敗 or YAML変換失敗時にユーザー向けメッセージをスロー
 */
export function jsonToYaml(jsonStr: string): string {
  let obj: unknown;
  try {
    obj = JSON.parse(jsonStr);
  } catch {
    throw new Error('入力が有効なJSONではありません。構文を確認してください。');
  }
  try {
    return jsYaml.dump(obj, { lineWidth: -1 });
  } catch {
    throw new Error('YAML変換中にエラーが発生しました。');
  }
}

// ----------------------------------------------------------------
// YAML → JSON
// ----------------------------------------------------------------

/**
 * YAML文字列をJSON文字列（pretty print）に変換する。
 * @throws {Error} YAMLパース失敗時にユーザー向けメッセージをスロー
 */
export function yamlToJson(yamlStr: string): string {
  let obj: unknown;
  try {
    obj = jsYaml.load(yamlStr);
  } catch {
    throw new Error('YAMLの解析に失敗しました。インデントや構文を確認してください。');
  }
  return JSON.stringify(obj, null, 2);
}

// ----------------------------------------------------------------
// JSON → TOML
// ----------------------------------------------------------------

/**
 * TOMLが対応しない型（null/undefined）を再帰チェックする。
 */
function checkTomlCompatibility(obj: unknown, path = ''): void {
  if (obj === null || obj === undefined) {
    const loc = path || 'root';
    throw new Error(`TOMLはnull/undefined値をサポートしていません（パス: ${loc}）`);
  }
  if (Array.isArray(obj)) {
    (obj as unknown[]).forEach((item, i) =>
      checkTomlCompatibility(item, `${path}[${i}]`)
    );
  } else if (typeof obj === 'object') {
    for (const [key, val] of Object.entries(obj as Record<string, unknown>)) {
      checkTomlCompatibility(val, path ? `${path}.${key}` : key);
    }
  }
}

/**
 * JSON文字列をTOML文字列に変換する。
 * TOML非対応型（null等）を含む場合は適切なエラーをスロー。
 */
export function jsonToToml(jsonStr: string): string {
  let obj: unknown;
  try {
    obj = JSON.parse(jsonStr);
  } catch {
    throw new Error('入力が有効なJSONではありません。構文を確認してください。');
  }
  // nullチェック（TOMLはnullを持たない）
  checkTomlCompatibility(obj);
  try {
    return TOML.stringify(obj as Record<string, unknown>);
  } catch (e) {
    const msg = e instanceof Error ? e.message : 'TOMLに変換できない値が含まれています';
    throw new Error(`TOML変換エラー: ${msg}`);
  }
}

// ----------------------------------------------------------------
// TOML → JSON
// ----------------------------------------------------------------

/**
 * TOML文字列をJSON文字列（pretty print）に変換する。
 */
export function tomlToJson(tomlStr: string): string {
  let obj: unknown;
  try {
    obj = TOML.parse(tomlStr);
  } catch {
    throw new Error('TOMLの解析に失敗しました。構文を確認してください。');
  }
  return JSON.stringify(obj, null, 2);
}

// ----------------------------------------------------------------
// JSON Schema 検証
// ----------------------------------------------------------------

/**
 * JSON文字列をJSONスキーマで検証する。
 * @returns { valid: boolean, errors: string[] }
 */
export function validateJsonSchema(
  jsonStr: string,
  schemaStr: string
): { valid: boolean; errors: string[] } {
  let data: unknown;
  let schema: object;

  try {
    data = JSON.parse(jsonStr);
  } catch {
    throw new Error('JSONの解析に失敗しました。');
  }
  try {
    schema = JSON.parse(schemaStr) as object;
  } catch {
    throw new Error('JSON Schemaの解析に失敗しました。');
  }

  const ajv = new Ajv();
  const validate = ajv.compile(schema);
  const valid = validate(data) as boolean;

  if (!valid) {
    const errors = (validate.errors ?? []).map((err) =>
      `${err.instancePath || '(root)'} ${err.message ?? ''}`.trim()
    );
    return { valid: false, errors };
  }

  return { valid: true, errors: [] };
}
