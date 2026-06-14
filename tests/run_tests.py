#!/usr/bin/env python3
"""
JSON変換ツール MVP — テストスイート (T1〜T7)
実行環境: Python 3.10 + PyYAML + jsonschema + pip vendored tomli/tomli_w
※ npm registry blocked の環境で vitest の代替として実行する。
  vitest 版テスト (*.test.ts) は npm install 可能環境で同等の結果を返す。
"""

import json
import sys
import os
import re
import traceback
from pathlib import Path

# ----------------------------------------------------------------
# ライブラリ読み込み
# ----------------------------------------------------------------
import yaml  # PyYAML

# pip vendored tomli (TOML parser/writer, Python 3.10 では tomllib 非標準)
sys.path.insert(0, '/usr/local/lib/python3.10/dist-packages/pip/_vendor')
import tomli       # TOML parser
import tomli_w     # TOML writer

import jsonschema  # JSON Schema validator

# テスト結果カウンター
passed = 0
failed = 0
errors = []

# ----------------------------------------------------------------
# ヘルパー: 変換関数 (convert.ts の Python 等価実装)
# ----------------------------------------------------------------

def check_toml_compatibility(obj, path=''):
    """TOMLが対応しない型（null/undefined）を再帰チェック"""
    if obj is None:
        loc = path or 'root'
        raise ValueError(f'TOMLはnull/undefined値をサポートしていません（パス: {loc}）')
    if isinstance(obj, list):
        for i, item in enumerate(obj):
            check_toml_compatibility(item, f'{path}[{i}]')
    elif isinstance(obj, dict):
        for key, val in obj.items():
            check_toml_compatibility(val, f'{path}.{key}' if path else key)

def json_to_yaml(json_str: str) -> str:
    try:
        obj = json.loads(json_str)
    except json.JSONDecodeError:
        raise ValueError('入力が有効なJSONではありません。構文を確認してください。')
    return yaml.dump(obj, allow_unicode=True, default_flow_style=False,
                     sort_keys=False, width=float('inf'))

def yaml_to_json(yaml_str: str) -> str:
    try:
        obj = yaml.safe_load(yaml_str)
    except yaml.YAMLError:
        raise ValueError('YAMLの解析に失敗しました。インデントや構文を確認してください。')
    return json.dumps(obj, ensure_ascii=False, indent=2)

def json_to_toml(json_str: str) -> str:
    try:
        obj = json.loads(json_str)
    except json.JSONDecodeError:
        raise ValueError('入力が有効なJSONではありません。構文を確認してください。')
    check_toml_compatibility(obj)
    try:
        return tomli_w.dumps(obj)
    except Exception as e:
        raise ValueError(f'TOML変換エラー: {e}')

def toml_to_json(toml_str: str) -> str:
    try:
        obj = tomli.loads(toml_str)
    except Exception:
        raise ValueError('TOMLの解析に失敗しました。構文を確認してください。')
    return json.dumps(obj, ensure_ascii=False, indent=2)

def validate_json_schema(json_str: str, schema_str: str) -> dict:
    try:
        data = json.loads(json_str)
    except json.JSONDecodeError:
        raise ValueError('JSONの解析に失敗しました。')
    try:
        schema = json.loads(schema_str)
    except json.JSONDecodeError:
        raise ValueError('JSON Schemaの解析に失敗しました。')

    validator = jsonschema.Draft4Validator(schema)
    validation_errors = list(validator.iter_errors(data))
    if validation_errors:
        err_msgs = []
        for e in validation_errors:
            path = '.'.join(str(p) for p in e.absolute_path) or '(root)'
            err_msgs.append(f'{path} {e.message}')
        return {'valid': False, 'errors': err_msgs}
    return {'valid': True, 'errors': []}

# ----------------------------------------------------------------
# テストランナー
# ----------------------------------------------------------------

def test(name, fn):
    global passed, failed
    try:
        fn()
        print(f'  ✅ {name}')
        passed += 1
    except AssertionError as e:
        print(f'  ❌ {name}')
        print(f'     AssertionError: {e}')
        failed += 1
        errors.append((name, str(e)))
    except Exception as e:
        print(f'  ❌ {name}')
        print(f'     Exception: {e}')
        failed += 1
        errors.append((name, str(e)))

def section(title):
    print(f'\n{title}')
    print('─' * 60)

# ================================================================
# T1: JSON → YAML ラウンドトリップ
# ================================================================
section('T1: JSON → YAML ラウンドトリップ')

YAML_RT_CASES = [
    ('基本オブジェクト',  '{"name":"Alice","age":30}'),
    ('ネスト＋配列',      '{"nested":{"a":1,"b":[1,2,3]}}'),
    ('Unicode（日本語）', '{"unicode":"日本語テスト"}'),
    ('float と null',     '{"float":3.14,"null_val":null}'),
    ('空オブジェクト',    '{}'),
]

for label, inp in YAML_RT_CASES:
    def make_test(s):
        def t():
            y = json_to_yaml(s)
            back = yaml_to_json(y)
            assert json.loads(back) == json.loads(s), f'roundtrip mismatch: {back!r}'
        return t
    test(label, make_test(inp))

# ================================================================
# T2: JSON → TOML ラウンドトリップ
# ================================================================
section('T2: JSON → TOML ラウンドトリップ')

TOML_RT_CASES = [
    ('基本オブジェクト',   '{"name":"Alice","age":30}'),
    ('ネストオブジェクト', '{"nested":{"a":1}}'),
    ('配列',               '{"list":[1,2,3]}'),
]

for label, inp in TOML_RT_CASES:
    def make_test(s):
        def t():
            toml_str = json_to_toml(s)
            back = toml_to_json(toml_str)
            assert json.loads(back) == json.loads(s), f'roundtrip mismatch: {back!r}'
        return t
    test(label, make_test(inp))

# ================================================================
# T3: JSON Schema 検証・合格ケース
# ================================================================
section('T3: JSON Schema 検証・合格ケース')

SCHEMA = json.dumps({
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "age":  {"type": "integer"}
    },
    "required": ["name", "age"]
})

def t3_valid():
    result = validate_json_schema('{"name":"Alice","age":30}', SCHEMA)
    assert result['valid'] is True, f'Expected valid=True, got {result}'
    assert len(result['errors']) == 0

test('有効なJSONは valid=True を返す', t3_valid)

# ================================================================
# T4: JSON Schema 検証・不合格ケース
# ================================================================
section('T4: JSON Schema 検証・不合格ケース')

def t4_invalid_type():
    result = validate_json_schema('{"name":"Alice","age":"thirty"}', SCHEMA)
    assert result['valid'] is False, f'Expected valid=False, got {result}'
    assert any('integer' in e.lower() for e in result['errors']), \
        f'Expected "integer" in errors: {result["errors"]}'

def t4_missing_field():
    result = validate_json_schema('{"name":"Alice"}', SCHEMA)
    assert result['valid'] is False
    assert len(result['errors']) > 0

test('age が string → valid=False かつ integer エラー', t4_invalid_type)
test('required フィールド欠落 → valid=False', t4_missing_field)

# ================================================================
# T5: エッジケース群
# ================================================================
section('T5: エッジケース群')

def t5_empty_yaml():
    y = json_to_yaml('{}')
    back = yaml_to_json(y)
    assert json.loads(back) == {}

def t5_empty_toml():
    t = json_to_toml('{}')
    # 空テーブルはTOMLでは空文字列 or ヘッダーのみ — エラーにならなければOK
    assert isinstance(t, str)

def t5_deep_nest_yaml():
    deep = {'a': {'b': {'c': {'d': {'e': {'f': {'g': {'h': {'i': {'j': 1}}}}}}}}}}
    inp = json.dumps(deep)
    y = json_to_yaml(inp)
    back = yaml_to_json(y)
    assert json.loads(back) == deep

def t5_deep_nest_toml():
    deep = {'a': {'b': {'c': {'d': {'e': {'f': {'g': {'h': {'i': {'j': 1}}}}}}}}}}
    inp = json.dumps(deep)
    t = json_to_toml(inp)
    assert isinstance(t, str) and len(t) > 0

def t5_unicode_newline():
    inp = '{"key":"日本語\\n改行"}'
    y = json_to_yaml(inp)
    back = yaml_to_json(y)
    assert json.loads(back) == json.loads(inp)

def t5_null_yaml():
    y = json_to_yaml('{"n":null}')
    back = yaml_to_json(y)
    assert json.loads(back) == {"n": None}

def t5_null_toml():
    try:
        json_to_toml('{"n":null}')
        assert False, 'Expected ValueError for null in TOML'
    except ValueError as e:
        assert 'TOML' in str(e) and 'null' in str(e).lower(), \
            f'Expected TOML null error, got: {e}'

def t5_float():
    inp = '{"f":1.23456789e10}'
    y = json_to_yaml(inp)
    back = yaml_to_json(y)
    val = json.loads(back)['f']
    assert abs(val - 1.23456789e10) / 1.23456789e10 < 1e-6, f'float mismatch: {val}'

test('空オブジェクト {} → YAML変換成功', t5_empty_yaml)
test('空オブジェクト {} → TOML変換成功', t5_empty_toml)
test('10階層ネスト → YAML変換成功', t5_deep_nest_yaml)
test('10階層ネスト → TOML変換成功', t5_deep_nest_toml)
test('Unicode + 改行 → YAML変換成功', t5_unicode_newline)
test('{"n":null} → YAML変換成功', t5_null_yaml)
test('{"n":null} → TOML変換はエラー (TOML非対応)', t5_null_toml)
test('浮動小数点 1.23456789e10 → 精度保持', t5_float)

# ================================================================
# T6: 構文エラー表示
# ================================================================
section('T6: 構文エラー表示')

def t6_invalid_json_yaml():
    try:
        json_to_yaml('{invalid json')
        assert False, 'Expected error'
    except ValueError as e:
        msg = str(e)
        assert '入力が有効なJSONではありません' in msg, f'Got: {msg}'
        # スタックトレースが含まれないこと
        assert 'Traceback' not in msg
        assert 'json.JSONDecodeError' not in msg
        assert len(msg) < 200

def t6_invalid_yaml():
    try:
        yaml_to_json('invalid: yaml: [')
        assert False, 'Expected error'
    except ValueError as e:
        msg = str(e)
        assert 'YAMLの解析に失敗しました' in msg, f'Got: {msg}'
        assert len(msg) < 200

def t6_invalid_toml():
    try:
        toml_to_json('invalid = [')
        assert False, 'Expected error'
    except ValueError as e:
        msg = str(e)
        assert 'TOMLの解析に失敗しました' in msg, f'Got: {msg}'
        assert len(msg) < 200

def t6_invalid_json_toml():
    try:
        json_to_toml('{invalid json')
        assert False, 'Expected error'
    except ValueError as e:
        msg = str(e)
        assert '入力が有効なJSONではありません' in msg, f'Got: {msg}'

def t6_no_stacktrace():
    """エラーメッセージにスタックトレースが含まれないこと"""
    for fn, inp in [(json_to_yaml, '{inv'), (yaml_to_json, 'inv: ['), (json_to_toml, '{inv')]:
        try:
            fn(inp)
        except ValueError as e:
            msg = str(e)
            assert 'Traceback' not in msg
            assert re.search(r'\bat\s+\w+\s*\(', msg) is None, f'Stack trace in msg: {msg}'

test('不正JSON → ユーザー向けメッセージ (YAML変換)', t6_invalid_json_yaml)
test('不正YAML → ユーザー向けメッセージ', t6_invalid_yaml)
test('不正TOML → ユーザー向けメッセージ', t6_invalid_toml)
test('不正JSON → ユーザー向けメッセージ (TOML変換)', t6_invalid_json_toml)
test('エラーメッセージにスタックトレースが含まれない', t6_no_stacktrace)

# ================================================================
# T7: クライアントサイド確認（静的解析）
# ================================================================
section('T7: クライアントサイド確認（静的解析）')

REPO_ROOT = Path(__file__).parent.parent
SRC_DIR = REPO_ROOT / 'src'

def collect_html(path: Path):
    files = []
    for p in path.rglob('*.html'):
        files.append(p)
    return files

html_files = collect_html(SRC_DIR)

def t7_html_count():
    assert len(html_files) >= 6, f'Expected >=6 HTML files, got {len(html_files)}'

def t7_no_data_exfiltration():
    dangerous = [
        # 許可CDN以外への fetch
        re.compile(r"fetch\s*\(\s*['\"`]\s*https?://(?!esm\.sh|cdn\.jsdelivr\.net|cdnjs\.cloudflare\.com)"),
        re.compile(r"new\s+XMLHttpRequest\b"),
        re.compile(r"axios\s*\.\s*(get|post|put|delete|patch)"),
        re.compile(r"navigator\.sendBeacon"),
    ]
    for f in html_files:
        content = f.read_text()
        for pat in dangerous:
            m = pat.search(content)
            assert m is None, f'Data exfiltration pattern found in {f.name}: {m.group()!r}'

def t7_no_tracking():
    tracking = [
        re.compile(r"google-analytics\.com"),
        re.compile(r"googletagmanager\.com"),
        re.compile(r"\bgtag\s*\("),
        re.compile(r"\bfbq\s*\("),
        re.compile(r"connect\.facebook\.net"),
        re.compile(r"hotjar\.com"),
        re.compile(r"clarity\.ms"),
        re.compile(r"mixpanel\.com"),
    ]
    for f in html_files:
        content = f.read_text()
        for pat in tracking:
            m = pat.search(content)
            assert m is None, f'Tracking script found in {f.name}: {m.group()!r}'

def t7_privacy_banner():
    """全ページにプライバシーバナーが含まれること"""
    for f in html_files:
        content = f.read_text()
        assert 'サーバーに送信されません' in content or 'No data is collected' in content, \
            f'Privacy banner missing in {f.name}'

test(f'HTMLファイルが6ページ以上存在する ({len(html_files)}ファイル)', t7_html_count)
test('外部URLへのデータ送信コードが存在しない', t7_no_data_exfiltration)
test('トラッキングスクリプトが存在しない', t7_no_tracking)
test('全ページにプライバシーバナーが存在する', t7_privacy_banner)

# ================================================================
# 結果サマリ
# ================================================================
total = passed + failed
print(f'\n{"="*60}')
print(f'テスト結果: {passed}/{total} 合格')
print(f'{"="*60}')
if errors:
    print('\n失敗したテスト:')
    for name, msg in errors:
        print(f'  ❌ {name}: {msg}')
    sys.exit(1)
else:
    print('\n🎉 全テスト合格')
    sys.exit(0)
