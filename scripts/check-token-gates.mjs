#!/usr/bin/env node
/**
 * check-token-gates.mjs (Adapted from Paperclip Design Kit for CBLIR)
 *
 * Enforces DESIGN.md token discipline across templates/, static/css/, static/js/
 * (excluding the single token source static/css/tokens.css & motion-tokens.css):
 *   Gate 1 — zero hardcoded color literals (#hex, rgb/rgba/hsl/hsla/oklch literals)
 *   Gate 2 — zero arbitrary value-bearing Tailwind brackets (e.g. p-[13px])
 *   Gate 3 — zero raw font-size pixel/rem literals (must use var(--text-*))
 *   Gate 4 — zero legacy hsl(var(--token)) wrappers in tokens.css
 */
import { readFileSync, readdirSync, existsSync } from "node:fs";
import { resolve, dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = resolve(__dirname, "..");
const CSS_PATH = resolve(REPO_ROOT, "static/css/tokens.css");
const SCAN_TARGETS = [
  resolve(REPO_ROOT, "templates"),
  resolve(REPO_ROOT, "static/css"),
  resolve(REPO_ROOT, "static/js"),
];
const TOKEN_SOURCE_FILES = new Set([
  "static/css/tokens.css",
  "static/css/motion-tokens.css",
]);

function loadAllowlist(cssPath) {
  const css = readFileSync(cssPath, "utf8");
  const entries = [];
  const lineRe = /^\s*\*\s*allow\s+(\S+)\s+(?:—|-{1,2})\s*(.*)$/;
  for (const rawLine of css.split(/\r?\n/)) {
    const m = rawLine.match(lineRe);
    if (m) entries.push({ path: m[1], reason: m[2].trim() });
  }
  return entries;
}

function isAllowlisted(relPath, allowlist) {
  return allowlist.some((entry) => relPath.includes(entry.path));
}

function walk(dir, out) {
  if (!existsSync(dir)) return;
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const p = join(dir, entry.name);
    if (entry.isDirectory()) walk(p, out);
    else if (/\.(html|css|js|mjs)$/.test(entry.name)) out.push(p);
  }
}

function relPosix(filePath) {
  return relative(REPO_ROOT, filePath).split("\\").join("/");
}

function stripCssComments(text) {
  return text.replace(/\/\*[\s\S]*?\*\//g, (m) => m.replace(/[^\n]/g, " "));
}

const HEX_COLOR_RE = /(?<![a-zA-Z0-9_/&])#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})\b/g;
const COLOR_FN_LITERAL_RE = /\b(?:rgb|rgba|hsl|hsla|oklch)\(\s*(?!var\()[0-9.%-]/g;
const BRACKET_VALUE_RE = /\b[a-zA-Z][a-zA-Z0-9-]*-\[(?:[0-9.-]+(?:px|rem|em|%|vh|vw)|#[0-9a-fA-F]{3,8})\]/g;
const RAW_FONT_SIZE_RE = /(?<!-)\bfont-size\s*:\s*[0-9.]+(?:px|rem|em)\b/g;
const LEGACY_HSL_VAR_RE = /\bhsla?\(\s*var\(--[^)]+\)[^)]*\)/g;

function lineNumberAt(content, index) {
  return content.slice(0, index).split("\n").length;
}

function main() {
  const allowlist = loadAllowlist(CSS_PATH);
  const files = [];
  for (const dir of SCAN_TARGETS) walk(dir, files);
  files.sort();

  const violations = { gate1: [], gate2: [], gate3: [], gate4: [] };
  let scanned = 0;

  for (const filePath of files) {
    const rel = relPosix(filePath);
    if (TOKEN_SOURCE_FILES.has(rel) || isAllowlisted(rel, allowlist)) continue;
    scanned++;
    const raw = readFileSync(filePath, "utf8");
    const content = rel.endsWith(".css") ? stripCssComments(raw) : raw;

    for (const m of content.matchAll(HEX_COLOR_RE)) {
      violations.gate1.push({ file: rel, line: lineNumberAt(content, m.index), snippet: m[0] });
    }
    for (const m of content.matchAll(COLOR_FN_LITERAL_RE)) {
      violations.gate1.push({ file: rel, line: lineNumberAt(content, m.index), snippet: m[0] });
    }
    for (const m of content.matchAll(BRACKET_VALUE_RE)) {
      violations.gate2.push({ file: rel, line: lineNumberAt(content, m.index), snippet: m[0] });
    }
    for (const m of content.matchAll(RAW_FONT_SIZE_RE)) {
      violations.gate3.push({ file: rel, line: lineNumberAt(content, m.index), snippet: m[0] });
    }
  }

  const tokenLayer = readFileSync(CSS_PATH, "utf8");
  for (const m of tokenLayer.matchAll(LEGACY_HSL_VAR_RE)) {
    violations.gate4.push({
      file: relPosix(CSS_PATH),
      line: lineNumberAt(tokenLayer, m.index),
      snippet: m[0],
    });
  }

  const total = Object.values(violations).reduce((sum, list) => sum + list.length, 0);
  console.log("CBLIR check-token-gates summary");
  console.log(`  Files scanned:                  ${scanned}`);
  console.log(`  Gate 1 (color literals):        ${violations.gate1.length === 0 ? "CLEAN" : `${violations.gate1.length} violation(s)`}`);
  console.log(`  Gate 2 (arbitrary brackets):    ${violations.gate2.length === 0 ? "CLEAN" : `${violations.gate2.length} violation(s)`}`);
  console.log(`  Gate 3 (raw font-size):         ${violations.gate3.length === 0 ? "CLEAN" : `${violations.gate3.length} violation(s)`}`);
  console.log(`  Gate 4 (legacy hsl(var())):     ${violations.gate4.length === 0 ? "CLEAN" : `${violations.gate4.length} violation(s)`}`);

  if (total > 0) {
    console.log("\nViolations:");
    for (const [gate, list] of Object.entries(violations)) {
      if (!list.length) continue;
      console.log(`── ${gate} ──`);
      for (const v of list) console.log(`  ${v.file}:${v.line}  ${v.snippet}`);
    }
    process.exitCode = 1;
    return;
  }

  console.log("\nAll gates clean.");
}

main();
