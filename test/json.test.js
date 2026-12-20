'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { escapeJson, unescapeJson } = require('../src/json');

test('escapeJson wraps valid JSON text as an escaped JSON string', () => {
  assert.equal(escapeJson('{"name":"Toad","count":2}'),
    '"{\\"name\\":\\"Toad\\",\\"count\\":2}"');
});

test('escapeJson preserves whitespace and unicode in the original JSON text', () => {
  const source = '{\n  "名称": "青蛙",\n  "enabled": true\n}';
  assert.equal(escapeJson(source),
    String.raw`"{\n  \"名称\": \"青蛙\",\n  \"enabled\": true\n}"`);
});

test('unescapeJson decodes a quoted escaped JSON string', () => {
  assert.equal(unescapeJson('"{\\"name\\":\\"Toad\\",\\"count\\":2}"'),
    '{"name":"Toad","count":2}');
});

test('unescapeJson decodes escaped JSON content without outer quotes', () => {
  assert.equal(unescapeJson('{\\"name\\":\\"Toad\\"}'),
    '{"name":"Toad"}');
});

test('unescapeJson rejects text that does not decode to valid JSON', () => {
  assert.throws(() => unescapeJson('"not json"'), /解码后的内容不是合法 JSON/);
});

test('escapeJson rejects malformed JSON', () => {
  for (const source of ['{"a":}', '{a:1}', '[1,]', 'undefined', 'NaN']) {
    assert.throws(() => escapeJson(source), /输入不是合法 JSON/);
  }
});

test('both commands reject empty input', () => {
  for (const transform of [escapeJson, unescapeJson]) {
    for (const source of ['', ' \t\r\n ']) {
      assert.throws(() => transform(source), /没有可转换的内容/);
    }
  }
});

test('unescapeJson rejects invalid escape sequences', () => {
  for (const source of [String.raw`{\"a\":\q}`, '"unterminated']) {
    assert.throws(() => unescapeJson(source), /输入不是合法的转义字符串/);
  }
});

test('unescapeJson decodes unicode escapes', () => {
  assert.equal(unescapeJson(String.raw`"\u007b\u0022a\u0022\u003a1\u007d"`),
    '{"a":1}');
});

test('round trips preserve large integers, duplicate keys and JSON spelling', () => {
  const fixtures = [
    '{"id":900719925474099312345,"a":1,"a":2,"n":1e400,"zero":-0}',
    ' \r\n{\r\n\t"名称": "青蛙 🐸"\r\n}\r\n ',
    String.raw`{"path":"C:\\temp\\file.json","text":"say \"hi\"\nnext\tline"}`,
    String.raw`{"unicode":"\u4e2d\u6587"}`,
    '[1,true,null,{"a":[2,3]}]',
    '"hello"',
    String.raw`"hello\nworld"`,
    '123', 'true', 'false', 'null'
  ];
  for (const source of fixtures) {
    const escaped = escapeJson(source);
    assert.equal(unescapeJson(escaped), source);
    assert.equal(unescapeJson(escaped.slice(1, -1)), source);
  }
});
