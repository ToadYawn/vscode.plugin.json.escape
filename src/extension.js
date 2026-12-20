'use strict';

const vscode = require('vscode');
const { escapeJson, unescapeJson } = require('./json');

async function transformEditor(transform) {
  const editor = vscode.window.activeTextEditor;
  if (!editor) {
    void vscode.window.showWarningMessage('JSON：请先打开一个文本文件。');
    return;
  }

  const selections = editor.selections.filter(selection => !selection.isEmpty);
  const ranges = selections.length > 0 ? selections : [
    new vscode.Range(
      editor.document.positionAt(0),
      editor.document.positionAt(editor.document.getText().length)
    )
  ];

  try {
    // Validate every selection before scheduling a single, undoable edit.
    const replacements = ranges.map(range => ({
      range,
      text: transform(editor.document.getText(range))
    }));
    const applied = await editor.edit(edit => {
      for (const replacement of replacements) {
        edit.replace(replacement.range, replacement.text);
      }
    });

    if (!applied) {
      void vscode.window.showWarningMessage('JSON：无法写入转换结果，请确认文件可编辑后重试。');
    }
  } catch (error) {
    void vscode.window.showErrorMessage(`JSON：${error.message}`);
  }
}

function activate(context) {
  context.subscriptions.push(
    vscode.commands.registerCommand('jsonEscape.escape', () => transformEditor(escapeJson)),
    vscode.commands.registerCommand('jsonEscape.unescape', () => transformEditor(unescapeJson))
  );
}

module.exports = { activate };
