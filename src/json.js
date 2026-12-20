'use strict';

function escapeJson(text) {
  if (!text.trim()) {
    throw new Error('没有可转换的内容。');
  }

  try {
    JSON.parse(text);
  } catch (error) {
    throw new Error(`输入不是合法 JSON：${error.message}`);
  }

  return JSON.stringify(text);
}

function unescapeJson(text) {
  const source = text.trim();
  if (!source) {
    throw new Error('没有可转换的内容。');
  }

  let decoded;
  try {
    decoded = JSON.parse(source.startsWith('"') ? source : `"${text}"`);
  } catch (error) {
    throw new Error(`输入不是合法的转义字符串：${error.message}`);
  }

  if (typeof decoded !== 'string') {
    throw new Error('请输入包含 JSON 内容的转义字符串。');
  }

  try {
    JSON.parse(decoded);
  } catch (error) {
    throw new Error(`解码后的内容不是合法 JSON：${error.message}`);
  }

  return decoded;
}

module.exports = { escapeJson, unescapeJson };
