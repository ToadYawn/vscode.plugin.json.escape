'use strict';

const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawn } = require('node:child_process');

async function main() {
  const root = path.resolve(__dirname, '..');
  const temporary = fs.mkdtempSync(path.join(os.tmpdir(), 'json-escape-integration-'));
  const report = path.join(temporary, 'result.json');
  const profile = path.join(temporary, 'profile');
  fs.mkdirSync(path.join(profile, 'User'), { recursive: true });
  fs.writeFileSync(path.join(profile, 'User', 'settings.json'), JSON.stringify({
    'telemetry.telemetryLevel': 'off',
    'update.mode': 'none',
    'chat.disableAIFeatures': true,
    'workbench.startupEditor': 'none'
  }));
  const windowsCandidates = [
    path.join(process.env.ProgramFiles || 'C:\\Program Files', 'Microsoft VS Code', 'Code.exe'),
    path.join(process.env.LOCALAPPDATA || '', 'Programs', 'Microsoft VS Code', 'Code.exe')
  ];
  const executable = process.env.VSCODE_EXECUTABLE ||
    (process.platform === 'win32' ? windowsCandidates.find(candidate => fs.existsSync(candidate)) : 'code');
  if (!executable) {
    throw new Error('未找到 VS Code。请通过 VSCODE_EXECUTABLE 环境变量指定 Code.exe 的路径。');
  }

  const environment = { ...process.env, JSON_ESCAPE_TEST_REPORT: report };
  delete environment.ELECTRON_RUN_AS_NODE;
  let output = '';
  const exitCode = await new Promise((resolve, reject) => {
    const child = spawn(executable, [
      `--extensionDevelopmentPath=${root}`,
      `--extensionTestsPath=${path.join(root, 'integration', 'run.js')}`,
      `--user-data-dir=${profile}`,
      '--disable-extensions', '--disable-workspace-trust',
      '--skip-welcome', '--skip-release-notes', '--new-window', '--wait'
    ], { env: environment, stdio: ['ignore', 'pipe', 'pipe'], windowsHide: true });
    const collectOutput = chunk => { output = (output + chunk).slice(-16000); };
    child.stdout.on('data', collectOutput);
    child.stderr.on('data', collectOutput);
    child.once('error', reject);
    child.once('exit', resolve);
  });

  if (!fs.existsSync(report)) {
    throw new Error(`VS Code 未生成测试报告（退出码 ${exitCode}）。临时目录：${temporary}\n${output}`);
  }
  const result = JSON.parse(fs.readFileSync(report, 'utf8'));
  if (!result.passed || exitCode !== 0) {
    throw new Error(result.error || `VS Code 测试失败，退出码 ${exitCode}`);
  }
  console.log('VS Code integration tests passed.');
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
