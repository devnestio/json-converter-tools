/**
 * T6: 構文エラー表示
 * T7: クライアントサイド確認（静的解析）
 */

import { describe, it, expect } from 'vitest';
import { readFileSync, readdirSync } from 'fs';
import { join, dirname } from 'path';
import { fileURLToPath } from 'url';
import { jsonToYaml, jsonToToml, yamlToJson, tomlToJson } from '../src/js/convert.js';

const __dirname = dirname(fileURLToPath(import.meta.url));
const ROOT = join(__dirname, '..');

// ----------------------------------------------------------------
// T6: 構文エラー表示
// ----------------------------------------------------------------
describe('T6: 構文エラー表示', () => {
  it('{invalid json → ユーザー向けメッセージをスローする', () => {
    expect(() => jsonToYaml('{invalid json')).toThrow('入力が有効なJSONではありません');
  });

  it('不正なYAML → ユーザー向けメッセージをスローする', () => {
    expect(() => yamlToJson('invalid: yaml: [')).toThrow('YAMLの解析に失敗しました');
  });

  it('不正なTOML → ユーザー向けメッセージをスローする', () => {
    expect(() => tomlToJson('invalid = [')).toThrow('TOMLの解析に失敗しました');
  });

  it('不正なJSONのTOML変換 → ユーザー向けメッセージをスローする', () => {
    expect(() => jsonToToml('{invalid json')).toThrow('入力が有効なJSONではありません');
  });

  it('エラーメッセージにスタックトレースが含まれない', () => {
    try {
      jsonToYaml('{invalid');
    } catch (e) {
      const msg = e instanceof Error ? e.message : String(e);
      // スタックトレースのパターン（"at Function.xxx"）が含まれないこと
      expect(msg).not.toMatch(/^\s+at\s+\w/m);
      // ライブラリ内部エラー文字列が含まれないこと
      expect(msg).not.toMatch(/SyntaxError:/);
      expect(msg).not.toMatch(/JSON\.parse/);
      // メッセージが短いこと（200文字未満）
      expect(msg.length).toBeLessThan(200);
    }
  });
});

// ----------------------------------------------------------------
// T7: クライアントサイド確認（静的解析）
// ----------------------------------------------------------------
function collectHtmlFiles(dir: string): string[] {
  const results: string[] = [];
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const full = join(dir, entry.name);
    if (entry.isDirectory()) results.push(...collectHtmlFiles(full));
    else if (entry.name.endsWith('.html')) results.push(full);
  }
  return results;
}

describe('T7: クライアントサイド確認', () => {
  const srcDir = join(ROOT, 'src');
  const htmlFiles = collectHtmlFiles(srcDir);

  it('HTMLファイルが存在する', () => {
    expect(htmlFiles.length).toBeGreaterThanOrEqual(6);
  });

  it('外部URLへのデータ送信コードが存在しない', () => {
    // 許可CDN: esm.sh（ライブラリ読み込みのみ）
    // 禁止: 未知の外部URLへのfetch/XHR
    const dangerousPatterns = [
      /fetch\s*\(\s*[`'"]\s*https?:\/\/(?!esm\.sh|cdn\.jsdelivr\.net|cdnjs\.cloudflare\.com)/,
      /new\s+XMLHttpRequest\b/,
      /axios\s*\.\s*(get|post|put|delete|patch)/,
      /navigator\.sendBeacon/,
    ];

    for (const file of htmlFiles) {
      const content = readFileSync(file, 'utf-8');
      const relPath = file.replace(ROOT, '');
      for (const pattern of dangerousPatterns) {
        expect(content, `${relPath} にデータ送信コードが存在しない`).not.toMatch(pattern);
      }
    }
  });

  it('トラッキングスクリプトが存在しない', () => {
    const trackingPatterns = [
      /google-analytics\.com/,
      /googletagmanager\.com/,
      /\bgtag\s*\(/,
      /\bfbq\s*\(/,           // Meta Pixel
      /connect\.facebook\.net/,
      /hotjar\.com/,
      /clarity\.ms/,
      /mixpanel\.com/,
    ];

    for (const file of htmlFiles) {
      const content = readFileSync(file, 'utf-8');
      const relPath = file.replace(ROOT, '');
      for (const pattern of trackingPatterns) {
        expect(content, `${relPath} にトラッキングスクリプトが存在しない`).not.toMatch(pattern);
      }
    }
  });
});
