'use strict';

const assert = require('node:assert/strict');
const vscode = require('vscode');

async function openEditor(content) {
  const document = await vscode.workspace.openTextDocument({ content, language: 'plaintext' });
  return vscode.window.showTextDocument(document);
}

async function runChecks() {
  const extension = vscode.extensions.getExtension('local-json-tools.json-escape');
  assert.ok(extension, 'extension must be discoverable');
  await extension.activate();
  const commands = await vscode.commands.getCommands(true);
  for (const command of ['jsonEscape.escape', 'jsonEscape.unescape']) {
    assert.ok(commands.includes(command), `${command} must be registered`);
  }

  // No selection: transform the whole document, and undo both commands in one step each.
  const source = '{\n  "名称": "青蛙",\n  "id": 900719925474099312345\n}';
  let editor = await openEditor(source);
  await vscode.commands.executeCommand('jsonEscape.escape');
  assert.equal(editor.document.getText(), JSON.stringify(source));
  await vscode.commands.executeCommand('jsonEscape.unescape');
  assert.equal(editor.document.getText(), source);
  await vscode.commands.executeCommand('undo');
  assert.equal(editor.document.getText(), JSON.stringify(source));
  await vscode.commands.executeCommand('undo');
  assert.equal(editor.document.getText(), source);

  // Only a selected range changes; surrounding text stays intact.
  editor = await openEditor('before {"a":1} after');
  editor.selection = new vscode.Selection(0, 7, 0, 14);
  await vscode.commands.executeCommand('jsonEscape.escape');
  assert.equal(editor.document.getText(), String.raw`before "{\"a\":1}" after`);

  // Multiple selections are transformed together in a single edit.
  editor = await openEditor('{"a":1}\n{"b":2}');
  editor.selections = [new vscode.Selection(0, 0, 0, 7), new vscode.Selection(1, 0, 1, 7)];
  await vscode.commands.executeCommand('jsonEscape.escape');
  assert.equal(editor.document.getText(), String.raw`"{\"a\":1}"` + '\n' + String.raw`"{\"b\":2}"`);
  await vscode.commands.executeCommand('undo');
  assert.equal(editor.document.getText(), '{"a":1}\n{"b":2}');

  // A single invalid selection must prevent every replacement.
  editor = await openEditor('{"a":1}\ninvalid');
  editor.selections = [new vscode.Selection(0, 0, 0, 7), new vscode.Selection(1, 0, 1, 7)];
  await vscode.commands.executeCommand('jsonEscape.escape');
  assert.equal(editor.document.getText(), '{"a":1}\ninvalid');

  editor = await openEditor(String.raw`{\"path\":\"C:\\\\temp\"}`);
  await vscode.commands.executeCommand('jsonEscape.unescape');
  assert.equal(editor.document.getText(), String.raw`{"path":"C:\\temp"}`);

  editor = await openEditor('"not json"');
  await vscode.commands.executeCommand('jsonEscape.unescape');
  assert.equal(editor.document.getText(), '"not json"');

  editor = await openEditor(' \n\t');
  await vscode.commands.executeCommand('jsonEscape.escape');
  assert.equal(editor.document.getText(), ' \n\t');

  await vscode.commands.executeCommand('workbench.action.closeAllEditors');
  await vscode.commands.executeCommand('jsonEscape.escape');
  await vscode.commands.executeCommand('jsonEscape.unescape');
  console.log('JSON Escape: all VS Code integration checks passed.');
}

async function run() {
  const fs = require('node:fs');
  const path = require('node:path');
  const os = require('node:os');
  const report = process.env.JSON_ESCAPE_TEST_REPORT || path.join(os.tmpdir(), 'json-escape-vscode-test-result.json');
  try {
    await runChecks();
    fs.writeFileSync(report, JSON.stringify({ passed: true }));
  } catch (error) {
    fs.writeFileSync(report, JSON.stringify({ passed: false, error: error.stack }));
    throw error;
  }
}

module.exports = { run };
