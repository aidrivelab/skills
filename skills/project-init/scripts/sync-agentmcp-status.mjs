#!/usr/bin/env node
/**
 * 同步 AgentMCP 并行治理实时状态到项目白板 docs/handoff/ACTIVE_TASKS.md。
 *
 * 只更新 <!-- AGENTMCP:LIVE_STATE:START --> ... <!-- AGENTMCP:LIVE_STATE:END -->
 * 之间的区块，块外的手工内容一个字节都不会改动。
 * Hub 未启动或请求失败时写入「AgentMCP 离线/状态未知」，并在区块内保留上次刷新内容，
 * 正常退出（退出码 0），不会因为 Hub 不可用而搞坏白板。
 */

import fs from 'node:fs';
import path from 'node:path';

const START_MARKER = '<!-- AGENTMCP:LIVE_STATE:START -->';
const END_MARKER = '<!-- AGENTMCP:LIVE_STATE:END -->';
const PREV_START = '<!-- AGENTMCP:PREV_SNAPSHOT:START -->';
const PREV_END = '<!-- AGENTMCP:PREV_SNAPSHOT:END -->';
const HEADER_PREFIX = '> 🤖 **AgentMCP 实时状态**';
const DEFAULT_HUB_URL = 'http://127.0.0.1:8201/api/v1';
const DEFAULT_TIMEOUT_MS = 3000;

function printUsage() {
  const lines = [
    'Usage: node sync-agentmcp-status.mjs [options]',
    '',
    'Options:',
    '  --project-path <path>   Target project directory (default: current directory)',
    '  --hub-url <url>         AgentMCP Hub API base URL',
    '                          (default: $AGENTMCP_HUB_URL or http://127.0.0.1:8201/api/v1)',
    '  --files <a,b,...>       Planned files of this unit, comma separated (repeatable)',
    '  --offline-check         Force offline mode without calling Hub (verifies graceful degradation)',
    '  --timeout-ms <ms>       Request timeout in milliseconds (default: 3000)',
    '  -h, --help              Show this help',
    '',
    'Only the block between AGENTMCP:LIVE_STATE:START/END in docs/handoff/ACTIVE_TASKS.md',
    'is updated. Manual content outside the block is never modified.',
    'When Hub is unreachable the script writes an offline notice, keeps the previous snapshot,',
    'and exits with code 0.',
  ];
  console.log(lines.join('\n'));
}

function parseArgs(argv) {
  const options = {
    projectPath: '',
    hubUrl: process.env.AGENTMCP_HUB_URL || DEFAULT_HUB_URL,
    files: [],
    offlineCheck: false,
    timeoutMs: DEFAULT_TIMEOUT_MS,
    help: false,
  };

  for (let i = 0; i < argv.length; i += 1) {
    let arg = argv[i];
    if (!arg.startsWith('-')) {
      throw new Error(`Unexpected positional argument: ${arg}`);
    }
    let inlineValue;
    const eqIndex = arg.indexOf('=');
    if (arg.startsWith('--') && eqIndex !== -1) {
      inlineValue = arg.slice(eqIndex + 1);
      arg = arg.slice(0, eqIndex);
    }
    const takeValue = () => {
      if (inlineValue !== undefined) return inlineValue;
      const next = argv[i + 1];
      if (next === undefined || next.startsWith('--')) {
        throw new Error(`Missing value for ${arg}`);
      }
      i += 1;
      return next;
    };

    switch (arg) {
      case '--project-path':
      case '-p':
        options.projectPath = takeValue();
        break;
      case '--hub-url':
        options.hubUrl = takeValue();
        break;
      case '--files': {
        const value = takeValue();
        for (const item of value.split(',')) {
          const trimmed = item.trim();
          if (trimmed) options.files.push(trimmed);
        }
        break;
      }
      case '--offline-check':
        if (inlineValue !== undefined) throw new Error('--offline-check does not take a value');
        options.offlineCheck = true;
        break;
      case '--timeout-ms': {
        const value = Number(takeValue());
        if (!Number.isFinite(value) || value <= 0) {
          throw new Error('--timeout-ms must be a positive number');
        }
        options.timeoutMs = value;
        break;
      }
      case '-h':
      case '--help':
        options.help = true;
        break;
      default:
        throw new Error(`Unknown argument: ${arg}`);
    }
  }

  // de-duplicate planned files while keeping input order
  options.files = Array.from(new Set(options.files));
  return options;
}

function formatTime(date) {
  const pad = (n) => String(n).padStart(2, '0');
  const offsetMin = -date.getTimezoneOffset();
  const sign = offsetMin >= 0 ? '+' : '-';
  const abs = Math.abs(offsetMin);
  const offset = `UTC${sign}${pad(Math.floor(abs / 60))}:${pad(abs % 60)}`;
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}（${offset}）`;
}

function sanitize(value, fallback = '无') {
  if (value === undefined || value === null || value === '') return fallback;
  const text = String(value)
    .replace(/\r?\n/g, ' ')
    .replace(/`/g, "'")
    .replace(/\s+/g, ' ')
    .trim();
  return text || fallback;
}

function code(value, fallback = '未知') {
  return '`' + sanitize(value, fallback).replace(/\|/g, '\\|') + '`';
}

function normalizeHubUrl(raw) {
  const trimmed = String(raw || '').trim();
  if (!trimmed) throw new Error('Hub URL is empty');
  const parsed = new URL(trimmed);
  if (parsed.pathname === '/' || parsed.pathname === '') {
    parsed.pathname = '/api/v1';
  }
  return parsed.toString().replace(/\/+$/, '');
}

async function fetchJson(url, timeoutMs) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(url, {
      signal: controller.signal,
      headers: { accept: 'application/json' },
    });
    const text = await res.text();
    let data;
    try {
      data = JSON.parse(text);
    } catch {
      throw new Error(`HTTP ${res.status} 返回了非 JSON 内容`);
    }
    if (!res.ok) {
      const detail = data && typeof data === 'object' && data.error ? data.error : `HTTP ${res.status}`;
      throw new Error(String(detail));
    }
    return data;
  } catch (err) {
    if (err && err.name === 'AbortError') {
      throw new Error(`请求超时（${timeoutMs}ms）`);
    }
    if (err && err.cause && err.cause.code) {
      throw new Error(`${err.message}: ${err.cause.code}`);
    }
    throw err;
  } finally {
    clearTimeout(timer);
  }
}

function renderLiveLines({ health, status, hubUrl, files, now }) {
  const parallel = (status && status.parallel) || {};
  const sameRepoActive = Array.isArray(status && status.sameRepoActiveTasks)
    ? status.sameRepoActiveTasks
    : [];
  const parallelizable = status && status.parallelizable !== undefined
    ? Boolean(status.parallelizable)
    : Boolean(parallel.parallelizable);
  const reason = parallel.reason || 'UNKNOWN';
  const modePart = parallel.mode ? `，模式：${code(parallel.mode)}` : '';
  const overlapping = Array.isArray(parallel.overlappingFiles) ? parallel.overlappingFiles : [];
  const version = health && health.version ? String(health.version) : '未知';

  const lines = [
    `> - Hub：${code('v' + version)} 🟢 在线（${code(hubUrl)}）`,
    `> - 锁状态：${code(status && status.lockState, 'UNKNOWN')}`,
    `> - 当前工单：${status && status.activeTaskId ? code(status.activeTaskId) : '无'}`,
    `> - 排队数：${Number(status && status.queueLength) || 0}`,
    `> - 主工作区未提交改动数：${Number(status && status.dirtyBaselineCount) || 0} 处`,
    `> - 同仓库其他 worktree 在途工单数：${sameRepoActive.length} 张`,
    `> - 是否可并行：${parallelizable ? '✅ 是' : '⚠️ 否'}（原因：${code(reason)}${modePart}）`,
    `> - 说明：${sanitize(parallel.message)}`,
    `> - 建议：${sanitize(parallel.suggestion, '无')}`,
    `> - 脏基线告警：${sanitize(status && status.dirtyBaselineWarning, '无')}`,
    `> - 计划改动文件：${files.length ? files.map((f) => code(f)).join('、') : '未声明'}`,
    `> - 重叠文件：${overlapping.length ? overlapping.map((f) => code(f)).join('、') : '无'}`,
  ];

  if (sameRepoActive.length > 0) {
    const summary = sameRepoActive
      .slice(0, 5)
      .map((task) => {
        const id = task && task.id ? String(task.id).slice(0, 8) : '?';
        const title = sanitize(task && task.title, '未命名工单');
        const project = sanitize(task && task.projectPath, '未知路径');
        return `\`${id}\` ${title}（${project}）`;
      })
      .join('；');
    const more = sameRepoActive.length > 5 ? ` 等 ${sameRepoActive.length} 张` : '';
    lines.push(`> - 在途工单明细：${summary}${more}`);
  }

  lines.push(`> - 刷新时间：${code(formatTime(now))}`);
  return lines;
}

function buildHeaderLine() {
  return `${HEADER_PREFIX}（由 \`scripts/sync-agentmcp-status.mjs\` 自动刷新，请勿手工编辑本区块；块外内容照常手工维护）`;
}

function renderLiveBody(context) {
  const lines = [buildHeaderLine(), '>', ...renderLiveLines(context)];
  return lines.join('\n');
}

function extractPreviousBody(existingBlockBody) {
  if (!existingBlockBody) return '';
  if (existingBlockBody.includes(PREV_START) && existingBlockBody.includes(PREV_END)) {
    const start = existingBlockBody.indexOf(PREV_START) + PREV_START.length;
    const end = existingBlockBody.indexOf(PREV_END, start);
    if (end !== -1) {
      return existingBlockBody
        .slice(start, end)
        .split(/\r?\n/)
        .map((line) => line.replace(/\s+$/, ''))
        .filter((line) => line.trim() !== '')
        .join('\n')
        .trim();
    }
  }
  if (existingBlockBody.includes('**AgentMCP 离线/状态未知**')) {
    return '';
  }
  const lines = existingBlockBody.replace(/^\r?\n/, '').replace(/\r?\n\s*$/, '').split(/\r?\n/);
  // drop the generated header line and any leading empty quote lines
  if (lines.length > 0 && lines[0].startsWith(HEADER_PREFIX)) {
    lines.shift();
  }
  while (lines.length > 0 && lines[0].trim() === '>') {
    lines.shift();
  }
  const body = lines.join('\n').trim();
  if (body.includes('尚未刷新')) return '';
  return body;
}

function renderOfflineBody({ hubUrl, errorMessage, existingBlockBody, now, forcedOffline }) {
  const title = forcedOffline
    ? `> - ⚠️ **AgentMCP 离线/状态未知**：已按 \`--offline-check\` 强制按离线模式刷新（未请求 Hub \`${hubUrl}\`）。`
    : `> - ⚠️ **AgentMCP 离线/状态未知**：无法连接 Hub \`${sanitize(hubUrl)}\`（${sanitize(errorMessage, '未知错误')}）。`;
  const lines = [
    buildHeaderLine(),
    '>',
    title,
    `> - 刷新时间：${code(formatTime(now))}`,
  ];
  const previousBody = extractPreviousBody(existingBlockBody);
  if (previousBody) {
    lines.push(
      '>',
      '> **上次刷新内容（保留，仅供参考）：**',
      '>',
      PREV_START,
      ...previousBody.split('\n'),
      PREV_END,
    );
  } else {
    lines.push('> - 暂无上次状态快照；启动 AgentMCP Hub 后重新运行同步脚本即可刷新。');
  }
  return lines.join('\n');
}

function extractBlockBody(text) {
  const startIdx = text.indexOf(START_MARKER);
  if (startIdx === -1) return { found: false, body: '', startIdx: -1, endIdx: -1 };
  const endIdx = text.indexOf(END_MARKER, startIdx + START_MARKER.length);
  if (endIdx === -1) return { found: false, body: '', startIdx: -1, endIdx: -1 };
  return {
    found: true,
    body: text.slice(startIdx + START_MARKER.length, endIdx).replace(/^\r?\n/, '').replace(/\r?\n\s*$/, ''),
    startIdx,
    endIdx,
  };
}

function updateBoardText(existingText, body, fileExists) {
  const nl = existingText && existingText.includes('\r\n') ? '\r\n' : '\n';
  const blockText = [START_MARKER, ...body.split('\n'), END_MARKER].join(nl);

  if (!fileExists) {
    const header = '# 🤝 多 Agent 协同动态任务看板与交接本 (ACTIVE_TASKS.md)';
    return { text: `${header}${nl}${nl}## AgentMCP 实时状态${nl}${nl}${blockText}${nl}`, action: 'created' };
  }

  const text = existingText;
  const block = extractBlockBody(text);
  if (block.found) {
    const before = text.slice(0, block.startIdx);
    const after = text.slice(block.endIdx + END_MARKER.length);
    return { text: before + blockText + after, action: 'replaced' };
  }

  // No valid marker pair: append a new block without touching existing content.
  const separator = text.length === 0
    ? ''
    : text.endsWith('\n\n')
      ? ''
      : text.endsWith('\n')
        ? nl
        : nl + nl;
  return { text: text + separator + blockText + nl, action: 'appended' };
}

async function main() {
  let options;
  try {
    options = parseArgs(process.argv.slice(2));
  } catch (err) {
    console.error(`[ERROR] ${err.message}`);
    printUsage();
    process.exitCode = 2;
    return;
  }

  if (options.help) {
    printUsage();
    return;
  }

  const projectPath = path.resolve(options.projectPath || process.cwd());
  if (!fs.existsSync(projectPath) || !fs.statSync(projectPath).isDirectory()) {
    console.error(`[ERROR] Project directory does not exist: ${projectPath}`);
    process.exitCode = 2;
    return;
  }

  let hubUrl;
  try {
    hubUrl = normalizeHubUrl(options.hubUrl);
  } catch (err) {
    console.error(`[ERROR] Invalid --hub-url: ${err.message}`);
    process.exitCode = 2;
    return;
  }

  const boardPath = path.join(projectPath, 'docs', 'handoff', 'ACTIVE_TASKS.md');
  const fileExists = fs.existsSync(boardPath);
  const existingText = fileExists ? fs.readFileSync(boardPath, 'utf8') : '';
  const existingBlock = fileExists ? extractBlockBody(existingText) : { found: false, body: '' };
  const now = new Date();

  let health = null;
  let status = null;
  let errorMessage = '';
  let mode = 'online';

  if (options.offlineCheck) {
    mode = 'offline';
    errorMessage = 'offline-check';
  } else {
    const query = new URLSearchParams({ project_path: projectPath });
    if (options.files.length > 0) query.set('files', options.files.join(','));
    const statusUrl = `${hubUrl}/projects/parallel-status?${query.toString()}`;
    const healthUrl = `${hubUrl}/health`;
    const [statusResult, healthResult] = await Promise.allSettled([
      fetchJson(statusUrl, options.timeoutMs),
      fetchJson(healthUrl, options.timeoutMs),
    ]);
    if (statusResult.status === 'fulfilled') {
      status = statusResult.value;
      if (healthResult.status === 'fulfilled') health = healthResult.value;
    } else {
      mode = 'offline';
      errorMessage = statusResult.reason && statusResult.reason.message
        ? statusResult.reason.message
        : String(statusResult.reason || '未知错误');
    }
  }

  let body;
  if (mode === 'online') {
    body = renderLiveBody({ health, status, hubUrl, files: options.files, now });
  } else {
    body = renderOfflineBody({
      hubUrl,
      errorMessage,
      existingBlockBody: existingBlock.found ? existingBlock.body : '',
      now,
      forcedOffline: options.offlineCheck,
    });
  }

  const { text, action } = updateBoardText(existingText, body, fileExists);
  fs.mkdirSync(path.dirname(boardPath), { recursive: true });
  fs.writeFileSync(boardPath, text, 'utf8');

  if (mode === 'online') {
    const parallel = status.parallel || {};
    const reason = parallel.reason || 'UNKNOWN';
    console.log(`AgentMCP 在线，已刷新白板: ${boardPath}（${action}）`);
    console.log(`  锁状态=${status.lockState || 'UNKNOWN'} | 可并行=${status.parallelizable ? '是' : '否'} | 原因=${reason}`);
    if (status.dirtyBaselineWarning) {
      console.log(`  ⚠️ 脏基线告警: ${sanitize(status.dirtyBaselineWarning)}`);
    }
    if (status.parallelizable === false) {
      console.log(`  ⚠️ 不可并行: ${sanitize(parallel.message)}`);
      if (parallel.suggestion) console.log(`  👉 建议: ${sanitize(parallel.suggestion)}`);
    }
  } else {
    const reasonText = options.offlineCheck
      ? '已按 --offline-check 强制离线刷新'
      : `Hub 不可达: ${errorMessage}`;
    console.log(`AgentMCP 离线/状态未知，已更新白板并保留上次内容: ${boardPath}（${action}）`);
    console.log(`  原因: ${reasonText}`);
  }
}

main().catch((err) => {
  console.error(`[ERROR] Failed to update board: ${err && err.stack ? err.stack : err}`);
  process.exitCode = 1;
});