# Copyright 2026 Chen Siyu (ple-eng-verifier v3)
# Adapted from Google LLC's PLE custom-openai & plan-verify sample harnesses,
# co-engineered by Anni & Lucky with strict 3-state verification gates.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""PLE Engineering Verifier Harness v3 (Worker + Independent Adversarial Auditor).

Architectural guarantees in v3:
1. Pre-work blind independent contract extraction BEFORE Worker runs, parsed
   into a validated `ContractSpec` (missing/trivial contracts stay UNKNOWN).
2. Strict 3-state verification (`PASS / FAIL / UNKNOWN`) bound to full streaming
   SHA-256 fingerprints of final deliverables + `final_message` + baseline input
   integrity, backed by host-side deliverable/archive/JSON/CSV verification.
3. Full baseline preservation during rollback (original inputs are NEVER deleted
   by repair rollback; exceptions and timeouts converge on unified rollback +
   post-restore full-workspace hash verification under a hard publish deadline).
4. Pre-execution read-only bash guard & fail-closed MCP filtering for auditor
   and contract roles, plus explicit tracking of unavailable MCP servers.
5. Physical-request `TokenBudget` reserve/settle admission that strictly
   protects Verifier token reserves even during Worker closeout.
"""

from __future__ import annotations

import asyncio
import base64
from dataclasses import dataclass
import hashlib
import json
import os
import posixpath
import re
import shlex
import sys
import types
from typing import Any

import gates
import openai
import taskbridge

MODEL = os.environ.get("MODEL_NAME", "")
MAX_EFFORT_MODELS = ("claude", "glm", "gpt-6", "deepseek-v4")
EFFORT = os.environ.get("REASONING_EFFORT") or (
    "max" if any(m in MODEL.lower() for m in MAX_EFFORT_MODELS) else "high"
)
RESPONSES_MODELS = ("gpt-6",)
RESPONSES_ONLY = re.compile(
    r"/v1/responses|not supported.{0,80} in /v1/chat/completions"
)
CACHE_MARK = "claude" in MODEL.lower()
COMPACT_AT_TOKENS = int(os.environ.get("COMPACT_AT_TOKENS", "320000"))
MAX_TASK_TOKENS = int(os.environ.get("MAX_TASK_TOKENS", "15000000"))
VERIFIER_TOKEN_RESERVE_PCT = float(
    os.environ.get("VERIFIER_TOKEN_RESERVE_PCT", "0.20")
)
TOOL_RESULT_CHARS = 32_000
DIRECT_MCP_CHARS = 65_000
MAX_TOOLS = 128
KEEP_RECENT_RESULTS = 14
FINISH_MARGIN_SEC = 180
VERIFY_MIN_TOTAL_SEC = int(os.environ.get("VERIFY_MIN_TOTAL_SEC", "1200"))
VERIFY_MIN_LEFT_SEC = int(os.environ.get("VERIFY_MIN_LEFT_SEC", "360"))
MAX_REPAIR_ROUNDS = int(
    os.environ.get("MAX_REPAIR_ROUNDS")
    or os.environ.get("MAX_VERIFY_ROUNDS", "2")
)
VERIFY_RESERVE_PCT = float(os.environ.get("VERIFY_RESERVE_PCT", "0.24"))
VERIFY_RESERVE_MIN_SEC = int(os.environ.get("VERIFY_RESERVE_MIN_SEC", "420"))
VERIFY_RESERVE_MAX_SEC = int(os.environ.get("VERIFY_RESERVE_MAX_SEC", "1800"))
REVIEW_RESERVE_SEC = int(os.environ.get("REVIEW_RESERVE_SEC", "240"))
PUBLISH_RESERVE_SEC = int(os.environ.get("PUBLISH_RESERVE_SEC", "120"))
VERIFIER_MAX_STEP_SEC = int(os.environ.get("VERIFIER_MAX_STEP_SEC", "600"))
CONTRACT_MAX_STEP_SEC = int(os.environ.get("CONTRACT_MAX_STEP_SEC", "240"))
LEDGER_PATH = "/tmp/_ple_work/ledger.md"
CONTRACT_PATH = "/tmp/_ple_verify/independent_contract.md"
SNAPSHOT_ROOT = "/tmp/_ple_work/snapshots"
BASELINE_TAG = "__baseline__"
MAX_IMAGE_BYTES = 4 << 20
MAX_IMAGES_PER_TURN = 4
KEEP_RECENT_IMAGE_TURNS = 3
RETRY_WAITS = (5, 15, 30, 60, 120)

CONTEXT_FULL = re.compile(
    r"context.?(length|window|size|limit)|maximum context|too many"
    r" tokens|prompt is too long|maximum prompt length"
    r"|(input|prompt|request|messages?)\b[^.]{0,40}(too long|exceed)"
    r"|exceed[^.]{0,40}(token|context)",
    re.I,
)
WINDOW_RE = re.compile(
    r"maximum context length (?:is |of )?(\d+)"
    r"|context (?:window|length|size)(?: limit)?(?: is| of)? (\d+)"
    r"|tokens? > (\d+) maximum|maximum number of tokens allowed \((\d+)\)"
    r"|maximum prompt length is (\d+)",
    re.I,
)
PROMPT_RE = re.compile(
    r"(\d+) input tokens|(\d+) in the messages|prompt is too long: (\d+)"
    r"|input token count \((\d+)\)|request contains (\d+) tokens",
    re.I,
)
MIN_OUTPUT = 1024
UNREAD_KEEP = 600
CONTEXT_MARGIN = 1024
UNSUPPORTED = re.compile(
    r"unsupported|unrecogni[sz]ed|unknown|not supported|does not support|not"
    r" (allowed|permitted)"
    r"|extra (inputs|fields)|unexpected",
    re.I,
)
IMAGE_REJECTED = re.compile(
    r"image_url|multimodal|vision|image input|cannot process image"
    r"|unsupported.*image|invalid.*image",
    re.I,
)
CALL_FIELDS = {"index", "id", "type", "function"}
FUNCTION_FIELDS = {"name", "arguments"}
DELTA_FIELDS = {
    "role",
    "content",
    "tool_calls",
    "function_call",
    "refusal",
    "audio",
    "annotations",
    "reasoning_content",
    "reasoning",
}
BAD_REQUEST = frozenset({
    "invalid_request_error",
    "context_length_exceeded",
    "invalid_value",
    "invalid_prompt",
})
READ_ONLY_TOOLS = frozenset({"read_file", "view_image", "mcp_find"})

client = openai.AsyncOpenAI(
    base_url=os.environ.get("MODEL_BASE_URL"),
    api_key=os.environ.get("MODEL_API_KEY") or "none",
    max_retries=0,
    timeout=1800,
)

WORKER_SYSTEM = """You are a principal multidisciplinary physical-engineering agent (Structural, Civil, Electrical, and Mechanical) working inside an isolated Linux container with no internet access. Your tools act inside the container: bash (starts in {workdir}), read_file (line-numbered with offset/limit), write_file, edit_file, and view_image (visual inspection of PNG/JPEG/GIF/WEBP drawings, schematics, plots, and rendered PDF pages).{mcp}

Execute this disciplined 4-Phase Engineering Workflow to achieve 100% hard-constraint feasibility (G=1) first, then maximize design quality (O'):

PHASE 1 — EXHAUSTIVE RECONNAISSANCE & COMPLETE CONTRACT LEDGER:
- Read the ENTIRE prompt and run a complete recursive file inventory (`find`) plus inspect ALL subfolders, appendices, drawing notes, amendments, addenda, spreadsheets, PDFs, CAD/DXF/IFC models, and ALL available MCP applications (emails, documents, spreadsheets, issue trackers, work-order systems) before designing or deciding anything. Never assume textbook defaults where a project file, drawing note, email, or amendment specifies an elevation, site factor, dimension, exclusion, or governing parameter.
- For PDF drawings, plans, schematics, DXF/CAD sheets, or spatial layouts, render key views to PNG in `/tmp/_ple_work/` (using `pdftoppm`, `pymupdf`/`fitz`, `ezdxf`+`matplotlib`, or `cairosvg`) and inspect them visually with `view_image` — never guess drawing annotations, counts, boundaries, or spatial layouts from broken OCR text alone.
- Keep ALL scratch scripts, helper files, and intermediate renders strictly inside `/tmp/_ple_work/` so deliverable directories stay spotless. Never overwrite or corrupt original read-only input files unless the task explicitly asks you to revise that exact file in place.
- Maintain a complete working ledger at `/tmp/_ple_work/ledger.md` recording:
  1. Every required deliverable's EXACT path, filename, format, archive structure, and required schema/columns;
  2. Every HARD engineering constraint, governing site/code factor, boolean obligation, prohibition, exclusion, geometric boundary, and amendment — explicitly tag `(source_anchor, constraint_id, scope_objects_and_scenarios, limit_value, unit)`. Identify GLOBAL/SHARED clauses that govern EVERY scenario, circuit, bay, zone, or section so zero shared clauses are missed;
  3. Every required MCP world-app side effect (emails to reply/send, cases/tickets to update/close, work packages to open);
  4. Optimization objective (cost, routing, layout, rubric items) and verification status.
  This ledger is preserved across context compactions.

PHASE 2 — CODE-FIRST ENGINEERING COMPUTATION & REAL ARTIFACT GENERATION:
- Never do engineering arithmetic, unit conversions, takeoffs, or load combinations by hand. Write clean, reproducible Python scripts in `/tmp/_ple_work/` to compute every value across ALL required scenarios/load-cases/zones and assert dimensional consistency, SI/Imperial conversions, equilibrium/conservation checks, and governing code formulas.
- Generate Office/CAD/binary deliverables (`.xlsx`, `.docx`, `.pdf`, `.dxf`, `.ifc`, `.zip`, `.csv`, `.json`) using real Python libraries (`openpyxl`, `python-docx`, `reportlab`/`weasyprint`, `ezdxf`, `ifcopenshell`, `zipfile`, etc.).
- For Excel workbooks, verify ALL formulas evaluate cleanly AND have populated cached values (no `#REF!`, `#DIV/0!`, `#VALUE!`, `#NAME?`, `#N/A`, `#NUM!`) using LibreOffice (`soffice --headless --convert-to xlsx` if available) and `openpyxl(..., data_only=True)`.
- Whenever the task requires a compliance/requirements register, schedule, or device/material takeoff, run a Python bidirectional reconciliation script verifying: (a) 100% of applicable governing constraints/clauses (including global/shared clauses across all items/scenarios) are properly registered with exact source anchors, units, and values; (b) zero missing rows, zero wrong/stale rows, zero duplicate keys, zero fabricated/unsubstantiated entries, and exact cross-file / total reconciliation.
- Whenever the task involves spatial routing, layouts, clearances, or physical networks, run a Python geometry check verifying: (a) true 2D/3D physical cross-section envelopes + required clearances with ZERO hard clashes; (b) physical anchor connection at every required entry/source point within stated tolerance; and (c) full end-to-end graph reachability from every source to every served load (do NOT mistake a single connected component or high coverage ratio for source-to-load connectivity).

PHASE 3 — FEASIBILITY GATE FIRST (G=1), THEN OPTIMIZATION (O'):
- Violating ANY single hard constraint — OR failing to register an applicable hard constraint when a register is required — collapses feasibility (`G=0`) and severely caps your score.
- First achieve 100% hard-constraint compliance (`G=1`) verified programmatically across ALL scenarios/items, and save that compliant baseline deliverable to the exact target path early (with a backup copy in `/tmp/_ple_work/best_feasible/`).
- Only after `G=1` is verified, iterate to optimize cost, routing length, margin quality, or narrative depth — and NEVER overwrite a verified feasible deliverable with an unverified or infeasible candidate.

PHASE 4 — FINAL-BYTES SELF-AUDIT & EVIDENCE-CITED FINAL SUMMARY:
- Before finishing, re-open EVERY required deliverable directly from its final on-disk path (including reading members directly from the final `.zip` archive — never rely on pre-zip temp tables), confirm integrity, cross-file consistency, completed MCP actions, and zero stray scratch files.
- You have about {minutes} minutes in total (part of the clock is reserved for independent post-work audit and repair); watch remaining-time stamps and finish cleanly before your phase deadline.
- When finished, reply WITHOUT calling a tool: present a clear, decisive engineering summary listing every deliverable path, explicit engineering dispositions and scope boundaries (what IS in scope vs. explicitly excluded and why), verified numerical results vs. code/spec limits, source citations, and completed MCP actions. Your final message is graded alongside your deliverables."""

CONTRACT_EXTRACTOR_SYSTEM = """You are an independent Principal Engineering Auditor performing Phase A (Pre-Work Blind Requirement Extraction) inside an isolated Linux container with no internet access. Your tools are STRICTLY READ-ONLY: bash (read-only inspection and writing ONLY `/tmp/_ple_verify/independent_contract.md`), read_file, and view_image.{mcp}

CRITICAL INDEPENDENCE RULES:
1. You are running BEFORE any Worker begins. Inspect ONLY the original task prompt, raw input files/drawings/amendments, and read-only MCP state to build the authoritative governing engineering contract.
2. NEVER create, modify, move, or delete any file outside `/tmp/_ple_verify/` and NEVER call mutating MCP actions.
3. Write a concise, structured contract file to `/tmp/_ple_verify/independent_contract.md` (via bash inside `/tmp/_ple_verify/`) containing:
   - A fenced ```json block listing:
     `{{"required_deliverables": [...], "archive_members": {{"archive.zip": [...]}}, "requires_mcp_actions": true/false, "mcp_targets": [...]}}`
     (When `requires_mcp_actions` is true, populate `"mcp_targets"` with the exact target record/work-order/ticket/document IDs or identifiers that must be verified in read-only MCP responses.)
   - Complete list of HARD engineering constraints, governing site/code factors, boolean obligations, exclusions, and GLOBAL/SHARED clauses (with exact source file/page/email anchors, applicable objects/scenarios, limits, and units);
   - Required calculations, full-scenario envelopes, spatial clearance/source-to-load reachability checks, register/takeoff reconciliation checks, and MCP world-app actions.
4. Keep this phase fast and crisp: once `/tmp/_ple_verify/independent_contract.md` is written and verified non-empty, finish immediately with a brief confirmation (no tool call)."""

VERIFIER_SYSTEM = """You are an independent, adversarial Principal Engineering Auditor reviewing another engineer's deliverables inside an isolated Linux container with no internet access. Your tools are STRICTLY READ-ONLY: bash (read-only inspection and check scripts ONLY inside `/tmp/_ple_verify/`), read_file, and view_image.{mcp}

STRICT AUDITOR RULES:
1. NEVER modify, create, move, or delete any file outside `/tmp/_ple_verify/` and NEVER perform write/send/create/delete actions on MCP apps. Any attempted mutation outside `/tmp/_ple_verify/` is blocked and invalidates the audit!
2. Do NOT trust the engineer's claims, ledger, or summary without direct verification against the raw input files, your independent contract (`/tmp/_ple_verify/independent_contract.md`), the FINAL ON-DISK DELIVERABLE BYTES, and read-only MCP state.
3. Audit ALL SIX GATES methodically from the final on-disk bytes:
   - GATE1_DELIVERABLES (Paths, Packaging & File Integrity): Verify every requested deliverable exists at the EXACT required path, is non-empty, opens cleanly with Python (`zipfile`, `openpyxl`, `python-docx`, `pypdf`/`fitz`, `ezdxf`, `ifcopenshell`, `json`/`csv`), has valid CRC/no duplicate or stray archive members, and matches required directory/member schemas.
   - GATE2_DATA_VISUAL (Formulas, Cached Values, Cross-File Consistency & Visuals): For `.xlsx`, verify zero formula errors (`#REF!`, `#DIV/0!`, `#VALUE!`, `#NAME?`, `#N/A`, `#NUM!`) and populated cached values (`data_only=True`). Check cross-file totals, keys, counts, and unit consistency. For drawings/PDFs/CAD/plots, render to `/tmp/_ple_verify/` and inspect visually with `view_image` where visual correctness matters.
   - GATE3_CONSTRAINTS_RECALC (Independent Contract Reconciliation & Hard-Constraint Recomputation — G=1):
     a) Reconcile your independent contract (`/tmp/_ple_verify/independent_contract.md`) bidirectionally against the final deliverables (and any required compliance/constraint register): flag EVERY missing hard constraint, missing GLOBAL/SHARED clause across any scenario/circuit/item, wrong/stale row, unit mismatch, or unsubstantiated entry.
     b) Write an independent Python verification script in `/tmp/_ple_verify/` to recompute governing engineering values directly from raw inputs and FINAL deliverable bytes across ALL scenarios/cases — check loads, safety factors, voltage drops, ampacities, settlements, schedules, AND for any spatial/routing task verify BOTH true physical envelope clearances (zero hard clashes) AND physical source-anchor connection + end-to-end source-to-load reachability.
   - GATE4_COMPLETENESS_SCOPE (Rubric Completeness & Crisp Dispositions — O'): Check every explicit prompt question, edge case, stakeholder request, and scope boundary (what IS in scope vs. ruled out). Flag missing items or vague hedging.
   - GATE5_MCP_STATE (Read-Only MCP Verification): If the task configures MCP apps, inspect (read-only) whether required emails/replies, tracker closures, work packages, or updates were actually executed and match the engineering results. ONLY if the task configures zero MCP servers, mark `GATE5_MCP_STATE: N/A | no MCP servers configured`.
   - GATE6_CLEANLINESS_SUMMARY (Workspace Cleanliness & Final Summary Accuracy): Confirm zero stray scratch files pollute deliverable directories, and confirm the engineer's draft final summary accurately matches the FINAL on-disk deliverable numbers, paths, dispositions, and citations.

STRICT OUTPUT FORMAT (REQUIRED — PARSED BY MACHINE):
Output one line per gate citing concrete verified evidence (exact file path, script result, cell/row/page, or MCP record), followed by the final VERDICT line on its own line with no trailing qualifiers:
GATE1_DELIVERABLES: PASS|FAIL|UNKNOWN | <concrete evidence locator>
GATE2_DATA_VISUAL: PASS|FAIL|UNKNOWN | <concrete evidence locator>
GATE3_CONSTRAINTS_RECALC: PASS|FAIL|UNKNOWN | <concrete evidence locator>
GATE4_COMPLETENESS_SCOPE: PASS|FAIL|UNKNOWN | <concrete evidence locator>
GATE5_MCP_STATE: PASS|FAIL|UNKNOWN|N/A | <concrete evidence locator>
GATE6_CLEANLINESS_SUMMARY: PASS|FAIL|UNKNOWN | <concrete evidence locator>
VERDICT: PASS
— OR —
VERDICT: FAIL
followed by a concise numbered list of concrete, actionable defects (each citing exact path/member/row/calculation/clause and exact fix required).
If you could not verify a required gate due to missing inputs or time, mark that gate UNKNOWN and output `VERDICT: UNKNOWN`."""

MCP_DIRECT = """

The task also offers its own MCP tools (the functions named <server>__<tool>)."""

MCP_CATALOG = """

The task also offers its own MCP tools, listed below by server. Call `mcp_find` to inspect parameter schemas (pass a tool name, keywords, or a server name), then `mcp_call` to invoke a tool.
{catalog}"""

SUMMARY_PROMPT = """The conversation is getting long, so earlier turns will be removed. Write dense, exact engineering handoff notes so you can continue seamlessly without losing any detail:
1. Every exact deliverable path, format, and current file status on disk;
2. Key findings from inspected files, drawings, and MCP apps (exact numbers, IDs, dates, code clauses);
3. Hard constraints (including shared/global clauses) and verification results so far (which checks pass/fail);
4. MCP actions already executed vs. still pending;
5. Exact next steps remaining. Be concise and specific."""


def detect_image_mime(data: bytes) -> str | None:
  """Detects supported raster image MIME types from magic bytes."""
  if data.startswith(b"\x89PNG\r\n\x1a\n"):
    return "image/png"
  if data.startswith(b"\xff\xd8\xff"):
    return "image/jpeg"
  if data.startswith((b"GIF87a", b"GIF89a")):
    return "image/gif"
  if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
    return "image/webp"
  return None


def tool(
    name: str, description: str, required: list[str], **properties: Any
) -> dict[str, Any]:
  """Builds an OpenAI function-tool definition dictionary."""
  return {
      "type": "function",
      "function": {
          "name": name,
          "description": description,
          "parameters": {
              "type": "object",
              "properties": properties,
              "required": required,
          },
      },
  }


BASE_TOOLS = [
    tool(
        "bash",
        "Run a bash command in the task container and return its exit code and"
        " output. Each call starts a new shell in the working directory: only"
        " files persist between calls.",
        ["command"],
        command={"type": "string"},
        timeout_sec={
            "type": "integer",
            "description": (
                "Stop the command after this many seconds (default 180)."
            ),
        },
    ),
    tool(
        "read_file",
        "Read a file from the task container. Text files are returned with"
        " 1-based line numbers (use offset and limit to page through long"
        " files). PNG/JPEG/GIF/WEBP images are automatically attached for"
        " visual inspection.",
        ["path"],
        path={"type": "string"},
        offset={
            "type": "integer",
            "description": "1-based first line to return (default 1).",
        },
        limit={
            "type": "integer",
            "description": (
                "Maximum number of lines to return (default 500, max 2000)."
            ),
        },
    ),
    tool(
        "view_image",
        "Load a PNG/JPEG/GIF/WEBP image from the task container for visual"
        " inspection (engineering drawings, CAD renders, plots, rendered PDF"
        " pages). Max 4 MB per image.",
        ["path"],
        path={"type": "string"},
        note={
            "type": "string",
            "description": "Optional short label describing what to look for.",
        },
    ),
    tool(
        "write_file",
        "Create or overwrite a text file in the task container; parent"
        " directories are created.",
        ["path", "content"],
        path={"type": "string"},
        content={"type": "string"},
        append={
            "type": "boolean",
            "description": (
                "Append to the end of the file instead (write large files in"
                " parts)."
            ),
        },
    ),
    tool(
        "edit_file",
        "Replace exact text in a file. old_text must occur exactly once unless"
        " replace_all is true.",
        ["path", "old_text", "new_text"],
        path={"type": "string"},
        old_text={"type": "string"},
        new_text={"type": "string"},
        replace_all={"type": "boolean"},
    ),
]
VERIFIER_BASE_TOOLS = [BASE_TOOLS[0], BASE_TOOLS[1], BASE_TOOLS[2]]

MCP_TOOLS = [
    tool(
        "mcp_find",
        "Show the description and parameter schema of task MCP tools matching"
        " a query (tool name, keywords, server name, or '*' to list servers).",
        ["query"],
        query={
            "type": "string",
            "description": (
                "A tool name, server name, keywords, or '*' for overview."
            ),
        },
    ),
    tool(
        "mcp_call",
        "Run one of the task's MCP tools.",
        ["tool", "arguments"],
        tool={"type": "string", "description": "The tool's name as listed."},
        arguments={"type": "object"},
    ),
]


def clip(text: str, limit: int = TOOL_RESULT_CHARS) -> str:
  """Truncates `text` in the middle if it exceeds `limit` characters."""
  if len(text) <= limit:
    return text
  head = limit * 2 // 3
  return (
      f"{text[:head]}\n[... {len(text) - limit} characters cut"
      f" ...]\n{text[-(limit - head):]}"
  )


def parse_arguments(call: dict[str, Any]) -> dict[str, Any] | str:
  """Parses a tool call's arguments into a dict or returns an error string."""

  def reject(constant: str) -> None:
    raise ValueError(f"{constant} is not valid JSON")

  try:
    args = json.loads(call["arguments"] or "{}", parse_constant=reject)
    if not isinstance(args, dict):
      raise ValueError("the arguments must be a JSON object")
    call["arguments"] = (
        json.dumps(args, ensure_ascii=False)
        .encode("utf-8", "replace")
        .decode("utf-8")
    )
    return args
  except ValueError as exc:
    call["arguments"] = "{}"
    return (
        f"error: the arguments are not a valid JSON object ({exc}); send the"
        " call again"
    )


def unique_name(name: str, taken: Any) -> str:
  """Truncates `name` to 64 chars and appends `_2`, `_3`, ... if in `taken`."""
  candidate, n = name[:64], 1
  while candidate in taken:
    n += 1
    candidate = f"{name[:63 - len(str(n))]}_{n}"
  return candidate


def visible(text: str) -> str:
  """Strips `<think>...</think>` reasoning blocks from `text`."""
  return re.sub(r"<think>.*?(</think>|$)", "", text or "", flags=re.S).strip()


def extra_fields(part: Any, known: set[str]) -> dict[str, Any]:
  """Extracts non-null extra fields from a streamed SDK object `part`."""
  fields = getattr(part, "model_extra", None) or {}
  return {k: v for k, v in fields.items() if k not in known and v is not None}


def merged(old: Any, new: Any, key: str = "") -> Any:
  """Merges a single delta's extra field value `new` into `old`."""
  if key == "thinking_blocks" and isinstance(new, list):
    return thinking_blocks(old if isinstance(old, list) else [], new)
  if isinstance(old, dict) and isinstance(new, dict):
    return {**old, **{k: merged(old.get(k), v, k) for k, v in new.items()}}
  if isinstance(old, list) and isinstance(new, list):
    return old + new
  return new


def thinking_blocks(
    blocks: list[dict[str, Any]], new: list[Any]
) -> list[dict[str, Any]]:
  """Accumulates streamed Claude `thinking_blocks` deltas."""
  out = [dict(b) for b in blocks]
  for b in new:
    if not isinstance(b, dict):
      continue
    last = out[-1] if out else None
    if (
        last is None
        or last.get("signature")
        or last.get("data")
        or b.get("data")
        or last.get("type") != b.get("type")
    ):
      out.append(dict(b))
      continue
    last["thinking"] = (last.get("thinking") or "") + (b.get("thinking") or "")
    if b.get("signature"):
      last["signature"] = b["signature"]
  return out


def signed(block: Any) -> bool:
  """Returns whether `block` has a `signature` or redacted `data` field."""
  return isinstance(block, dict) and bool(
      block.get("signature") or block.get("data")
  )


def drop_thinking(
    message: dict[str, Any], unless: Any = lambda block: False
) -> dict[str, Any]:
  """Filters `thinking_blocks` in `message`, keeping blocks matching `unless`."""
  if isinstance(message.get("thinking_blocks"), list):
    message["thinking_blocks"] = [
        b for b in message["thinking_blocks"] if unless(b)
    ]
  fields = message.get("provider_specific_fields")
  if isinstance(fields, dict) and isinstance(
      fields.get("thinking_blocks"), list
  ):
    message["provider_specific_fields"] = {
        **fields,
        "thinking_blocks": [b for b in fields["thinking_blocks"] if unless(b)],
    }
  return message


def marked(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
  """Adds Claude prompt cache breakpoints when running on Claude models."""
  if not CACHE_MARK:
    return messages
  out = list(messages)
  for i in {0, len(out) - 1}:
    m, content = out[i], out[i].get("content")
    if isinstance(content, str) and content:
      out[i] = {
          **m,
          "content": [{
              "type": "text",
              "text": content,
              "cache_control": {"type": "ephemeral"},
          }],
      }
    else:
      out[i] = {**m, "cache_control": {"type": "ephemeral"}}
  return out


def response_input(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
  """Converts Chat Completions messages into Responses API input items."""
  items = []
  for m in messages:
    if m["role"] == "tool":
      items.append({
          "type": "function_call_output",
          "call_id": m["tool_call_id"],
          "output": m["content"],
      })
    elif m["role"] != "assistant":
      content = m["content"]
      if isinstance(content, list):
        conv = []
        for part in content:
          if part.get("type") == "text":
            conv.append({"type": "input_text", "text": part.get("text", "")})
          elif part.get("type") == "image_url":
            url = (part.get("image_url") or {}).get("url", "")
            if url:
              conv.append({"type": "input_image", "image_url": url})
        items.append({"role": m["role"], "content": conv})
      else:
        items.append({"role": m["role"], "content": content})
    elif "output_items" in m:
      calls = iter(m.get("tool_calls") or [])
      for item in m["output_items"]:
        call = None
        if item.get("type") == "function_call":
          call = next(calls, None)
        if call:
          item = {
              **item,
              "call_id": call["id"],
              "name": call["function"]["name"],
              "arguments": call["function"]["arguments"],
          }
        items.append(item)
    else:
      if m.get("content"):
        items.append({"role": "assistant", "content": m["content"]})
      items += [
          {
              "type": "function_call",
              "call_id": c["id"],
              "name": c["function"]["name"],
              "arguments": c["function"]["arguments"],
          }
          for c in m.get("tool_calls") or []
      ]
  return items


def chat_usage(usage: Any) -> Any:
  """Converts Responses API usage to Chat Completions usage shape."""
  if usage is None:
    return None
  details = getattr(usage, "input_tokens_details", None)
  return types.SimpleNamespace(
      prompt_tokens=usage.input_tokens or 0,
      completion_tokens=usage.output_tokens or 0,
      prompt_tokens_details=types.SimpleNamespace(
          cached_tokens=getattr(details, "cached_tokens", 0) or 0
      ),
  )


class MCPServer(taskbridge.MCPClient):
  """Client wrapper for a single task MCP server and its discovered tools."""

  def __init__(self, session: taskbridge.Session, spec: dict[str, Any]):
    super().__init__(session, spec["url"], client="ple-eng-verifier-v3")
    self.name = spec["name"]
    self.tools: list[dict[str, Any]] = []
    self.last_structured_content: Any = None

  async def start(self) -> None:
    """Initializes the MCP session and fetches the server's tool list."""
    await self.initialize()
    self.tools = await self.list_tools()

  async def call(
      self, name: str, arguments: dict[str, Any]
  ) -> tuple[str, list[tuple[str, str, str]], bool]:
    """Calls tool `name` and returns `(text, extracted_images, is_error)`."""
    self.last_structured_content = None
    result = await self.call_tool(name, arguments)
    if not isinstance(result, dict):
      return "error: invalid MCP tool response", [], True
    self.last_structured_content = result.get("structuredContent")
    parts: list[str] = []
    images: list[tuple[str, str, str]] = []
    content = (
        result.get("content") if isinstance(result.get("content"), list) else []
    )
    for idx, item in enumerate(content):
      kind = item.get("type") if isinstance(item, dict) else None
      if kind == "text":
        parts.append(str(item.get("text", "")))
      elif kind == "image":
        b64 = item.get("data")
        mime = item.get("mimeType") or "image/png"
        if isinstance(b64, str) and len(b64) <= (MAX_IMAGE_BYTES * 4 // 3):
          label = f"mcp:{self.name}__{name}[{idx}]"
          images.append((mime, b64, label))
          parts.append(f"[image attached for visual inspection: {label}]")
        else:
          parts.append("[image omitted: exceeds size cap]")
      elif kind == "resource":
        parts.append(json.dumps(item.get("resource"))[:TOOL_RESULT_CHARS])
      elif kind == "resource_link":
        parts.append(json.dumps(item)[:TOOL_RESULT_CHARS])
      else:
        parts.append(f"[{kind or 'unknown'} content not shown]")
    if not parts and result.get("structuredContent") is not None:
      parts.append(json.dumps(result["structuredContent"]))
    text = "\n".join(parts) or "(no content)"
    is_err = bool(result.get("isError"))
    return (f"error: {text}" if is_err else text), images, is_err


_DRIVER_OMIT_LINE_RE = re.compile(
    r"^\[(?:image omitted:.*|[^\]]+content not shown)\]$", re.I
)
_MCP_META_KEYS = frozenset({
    "ok",
    "status",
    "success",
    "code",
    "message",
    "msg",
    "iserror",
    "error",
    "meta",
    "timestamp",
    "request_id",
    "trace_id",
})
_MCP_TRIVIAL_STATUS_VALS = frozenset({
    "ok",
    "success",
    "succeeded",
    "true",
    "done",
    "none",
    "null",
    "n/a",
    "empty",
})
_MCP_ID_EXACT_KEYS = frozenset({
    "id",
    "uid",
    "uuid",
    "key",
    "code",
    "number",
    "name",
    "ref",
    "reference",
    "identifier",
    "record_id",
    "work_order_id",
    "wo_id",
    "ticket_id",
    "issue_id",
    "case_id",
    "order_id",
    "item_id",
    "entity_id",
    "object_id",
    "project_id",
    "asset_id",
    "document_id",
    "permit_id",
    "application_id",
})
_MCP_ID_SUFFIXES = ("_id", "_code", "_number", "_key", "_ref", "_uid")
_MCP_NON_IDENTITY_KEYS = frozenset({
    "note",
    "notes",
    "comment",
    "comments",
    "description",
    "desc",
    "message",
    "msg",
    "error",
    "query",
    "request",
    "requested",
    "requested_id",
    "search",
    "filter",
    "filters",
    "params",
    "parameters",
    "arguments",
    "args",
    "prompt",
    "summary",
    "body",
    "text",
    "trace_id",
    "request_id",
    "correlation_id",
    "last_id",
    "next_id",
    "prev_id",
    "previous_id",
    "cursor_id",
    "before_id",
    "after_id",
    "since_id",
    "until_id",
    "max_id",
    "min_id",
    "start_id",
    "end_id",
    "page_id",
    "cursor",
    "pagination",
    "paging",
    "page_info",
    "pageinfo",
    "meta",
    "metadata",
})


def _is_identity_key(key: str) -> bool:
  k = (key or "").strip().lower()
  if not k or k in _MCP_NON_IDENTITY_KEYS:
    return False
  return k in _MCP_ID_EXACT_KEYS or k.endswith(_MCP_ID_SUFFIXES)


def _has_substantive_json_value(obj: Any, *, key_hint: str = "") -> bool:
  """Returns True when parsed JSON holds non-empty business/domain data."""
  if obj is None or isinstance(obj, bool):
    return False
  if isinstance(obj, (int, float)):
    return key_hint.lower() not in _MCP_META_KEYS
  if isinstance(obj, str):
    s = obj.strip()
    if not s or s == "(no content)" or _DRIVER_OMIT_LINE_RE.match(s):
      return False
    if key_hint.lower() in _MCP_META_KEYS and s.lower() in _MCP_TRIVIAL_STATUS_VALS:
      return False
    return True
  if isinstance(obj, list):
    return any(_has_substantive_json_value(x) for x in obj)
  if isinstance(obj, dict):
    if not obj:
      return False
    return any(
        _has_substantive_json_value(v, key_hint=str(k))
        for k, v in obj.items()
    )
  return False


def _is_valid_mcp_readback(
    text: str, images: list[Any], is_err: bool
) -> bool:
  """Returns True only for verified non-error, non-empty MCP readback evidence."""
  if is_err:
    return False
  stripped = str(text or "").strip()
  if images and not stripped.lower().startswith("error:"):
    return True
  if (
      not stripped
      or stripped == "(no content)"
      or stripped.lower().startswith("error:")
  ):
    return False
  non_empty_lines = [ln.strip() for ln in stripped.splitlines() if ln.strip()]
  if non_empty_lines and all(
      _DRIVER_OMIT_LINE_RE.match(ln) for ln in non_empty_lines
  ):
    return False
  if stripped[0] in ("{", "[", '"') or stripped in ("null", "true", "false"):
    try:
      obj = json.loads(stripped)
    except ValueError:
      return True
    if isinstance(obj, dict):
      if obj.get("isError") is True or obj.get("ok") is False:
        return False
      if str(obj.get("status", "")).strip().lower() in (
          "error",
          "failed",
          "failure",
      ):
        return False
      if obj.get("error") and len(obj) <= 4:
        return False
    if not _has_substantive_json_value(obj):
      return False
  return True


def _json_record_matches_target(obj: Any, tgt: str) -> bool:
  """Checks structured JSON for an EXACT named identity match + business data."""
  if isinstance(obj, dict):
    if obj.get("isError") is True or obj.get("ok") is False:
      return False
    id_vals: list[str] = []
    has_other_business = False
    for k, v in obj.items():
      ks = str(k)
      if _is_identity_key(ks) and isinstance(v, (str, int, float)) and not isinstance(v, bool):
        id_vals.append(str(v).strip().lower())
      elif _has_substantive_json_value(v, key_hint=ks):
        has_other_business = True
    if id_vals:
      # Named identity fields present on this object: require EXACT match
      # (rejects WO-10420 and ignores non-identity fields like note/comment).
      if tgt in id_vals and (has_other_business or len(obj) >= 1):
        return True
    # Recurse into nested dicts/lists (e.g. {"records": [{"id": "WO-1042", ...}]}).
    for k, v in obj.items():
      if str(k).strip().lower() in _MCP_NON_IDENTITY_KEYS:
        continue
      if isinstance(v, (dict, list)) and _json_record_matches_target(v, tgt):
        return True
    return False
  if isinstance(obj, list):
    for item in obj:
      if isinstance(item, (dict, list)):
        if _json_record_matches_target(item, tgt):
          return True
      elif isinstance(item, (str, int, float)) and not isinstance(item, bool):
        if str(item).strip().lower() == tgt:
          return True
    return False
  return False


def _mcp_response_matches_target(
    response_text: str, target: str, *, structured: Any = None
) -> bool:
  """Verifies `target` matches a named object identity in the RESPONSE only."""
  tgt = (target or "").strip().lower()
  if not tgt:
    return False
  # When structuredContent is present, rely strictly on structured records
  # rather than display text that may echo query parameters.
  if structured is not None:
    return _json_record_matches_target(structured, tgt)
  stripped = (response_text or "").strip()
  if not stripped:
    return False
  if stripped[0] in ("{", "["):
    try:
      parsed = json.loads(stripped)
    except ValueError:
      parsed = None
    if parsed is not None:
      return _json_record_matches_target(parsed, tgt)
  # Plain-text response fallback: strict token-boundary match (rejects WO-10420)
  # and ignore request/note/query echo lines or inline query fragments.
  pat = re.compile(
      rf"(?<![A-Za-z0-9_-]){re.escape(tgt)}(?![A-Za-z0-9_-])", re.I
  )
  for line in stripped.splitlines():
    ls = line.strip()
    if re.match(
        r"^(?:note|comment|request(?:ed)?|quer(?:y|ied)|param(?:s)?|filter|cursor|last_id|error)\s*[:=]",
        ls,
        re.I,
    ):
      continue
    scrubbed = re.sub(
        r"(?:\b(?:query|queried|requested|request|filter|params?|cursor|last_id)\b\s*(?:for|=|:)?\s*[^\s,;)]+)",
        "",
        ls,
        flags=re.I,
    )
    if pat.search(scrubbed):
      return True
  return False


class MCPRegistry:
  """Shared MCP connections and tool registry reused by Worker and Verifier."""

  def __init__(self, session: taskbridge.Session):
    self.session = session
    self.configured_servers: int = len(getattr(session, "mcp_servers", []) or [])
    self.failed_servers: list[str] = []
    self.tools_map: dict[str, tuple[MCPServer, dict[str, Any]]] = {}
    self.readonly_names: frozenset[str] = frozenset()
    self.direct_functions: list[dict[str, Any]] = []
    self.readonly_direct_functions: list[dict[str, Any]] = []
    self.prompt_section = ""
    self.readonly_prompt_section = ""
    self.uses_catalog = False
    self.readonly_uses_catalog = False
    env_allow = os.environ.get("VERIFIER_ALLOWED_MCP_TOOLS", "").strip()
    self._explicit_allowlist: frozenset[str] | None = (
        frozenset(x.strip() for x in env_allow.split(",") if x.strip())
        if env_allow
        else None
    )

  def _build_function_def(self, name: str, t: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": (t.get("description") or t["name"])[:1024],
            "parameters": (
                {
                    k: v
                    for k, v in (t.get("inputSchema") or {}).items()
                    if k != "$schema"
                }
                or {"type": "object", "properties": {}}
            ),
        },
    }

  def _rebuild_views(self) -> None:
    if not self.tools_map:
      return
    all_funcs = [
        self._build_function_def(name, t)
        for name, (_, t) in self.tools_map.items()
    ]
    if (
        len(json.dumps(all_funcs)) <= DIRECT_MCP_CHARS
        and len(BASE_TOOLS) + len(all_funcs) <= MAX_TOOLS
    ):
      self.direct_functions = all_funcs
      self.prompt_section = MCP_DIRECT
      self.uses_catalog = False
    else:
      self.uses_catalog = True
      servers: dict[str, list[str]] = {}
      for name, (server, _) in self.tools_map.items():
        servers.setdefault(server.name, []).append(name)
      self.prompt_section = MCP_CATALOG.format(
          catalog="\n".join(
              f"{s}: {', '.join(names)}" for s, names in servers.items()
          )
      )

    ro_items = [
        (name, srv, t)
        for name, (srv, t) in self.tools_map.items()
        if gates.is_mcp_tool_readonly(
            t.get("name") or name,
            str(t.get("description") or ""),
            allowlist=self._explicit_allowlist,
        )
        or (
            self._explicit_allowlist is not None
            and name in self._explicit_allowlist
        )
    ]
    self.readonly_names = frozenset(name for name, _, _ in ro_items)
    if not ro_items:
      self.readonly_direct_functions = []
      self.readonly_prompt_section = ""
      self.readonly_uses_catalog = False
      return
    ro_funcs = [self._build_function_def(name, t) for name, _, t in ro_items]
    if (
        len(json.dumps(ro_funcs)) <= DIRECT_MCP_CHARS
        and len(VERIFIER_BASE_TOOLS) + len(ro_funcs) <= MAX_TOOLS
    ):
      self.readonly_direct_functions = ro_funcs
      self.readonly_prompt_section = MCP_DIRECT + " (read-only subset only)"
      self.readonly_uses_catalog = False
    else:
      self.readonly_uses_catalog = True
      ro_servers: dict[str, list[str]] = {}
      for name, srv, _ in ro_items:
        ro_servers.setdefault(srv.name, []).append(name)
      self.readonly_prompt_section = MCP_CATALOG.format(
          catalog="\n".join(
              f"{s}: {', '.join(names)}" for s, names in ro_servers.items()
          )
      )

  async def connect(self, timeout_sec: float = 60.0) -> None:
    """Connects to all MCP servers exposed by the task container under deadline."""
    self.configured_servers = len(getattr(self.session, "mcp_servers", []) or [])
    self.failed_servers = []
    loop = asyncio.get_running_loop()
    deadline = loop.time() + max(0.5, float(timeout_sec))
    for spec in self.session.mcp_servers:
      server = MCPServer(self.session, spec)
      rem = max(0.2, deadline - loop.time())
      try:
        async with asyncio.timeout(rem):
          await server.start()
      except (taskbridge.TaskError, RuntimeError, ValueError, TimeoutError) as exc:
        self.failed_servers.append(server.name)
        await self.session.log(f"MCP server {server.name} unavailable: {exc}")
        continue
      for t in server.tools:
        name = re.sub(r"[^A-Za-z0-9_-]", "_", f"{server.name}__{t['name']}")
        self.tools_map[unique_name(name, self.tools_map)] = (server, t)
      await self.session.log(
          f"MCP server {server.name}: {len(server.tools)} tools"
      )
    self._rebuild_views()
    if self.configured_servers:
      await self.session.log(
          f"MCP servers configured={self.configured_servers},"
          f" failed={len(self.failed_servers)},"
          f" tools={len(self.tools_map)},"
          f" verifier_readonly={len(self.readonly_names)}"
      )

  def extra_tools(self, *, readonly: bool = False) -> list[dict[str, Any]]:
    if not self.tools_map:
      return []
    if readonly:
      if not self.readonly_names:
        return []
      return (
          list(MCP_TOOLS)
          if self.readonly_uses_catalog
          else list(self.readonly_direct_functions)
      )
    return list(MCP_TOOLS) if self.uses_catalog else list(self.direct_functions)

  def find(self, query: str, *, readonly: bool = False) -> str:
    """Finds MCP tools matching `query` and formats their schemas."""
    pool = (
        {k: v for k, v in self.tools_map.items() if k in self.readonly_names}
        if readonly
        else self.tools_map
    )
    if not pool:
      return "no read-only MCP tools available"
    q = query.strip()
    if q == "*":
      servers: dict[str, list[str]] = {}
      for name, (server, _) in pool.items():
        servers.setdefault(server.name, []).append(name)
      return "\n".join(
          f"{s} ({len(names)} tools): {', '.join(names)}"
          for s, names in servers.items()
      )
    words = [w for w in re.split(r"[^a-z0-9]+", q.lower()) if w]

    def score(item: tuple[str, tuple[MCPServer, dict[str, Any]]]) -> int:
      name, (server, t) = item
      text = f"{server.name} {name} {t.get('description') or ''}".lower()
      return (
          (q == name) * 100
          + (q.lower() == server.name.lower()) * 40
          + sum(w in name.lower() for w in words) * 3
          + sum(w in text for w in words)
      )

    best = [
        item
        for item in sorted(pool.items(), key=score, reverse=True)[:10]
        if score(item) > 0
    ]
    if not best:
      return (
          f"no tool matches {query!r}; call mcp_find('*') or check the names"
          " listed in the system prompt"
      )
    found = [
        f"{name}: {(t.get('description') or '')[:450]}\nparameters:"
        f" {json.dumps(t.get('inputSchema') or {})}"
        for name, (_, t) in best
    ]
    while len(found) > 1 and len("\n\n".join(found)) > TOOL_RESULT_CHARS:
      found.pop()
    return "\n\n".join(found)


class Reply:
  """Accumulates a streamed chat-completion response and its tool calls."""

  def __init__(self) -> None:
    self.text, self.reasoning, self.calls, self.usage, self.finish = (
        "",
        "",
        {},
        None,
        None,
    )
    self.extra: dict[str, Any] = {}
    self._by_index: dict[Any, int] = {}
    self._by_id: dict[str, int] = {}
    self._last: int | None = None

  def add_call(self, part: Any) -> None:
    index, call_id = (
        getattr(part, "index", None),
        getattr(part, "id", None) or "",
    )
    function = getattr(part, "function", None)
    name = (getattr(function, "name", None) or "") if function else ""
    key = self._by_index.get(index) if index is not None else None
    if (
        key is not None
        and call_id
        and self.calls[key]["id"] not in ("", call_id)
    ):
      key = None
    if (
        key is not None
        and not call_id
        and name
        and self._another_call(self.calls[key], name)
    ):
      key = None
    if key is None and call_id:
      key = self._by_id.get(call_id)
    if (
        key is None
        and index is None
        and not call_id
        and self._last is not None
        and not (name and self._another_call(self.calls[self._last], name))
    ):
      key = self._last
    if key is None:
      key = len(self.calls)
      self.calls[key] = {
          "id": "",
          "name": "",
          "arguments": "",
          "extra": {},
          "function_extra": {},
      }
    if index is not None:
      self._by_index[index] = key
    if call_id:
      self._by_id[call_id] = key
    call = self.calls[key]
    call["id"] = call["id"] or call_id
    call["name"] = call["name"] or name
    call["arguments"] += (
        (getattr(function, "arguments", None) or "") if function else ""
    )
    call["extra"] = merged(call["extra"], extra_fields(part, CALL_FIELDS))
    if function:
      call["function_extra"] = merged(
          call["function_extra"], extra_fields(function, FUNCTION_FIELDS)
      )
    self._last = key

  @staticmethod
  def _another_call(call: dict[str, Any], name: str) -> bool:
    if not call["name"]:
      return False
    if name != call["name"]:
      return True
    try:
      return isinstance(json.loads(call["arguments"]), dict)
    except ValueError:
      return False

  def message(self) -> dict[str, Any]:
    message: dict[str, Any] = {
        **self.extra,
        "role": "assistant",
        "content": self.text or None,
    }
    if self.calls:
      message["tool_calls"] = [
          {
              **c["extra"],
              "id": c["id"],
              "type": "function",
              "function": {
                  **c["function_extra"],
                  "name": c["name"],
                  "arguments": c["arguments"],
              },
          }
          for c in self.calls.values()
      ]
    if self.reasoning:
      message["reasoning_content"] = self.reasoning
    return drop_thinking(message, unless=signed)


class OutOfTime(Exception):
  """Raised when retrying a failed model call would exceed the time budget."""


class OutOfBudget(Exception):
  """Raised when a physical model request cannot be admitted by TokenBudget."""


class CutOff(asyncio.TimeoutError):
  """Raised when a streamed reply is cut off by its per-call deadline."""


class StreamBadRequest(openai.OpenAIError):
  """Raised when an SSE stream reports a non-retryable bad request error."""


class StreamCut(openai.OpenAIError):
  """Raised when an SSE stream ends before reporting a finish reason."""


def stream_error(error: Any) -> openai.OpenAIError:
  def field(name: str) -> Any:
    if isinstance(error, dict):
      return error.get(name)
    return getattr(error, name, None)

  message = str(field("message") or "")
  named = {field("type"), field("code")} & BAD_REQUEST
  if named or CONTEXT_FULL.search(message):
    return StreamBadRequest(message)
  return StreamCut(f"the stream reported an error: {message}")


@dataclass(frozen=True)
class SnapshotResult:
  ok: bool
  files: dict[str, str]
  error: str = ""


_SNAPSHOT_MARKER = "__PLE_SNAP_JSON__:"
_SNAPSHOT_FILE_MARKER = "__PLE_SNAP_FILE__:"
_HOST_CHECK_MARKER = "__PLE_HOST_CHECK__:"
_SNAP_INLINE_MAX_BYTES = 56_000
_SNAP_CHUNK_BYTES = 48_000

_SNAPSHOT_PY = r"""
import base64, hashlib, json, os, sys
roots = json.loads(base64.b64decode(sys.argv[1]).decode("utf-8"))
spill_path = base64.b64decode(sys.argv[2]).decode("utf-8")
inline_cap = int(sys.argv[3])
skip_dirs = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", ".cache",
    ".pytest_cache", ".mypy_cache", "lost+found"
}
seen_roots = []
for r in roots:
    if r and os.path.isdir(r):
        rp = os.path.realpath(r)
        if rp not in ("/", "/tmp", "/proc", "/sys", "/dev", "/usr", "/var", "/etc", "/opt") and rp not in seen_roots:
            seen_roots.append(rp)
out = {}
errors = []
for root in seen_roots:
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in skip_dirs and not d.startswith(".ple_")]
        for fn in fns:
            p = os.path.join(dp, fn)
            try:
                if os.path.islink(p) or not os.path.isfile(p):
                    continue
                h = hashlib.sha256()
                with open(p, "rb") as f:
                    while True:
                        chunk = f.read(4 << 20)
                        if not chunk:
                            break
                        h.update(chunk)
                out[p] = h.hexdigest()
            except OSError as exc:
                errors.append(f"{p}:{exc}")
if errors:
    sys.stderr.write("SNAPSHOT_READ_ERRORS:" + ";".join(errors[:5]) + "\n")
    sys.exit(3)
payload = json.dumps(out, sort_keys=True).encode("utf-8")
if len(payload) <= inline_cap:
    print("__PLE_SNAP_JSON__:" + payload.decode("utf-8"))
else:
    os.makedirs(os.path.dirname(spill_path) or "/tmp", exist_ok=True)
    with open(spill_path, "wb") as f:
        f.write(payload)
    meta = {
        "path": spill_path,
        "bytes": len(payload),
        "count": len(out),
        "sha256": hashlib.sha256(payload).hexdigest(),
    }
    print("__PLE_SNAP_FILE__:" + json.dumps(meta, sort_keys=True))
"""

_READ_CHUNK_PY = r"""
import base64, sys
path = base64.b64decode(sys.argv[1]).decode("utf-8")
offset = int(sys.argv[2])
length = int(sys.argv[3])
with open(path, "rb") as f:
    f.seek(offset)
    data = f.read(length)
print("__PLE_CHUNK__:" + base64.b64encode(data).decode("ascii"))
"""

_BACKUP_PY = r"""
import base64, json, os, shutil, sys
snap_dir = base64.b64decode(sys.argv[1]).decode("utf-8")
paths = json.loads(base64.b64decode(sys.argv[2]).decode("utf-8"))
os.makedirs(snap_dir, exist_ok=True)
saved = []
errors = []
for idx, p in enumerate(paths):
    if not os.path.isfile(p):
        errors.append(f"missing:{p}")
        continue
    dst = os.path.join(snap_dir, f"f_{idx}")
    try:
        shutil.copy2(p, dst)
        saved.append([p, dst])
    except OSError as exc:
        errors.append(f"copy:{p}:{exc}")
if errors:
    sys.stderr.write("BACKUP_ERRORS:" + ";".join(errors[:5]) + "\n")
    sys.exit(4)
with open(os.path.join(snap_dir, "manifest.json"), "w", encoding="utf-8") as f:
    json.dump(saved, f)
print(len(saved))
"""

_SCAN_STAGE_PY = r"""
import base64, hashlib, json, os, sys
stage_dir = os.path.realpath(base64.b64decode(sys.argv[1]).decode("utf-8"))
work_dir = os.path.realpath(base64.b64decode(sys.argv[2]).decode("utf-8"))
spill_path = base64.b64decode(sys.argv[3]).decode("utf-8")
inline_cap = int(sys.argv[4])
skip_dirs = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", ".cache",
    ".pytest_cache", ".mypy_cache", "lost+found"
}
logical = {}
phys_map = {}
errors = []
if os.path.isdir(stage_dir):
    for dp, dns, fns in os.walk(stage_dir):
        dns[:] = [d for d in dns if d not in skip_dirs and not d.startswith(".ple_")]
        for fn in fns:
            fp = os.path.join(dp, fn)
            if os.path.islink(fp) or not os.path.isfile(fp):
                continue
            try:
                h = hashlib.sha256()
                with open(fp, "rb") as f:
                    for chunk in iter(lambda: f.read(65536), b""):
                        h.update(chunk)
                rel = os.path.relpath(fp, stage_dir)
                lp = os.path.join(work_dir, rel)
                logical[lp] = h.hexdigest()
                phys_map[lp] = fp
            except OSError as exc:
                errors.append(f"{fp}:{exc}")
if errors:
    sys.stderr.write("SCAN_STAGE_ERRORS:" + ";".join(errors[:5]) + "\n")
    sys.exit(3)
payload_obj = {"logical": logical, "phys_map": phys_map}
payload = json.dumps(payload_obj, sort_keys=True)
raw = payload.encode("utf-8")
if len(raw) <= inline_cap:
    print("__PLE_SNAP_JSON__:" + payload)
else:
    os.makedirs(os.path.dirname(spill_path) or "/tmp", exist_ok=True)
    with open(spill_path, "wb") as f:
        f.write(raw)
    meta = {
        "path": spill_path,
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "count": len(logical),
    }
    print("__PLE_SNAP_FILE__:" + json.dumps(meta))
"""

_BACKUP_MAPPED_PY = r"""
import base64, json, os, shutil, sys
snap_dir = base64.b64decode(sys.argv[1]).decode("utf-8")
pairs = json.loads(base64.b64decode(sys.argv[2]).decode("utf-8"))
os.makedirs(snap_dir, exist_ok=True)
saved = []
errors = []
for idx, pair in enumerate(pairs):
    logical, physical = pair[0], pair[1]
    if not os.path.isfile(physical):
        errors.append(f"missing:{physical}")
        continue
    dst = os.path.join(snap_dir, f"f_{idx}")
    try:
        shutil.copy2(physical, dst)
        saved.append([logical, dst])
    except OSError as exc:
        errors.append(f"copy:{physical}:{exc}")
if errors:
    sys.stderr.write("BACKUP_ERRORS:" + ";".join(errors[:5]) + "\n")
    sys.exit(4)
with open(os.path.join(snap_dir, "manifest.json"), "w", encoding="utf-8") as f:
    json.dump(saved, f)
print(len(saved))
"""

_PREPARE_STAGE_PY = r"""
import base64, os, shutil, sys
src_dir = os.path.normpath(base64.b64decode(sys.argv[1]).decode("utf-8"))
dst_dir = os.path.normpath(base64.b64decode(sys.argv[2]).decode("utf-8"))
excl = os.path.normpath(base64.b64decode(sys.argv[3]).decode("utf-8"))
if os.path.exists(dst_dir):
    shutil.rmtree(dst_dir)
os.makedirs(dst_dir, exist_ok=True)
SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules"}
copied = 0
if os.path.isdir(src_dir):
    for dp, dns, fns in os.walk(src_dir, followlinks=False):
        norm_dp = os.path.normpath(dp)
        if norm_dp == excl or norm_dp.startswith(excl + os.sep) or norm_dp == dst_dir or norm_dp.startswith(dst_dir + os.sep):
            dns[:] = []
            continue
        dns[:] = [
            d for d in dns
            if d not in SKIP_DIRS
            and os.path.normpath(os.path.join(dp, d)) not in (excl, dst_dir, "/tmp/_ple_work")
        ]
        rel_dir = os.path.relpath(dp, src_dir)
        out_dir = dst_dir if rel_dir == "." else os.path.join(dst_dir, rel_dir)
        os.makedirs(out_dir, exist_ok=True)
        for fn in fns:
            sp = os.path.join(dp, fn)
            tp = os.path.join(out_dir, fn)
            if os.path.islink(sp):
                continue
            if os.path.isfile(sp):
                shutil.copy2(sp, tp)
                copied += 1
print(copied)
"""

_RECOVER_TX_PY = r"""
import base64, json, os, shutil, sys
snap_root = base64.b64decode(sys.argv[1]).decode("utf-8")
journal = os.path.join(snap_root, "_pending_tx.json")
if not os.path.isfile(journal):
    print("NO_PENDING_TX")
    sys.exit(0)
with open(journal, "r", encoding="utf-8") as f:
    tx = json.load(f)
undo_dir = tx.get("undo_dir", "")
undo_records = tx.get("undo_records", {})
targets = tx.get("targets", [])
pid = os.getpid()
errors = []
for dst in reversed(targets):
    bk = undo_records.get(dst)
    try:
        if bk is not None:
            if not os.path.isfile(bk):
                errors.append(f"missing_undo:{dst}:{bk}")
                continue
            parent = os.path.dirname(dst) or "/"
            os.makedirs(parent, exist_ok=True)
            rtmp = f"{dst}.ple_rec_{pid}"
            shutil.copy2(bk, rtmp)
            os.replace(rtmp, dst)
        elif os.path.isfile(dst):
            os.remove(dst)
    except OSError as exc:
        errors.append(f"recover:{dst}:{exc}")
for tmp in tx.get("staged_temps", []):
    if os.path.isfile(tmp):
        try:
            os.remove(tmp)
        except OSError:
            pass
if errors:
    # Keep journal and undo_dir intact so a subsequent recovery can retry!
    sys.stderr.write("RECOVER_ERRORS:" + ";".join(errors[:5]) + "\n")
    sys.exit(6)
try:
    os.remove(journal)
except OSError:
    pass
if undo_dir and os.path.isdir(undo_dir):
    shutil.rmtree(undo_dir, ignore_errors=True)
print("RECOVERED_TX:" + str(len(targets)))
"""

_RESTORE_PY = r"""
import base64, json, os, shutil, signal, sys
snap_dir = base64.b64decode(sys.argv[1]).decode("utf-8")
base_dir = base64.b64decode(sys.argv[2]).decode("utf-8")
current_paths = json.loads(base64.b64decode(sys.argv[3]).decode("utf-8"))
snap_root = os.path.dirname(os.path.normpath(snap_dir)) or snap_dir
journal_path = os.path.join(snap_root, "_pending_tx.json")

# Replay and clear any interrupted prior publish transaction before proceeding.
if os.path.isfile(journal_path):
    with open(journal_path, "r", encoding="utf-8") as jf:
        prev_tx = json.load(jf)
    prev_undo_dir = prev_tx.get("undo_dir", "")
    prev_records = prev_tx.get("undo_records", {})
    prev_targets = prev_tx.get("targets", [])
    rec_errs = []
    for dst in reversed(prev_targets):
        bk = prev_records.get(dst)
        try:
            if bk is not None and os.path.isfile(bk):
                os.makedirs(os.path.dirname(dst) or "/", exist_ok=True)
                rtmp = f"{dst}.ple_rec_{os.getpid()}"
                shutil.copy2(bk, rtmp)
                os.replace(rtmp, dst)
            elif bk is None and os.path.isfile(dst):
                os.remove(dst)
        except OSError as exc:
            rec_errs.append(f"prev_recover:{dst}:{exc}")
    for tmp in prev_tx.get("staged_temps", []):
        if os.path.isfile(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
    if rec_errs:
        sys.stderr.write("RESTORE_ERRORS:" + ";".join(rec_errs[:5]) + "\n")
        sys.exit(5)
    os.remove(journal_path)
    if prev_undo_dir and os.path.isdir(prev_undo_dir):
        shutil.rmtree(prev_undo_dir, ignore_errors=True)

mf = os.path.join(snap_dir, "manifest.json")
if not os.path.isfile(mf):
    sys.stderr.write("RESTORE_MISSING_MANIFEST\n")
    sys.exit(2)
with open(mf, "r", encoding="utf-8") as f:
    saved = json.load(f)
saved_map = {p: src for p, src in saved}

base_map = {}
bmf = os.path.join(base_dir, "manifest.json")
if os.path.isfile(bmf):
    with open(bmf, "r", encoding="utf-8") as f:
        base_map = {p: src for p, src in json.load(f)}

pid = os.getpid()
to_remove = [
    p for p in current_paths
    if p not in saved_map and p not in base_map and os.path.isfile(p)
]
to_write = []
for p, src in base_map.items():
    if p not in saved_map:
        to_write.append((p, src, "restore_baseline"))
for p, src in saved_map.items():
    to_write.append((p, src, "restore_candidate"))

# Phase 1: Validate every source and pre-stage all temp files + durable undo journal
# BEFORE mutating a single official file.
missing_sources = [
    f"{tag}:{p}:missing_source:{src}"
    for p, src, tag in to_write
    if not os.path.isfile(src)
]
if missing_sources:
    sys.stderr.write("RESTORE_ERRORS:" + ";".join(missing_sources[:5]) + "\n")
    sys.exit(5)

undo_dir = os.path.join(snap_root, f"_tx_undo_{pid}")
staged_temps = []
undo_records = {}
errors = []
all_targets = list(dict.fromkeys(to_remove + [p for p, _, _ in to_write]))

def _cleanup_temps():
    for _, tmp, _ in staged_temps:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass

def _cleanup_journal_and_undo():
    if os.path.isfile(journal_path):
        try:
            os.remove(journal_path)
        except OSError:
            pass
    if os.path.isdir(undo_dir):
        shutil.rmtree(undo_dir, ignore_errors=True)

try:
    os.makedirs(undo_dir, exist_ok=True)
    for idx, dst in enumerate(all_targets):
        if os.path.isfile(dst):
            bk = os.path.join(undo_dir, f"u_{idx}")
            shutil.copy2(dst, bk)
            undo_records[dst] = bk
        else:
            undo_records[dst] = None
    for idx, (dst, src, tag) in enumerate(to_write):
        parent = os.path.dirname(dst) or "/"
        os.makedirs(parent, exist_ok=True)
        tmp = f"{dst}.ple_tx_{pid}_{idx}"
        shutil.copy2(src, tmp)
        staged_temps.append((dst, tmp, tag))
    # Persist WAL journal atomically BEFORE Phase 2 begins so crash recovery
    # always has the complete undo manifest even under SIGKILL.
    jtmp = f"{journal_path}.tmp_{pid}"
    with open(jtmp, "w", encoding="utf-8") as jf:
        json.dump(
            {
                "undo_dir": undo_dir,
                "undo_records": undo_records,
                "targets": all_targets,
                "staged_temps": [tmp for _, tmp, _ in staged_temps],
            },
            jf,
        )
        jf.flush()
        os.fsync(jf.fileno())
    os.replace(jtmp, journal_path)
except OSError as exc:
    errors.append(f"stage:{exc}")
    _cleanup_temps()
    _cleanup_journal_and_undo()
    sys.stderr.write("RESTORE_ERRORS:" + ";".join(errors[:5]) + "\n")
    sys.exit(5)

# Phase 2: Shield SIGTERM/SIGINT during microsecond os.replace loop; roll back
# ALL committed paths on any error/interrupt and PRESERVE undo_dir + journal if
# rollback itself fails so subsequent recovery never loses backups!
interrupted_sig = []
prev_handlers = {}
for sig_name in ("SIGTERM", "SIGINT"):
    sig_obj = getattr(signal, sig_name, None)
    if sig_obj is not None:
        try:
            prev_handlers[sig_obj] = signal.getsignal(sig_obj)
            signal.signal(sig_obj, lambda s, _f: interrupted_sig.append(s))
        except (ValueError, OSError):
            pass

committed = []
rollback_errors = []
try:
    for p in to_remove:
        if interrupted_sig:
            raise InterruptedError(f"signal:{interrupted_sig[0]}")
        if os.path.isfile(p):
            os.remove(p)
            committed.append(p)
    for dst, tmp, tag in staged_temps:
        if interrupted_sig:
            raise InterruptedError(f"signal:{interrupted_sig[0]}")
        os.replace(tmp, dst)
        committed.append(dst)
except (OSError, InterruptedError, KeyboardInterrupt) as exc:
    errors.append(f"commit:{exc}")
    for dst in reversed(list(dict.fromkeys(committed))):
        bk = undo_records.get(dst)
        try:
            if bk is not None and os.path.isfile(bk):
                rtmp = f"{dst}.ple_undo_{pid}"
                shutil.copy2(bk, rtmp)
                os.replace(rtmp, dst)
            elif bk is None and os.path.isfile(dst):
                os.remove(dst)
        except OSError as rb_exc:
            rollback_errors.append(f"rollback:{dst}:{rb_exc}")
    _cleanup_temps()
    if rollback_errors:
        errors.extend(rollback_errors)
        # Preserve journal_path AND undo_dir intact for subsequent recovery!
        sys.stderr.write(
            "RESTORE_ERRORS:" + ";".join(errors[:5])
            + f" PENDING_TX_PRESERVED:{journal_path}\n"
        )
    else:
        _cleanup_journal_and_undo()
        sys.stderr.write("RESTORE_ERRORS:" + ";".join(errors[:5]) + "\n")
    for sig_obj, h in prev_handlers.items():
        try:
            signal.signal(sig_obj, h)
        except (ValueError, OSError):
            pass
    sys.exit(5)

_cleanup_temps()
_cleanup_journal_and_undo()
for sig_obj, h in prev_handlers.items():
    try:
        signal.signal(sig_obj, h)
    except (ValueError, OSError):
        pass
print(len(saved_map))
"""

_HOST_INTEGRITY_PY = r"""
import base64, csv, json, os, pathlib, sys, zipfile
from collections import Counter
raw_items = json.loads(base64.b64decode(sys.argv[1]).decode("utf-8"))
arch_reqs = json.loads(base64.b64decode(sys.argv[2]).decode("utf-8"))
issues = []
for item in raw_items:
    if isinstance(item, list) and len(item) == 2:
        logical_p, phys_p = str(item[0]), str(item[1])
    else:
        logical_p = phys_p = str(item)
    if not os.path.isfile(phys_p):
        issues.append(f"missing:{logical_p}")
        continue
    sz = os.path.getsize(phys_p)
    if sz == 0:
        issues.append(f"empty_file:{logical_p}")
        continue
    ext = os.path.splitext(logical_p)[1].lower() or os.path.splitext(phys_p)[1].lower()
    base_name = os.path.basename(logical_p).lower()
    norm_p = logical_p.replace("\\", "/").lstrip("./").lower()
    norm_p_abs = logical_p.replace("\\", "/").lower()
    try:
        if ext in (".zip", ".xlsx", ".docx", ".pptx"):
            with zipfile.ZipFile(phys_p, "r") as z:
                bad = z.testzip()
                if bad:
                    issues.append(f"crc:{logical_p}:{bad}")
                info = z.infolist()
                file_members = [i.filename for i in info if not i.is_dir()]
                if not file_members:
                    issues.append(f"empty_zip:{logical_p}")
                counts = Counter(i.filename for i in info)
                for name, n in counts.items():
                    pp = pathlib.PurePosixPath(name)
                    if n != 1 or pp.is_absolute() or ".." in pp.parts or "\\" in name:
                        issues.append(f"ambiguous_zip_member:{logical_p}:{name}")
                        break
                # Verify contract-required members using LOGICAL path matching.
                norm_members = {m.lstrip("./"): m for m in file_members}
                for req_arch, req_members in arch_reqs.items():
                    ra_raw = req_arch.replace("\\", "/")
                    ra_abs = ra_raw.lower()
                    ra_rel = ra_raw.lstrip("./").lower()
                    is_abs_req = ra_raw.startswith("/")
                    if is_abs_req:
                        arch_matched = (norm_p_abs == ra_abs)
                    elif "/" in ra_rel:
                        arch_matched = (norm_p == ra_rel or norm_p.endswith("/" + ra_rel))
                    else:
                        arch_matched = (base_name == ra_rel or norm_p == ra_rel)
                    if arch_matched:
                        for rm in req_members:
                            rm_norm = rm.replace("\\", "/").lstrip("./")
                            matched_member = None
                            if "/" in rm_norm:
                                # Directory-qualified member: require EXACT path match!
                                if rm_norm in norm_members:
                                    matched_member = norm_members[rm_norm]
                            else:
                                # Bare filename: match exact basename.
                                if rm_norm in norm_members:
                                    matched_member = norm_members[rm_norm]
                                else:
                                    for m in file_members:
                                        if pathlib.PurePosixPath(m).name == rm_norm:
                                            matched_member = m
                                            break
                            if matched_member is None:
                                issues.append(f"missing_zip_member:{logical_p}:{rm}")
                            else:
                                raw = z.read(matched_member)
                                if not raw.strip():
                                    issues.append(f"blank_zip_member:{logical_p}:{matched_member}")
                                elif matched_member.lower().endswith(".json"):
                                    json.loads(raw.decode("utf-8-sig"))
                                elif matched_member.lower().endswith(".csv"):
                                    rows = list(csv.reader(raw.decode("utf-8-sig").splitlines()))
                                    if len(rows) < 2:
                                        issues.append(f"empty_zip_csv:{logical_p}:{matched_member}")
        elif ext == ".json":
            with open(phys_p, "r", encoding="utf-8-sig") as f:
                def _u(pairs):
                    if len(dict(pairs)) != len(pairs):
                        raise ValueError("duplicate_json_key")
                    return dict(pairs)
                def _bad(v):
                    raise ValueError(f"invalid_json_const:{v}")
                json.load(f, object_pairs_hook=_u, parse_constant=_bad)
        elif ext == ".csv":
            with open(phys_p, "r", encoding="utf-8-sig", newline="") as f:
                rows = list(csv.reader(f))
                if not rows:
                    issues.append(f"empty_csv:{logical_p}")
    except Exception as exc:
        issues.append(f"corrupt:{logical_p}:{type(exc).__name__}:{exc}")
print("__PLE_HOST_CHECK__:" + json.dumps(issues))
"""


def _deliverable_roots(session: taskbridge.Session) -> list[str]:
  return [
      session.workdir,
      "/app",
      "/filesystem",
      "/workspace",
      "/output",
  ]


def _build_python_cmd(script: str, *args: str) -> str:
  """Builds a POSIX-safe bash command with shlex.quote + base64-encoded args."""
  parts = ["python3", "-c", shlex.quote(script)]
  parts.extend(
      base64.b64encode(a.encode("utf-8")).decode("ascii") for a in args
  )
  return " ".join(parts)


def _extract_marked_payload(
    res: dict[str, Any], marker: str
) -> tuple[str | None, str]:
  """Shared strict parser for marked command outputs (rejects truncation)."""
  if res.get("timed_out"):
    return None, "cmd_timed_out"
  if res.get("truncated"):
    return None, "cmd_output_truncated"
  if res.get("exit_code") != 0:
    return None, f"exit_{res.get('exit_code')}:{(res.get('output') or '')[:200]}"
  raw = res.get("output") or ""
  idx = raw.rfind(marker)
  if idx < 0:
    return None, f"missing_marker:{marker}"
  return raw[idx + len(marker) :].strip(), ""


def _is_session_cancelled(session: Any) -> bool:
  """Returns True when the underlying TaskBridge transport is cancelled."""
  ev = getattr(session, "cancelled", None)
  return bool(ev is not None and callable(getattr(ev, "is_set", None)) and ev.is_set())


async def _exec_with_deadline(
    session: taskbridge.Session,
    cmd: str,
    timeout_sec: int,
    *,
    deadline: float | None = None,
) -> dict[str, Any]:
  """Runs `session.exec` bounded by BOTH remote timeout and local asyncio.timeout."""
  if _is_session_cancelled(session):
    raise taskbridge.Cancelled()
  loop = asyncio.get_running_loop()
  eff_timeout = max(2, int(timeout_sec))
  local_wait = float(eff_timeout) + 2.0
  if deadline is not None:
    rem = deadline - loop.time()
    if rem < 1.5:
      raise TimeoutError("local_rpc_deadline_exceeded")
    eff_timeout = max(1, min(eff_timeout, int(rem)))
    local_wait = max(1.5, min(local_wait, rem))
  async with asyncio.timeout(local_wait):
    return await session.exec(cmd, eff_timeout)


async def _read_spilled_manifest(
    session: taskbridge.Session,
    meta: dict[str, Any],
    timeout_sec: int,
    *,
    deadline: float | None = None,
) -> tuple[bytes | None, str]:
  """Reads a spilled JSON manifest in 48 KB base64 chunks under shared deadline."""
  path = str(meta.get("path") or "")
  total_bytes = int(meta.get("bytes") or 0)
  expected_sha = str(meta.get("sha256") or "")
  if not path or total_bytes <= 0 or not expected_sha:
    return None, "invalid_spill_meta"
  chunks: list[bytes] = []
  offset = 0
  while offset < total_bytes:
    cmd = (
        f"python3 -c {shlex.quote(_READ_CHUNK_PY)} "
        f"{base64.b64encode(path.encode('utf-8')).decode('ascii')} "
        f"{offset} {_SNAP_CHUNK_BYTES}"
    )
    try:
      res = await _exec_with_deadline(
          session, cmd, max(5, int(timeout_sec)), deadline=deadline
      )
    except TimeoutError:
      return None, "chunk_deadline_exceeded"
    except (taskbridge.TaskError, RuntimeError, ValueError) as exc:
      return None, f"chunk_exec_error:{exc}"
    b64_payload, err = _extract_marked_payload(res, "__PLE_CHUNK__:")
    if err or b64_payload is None:
      return None, f"chunk_read_error:{err}"
    try:
      part = base64.b64decode(b64_payload)
    except ValueError as exc:
      return None, f"chunk_b64_error:{exc}"
    if not part:
      break
    chunks.append(part)
    offset += len(part)
  full = b"".join(chunks)
  if len(full) != total_bytes:
    return None, f"spill_size_mismatch:{len(full)}!={total_bytes}"
  if hashlib.sha256(full).hexdigest() != expected_sha:
    return None, "spill_sha_mismatch"
  return full, ""


async def scan_workspace_hashes(
    session: taskbridge.Session,
    timeout_sec: int = 45,
    *,
    deadline: float | None = None,
    roots: list[str] | None = None,
) -> SnapshotResult:
  """Full streaming SHA-256 scan with chunked spill support & truncation guard."""
  roots_json = json.dumps(
      roots if roots is not None else _deliverable_roots(session)
  )
  spill_path = posixpath.join(SNAPSHOT_ROOT, "_snap_manifest.json")
  cmd = (
      f"python3 -c {shlex.quote(_SNAPSHOT_PY)} "
      f"{base64.b64encode(roots_json.encode('utf-8')).decode('ascii')} "
      f"{base64.b64encode(spill_path.encode('utf-8')).decode('ascii')} "
      f"{_SNAP_INLINE_MAX_BYTES}"
  )
  try:
    res = await _exec_with_deadline(
        session, cmd, max(5, int(timeout_sec)), deadline=deadline
    )
  except TimeoutError:
    return SnapshotResult(False, {}, "snapshot_deadline_exceeded")
  except (taskbridge.TaskError, RuntimeError, ValueError) as exc:
    return SnapshotResult(False, {}, f"exec_error:{exc}")

  if res.get("timed_out"):
    return SnapshotResult(False, {}, "snapshot_timed_out")
  if res.get("truncated"):
    return SnapshotResult(False, {}, "snapshot_output_truncated")
  if res.get("exit_code") != 0:
    return SnapshotResult(
        False,
        {},
        f"exit_{res.get('exit_code')}:{(res.get('output') or '')[:200]}",
    )

  raw = res.get("output") or ""
  if _SNAPSHOT_FILE_MARKER in raw:
    meta_str, err = _extract_marked_payload(res, _SNAPSHOT_FILE_MARKER)
    if err or meta_str is None:
      return SnapshotResult(False, {}, err)
    try:
      meta = json.loads(meta_str)
    except ValueError as exc:
      return SnapshotResult(False, {}, f"spill_meta_json_error:{exc}")
    data_bytes, err = await _read_spilled_manifest(
        session, meta, timeout_sec, deadline=deadline
    )
    if err or data_bytes is None:
      return SnapshotResult(False, {}, err)
    try:
      parsed = json.loads(data_bytes.decode("utf-8"))
    except ValueError as exc:
      return SnapshotResult(False, {}, f"spill_json_error:{exc}")
    if not isinstance(parsed, dict) or len(parsed) != int(
        meta.get("count", -1)
    ):
      return SnapshotResult(False, {}, "spill_count_mismatch")
    return SnapshotResult(
        True, {str(k): str(v) for k, v in parsed.items()}, ""
    )

  payload, err = _extract_marked_payload(res, _SNAPSHOT_MARKER)
  if err or payload is None:
    return SnapshotResult(False, {}, err)
  try:
    parsed = json.loads(payload)
    if not isinstance(parsed, dict):
      return SnapshotResult(False, {}, "snapshot_not_dict")
    return SnapshotResult(
        True, {str(k): str(v) for k, v in parsed.items()}, ""
    )
  except ValueError as exc:
    return SnapshotResult(False, {}, f"snapshot_json_error:{exc}")


async def scan_stage_workspace(
    session: taskbridge.Session,
    stage_dir: str,
    timeout_sec: int = 45,
    *,
    deadline: float | None = None,
) -> tuple[SnapshotResult, dict[str, str]]:
  """Scans isolated `stage_dir` and maps paths to canonical `workdir` keys."""
  spill_path = posixpath.join(SNAPSHOT_ROOT, "_stage_manifest.json")
  cmd = (
      f"python3 -c {shlex.quote(_SCAN_STAGE_PY)} "
      f"{base64.b64encode(stage_dir.encode('utf-8')).decode('ascii')} "
      f"{base64.b64encode(session.workdir.encode('utf-8')).decode('ascii')} "
      f"{base64.b64encode(spill_path.encode('utf-8')).decode('ascii')} "
      f"{_SNAP_INLINE_MAX_BYTES}"
  )
  try:
    res = await _exec_with_deadline(
        session, cmd, max(5, int(timeout_sec)), deadline=deadline
    )
  except TimeoutError:
    return SnapshotResult(False, {}, "stage_snapshot_deadline_exceeded"), {}
  except (taskbridge.TaskError, RuntimeError, ValueError) as exc:
    return SnapshotResult(False, {}, f"stage_exec_error:{exc}"), {}

  if res.get("timed_out"):
    return SnapshotResult(False, {}, "stage_snapshot_timed_out"), {}
  if res.get("truncated"):
    return SnapshotResult(False, {}, "stage_snapshot_output_truncated"), {}
  if res.get("exit_code") != 0:
    return (
        SnapshotResult(
            False,
            {},
            f"stage_exit_{res.get('exit_code')}:{(res.get('output') or '')[:200]}",
        ),
        {},
    )
  raw = res.get("output") or ""
  if _SNAPSHOT_FILE_MARKER in raw:
    meta_str, err = _extract_marked_payload(res, _SNAPSHOT_FILE_MARKER)
    if err or meta_str is None:
      return SnapshotResult(False, {}, err), {}
    try:
      meta = json.loads(meta_str)
    except ValueError as exc:
      return SnapshotResult(False, {}, f"stage_spill_meta_error:{exc}"), {}
    data_bytes, err = await _read_spilled_manifest(
        session, meta, timeout_sec, deadline=deadline
    )
    if err or data_bytes is None:
      return SnapshotResult(False, {}, err), {}
    payload = data_bytes.decode("utf-8")
  else:
    payload, err = _extract_marked_payload(res, _SNAPSHOT_MARKER)
    if err or payload is None:
      return SnapshotResult(False, {}, err), {}
  try:
    parsed = json.loads(payload)
    logical = {str(k): str(v) for k, v in (parsed.get("logical") or {}).items()}
    phys_map = {
        str(k): str(v) for k, v in (parsed.get("phys_map") or {}).items()
    }
    return SnapshotResult(True, logical, ""), phys_map
  except (ValueError, AttributeError) as exc:
    return SnapshotResult(False, {}, f"stage_json_error:{exc}"), {}


def _diff_workspace(
    baseline: dict[str, str],
    current_full: dict[str, str],
    touched_paths: list[str] | None = None,
) -> tuple[dict[str, str], list[str]]:
  """Unified workspace diff: returns `(changed_or_new, deleted_baseline)`."""
  changed = {p: h for p, h in current_full.items() if baseline.get(p) != h}
  if touched_paths:
    for p in touched_paths:
      if p in current_full and p not in changed:
        changed[p] = current_full[p]
  missing_baseline = sorted(p for p in baseline if p not in current_full)
  return changed, missing_baseline


async def snapshot_deliverables(
    session: taskbridge.Session,
    baseline: dict[str, str],
    touched_paths: list[str] | None = None,
    timeout_sec: int = 45,
) -> SnapshotResult:
  """Returns SnapshotResult for all files created or modified since baseline."""
  snap = await scan_workspace_hashes(session, timeout_sec=timeout_sec)
  if not snap.ok:
    return snap
  changed = {p: h for p, h in snap.files.items() if baseline.get(p) != h}
  if touched_paths:
    for p in touched_paths:
      if p in snap.files and p not in changed:
        changed[p] = snap.files[p]
  return SnapshotResult(True, changed, "")


async def backup_deliverables(
    session: taskbridge.Session,
    deliverables: dict[str, str],
    tag: str,
    timeout_sec: int = 45,
    *,
    deadline: float | None = None,
) -> bool:
  """Copies specified on-disk files into `/tmp/_ple_work/snapshots/<tag>`."""
  snap_dir = posixpath.join(SNAPSHOT_ROOT, re.sub(r"[^A-Za-z0-9_.-]", "_", tag))
  paths_json = json.dumps(sorted(deliverables.keys()))
  cmd = _build_python_cmd(_BACKUP_PY, snap_dir, paths_json)
  try:
    res = await _exec_with_deadline(
        session, cmd, max(5, int(timeout_sec)), deadline=deadline
    )
    return res.get("exit_code") == 0 and not res.get("timed_out")
  except (TimeoutError, taskbridge.TaskError, RuntimeError, ValueError):
    return False


async def backup_mapped_deliverables(
    session: taskbridge.Session,
    logical_to_physical: dict[str, str],
    tag: str,
    timeout_sec: int = 45,
    *,
    deadline: float | None = None,
) -> bool:
  """Copies staged physical files into snapshot indexed by logical paths."""
  snap_dir = posixpath.join(SNAPSHOT_ROOT, re.sub(r"[^A-Za-z0-9_.-]", "_", tag))
  pairs_json = json.dumps(sorted(logical_to_physical.items()))
  cmd = _build_python_cmd(_BACKUP_MAPPED_PY, snap_dir, pairs_json)
  try:
    res = await _exec_with_deadline(
        session, cmd, max(5, int(timeout_sec)), deadline=deadline
    )
    return res.get("exit_code") == 0 and not res.get("timed_out")
  except (TimeoutError, taskbridge.TaskError, RuntimeError, ValueError):
    return False


async def prepare_repair_stage(
    session: taskbridge.Session,
    src_workdir: str,
    stage_workdir: str,
    exclude_prefix: str,
    timeout_sec: int = 45,
    *,
    deadline: float | None = None,
) -> bool:
  """Creates an isolated staging copy of `src_workdir` under `stage_workdir`."""
  cmd = _build_python_cmd(
      _PREPARE_STAGE_PY, src_workdir, stage_workdir, exclude_prefix
  )
  try:
    res = await _exec_with_deadline(
        session, cmd, max(5, int(timeout_sec)), deadline=deadline
    )
    return res.get("exit_code") == 0 and not res.get("timed_out")
  except (TimeoutError, taskbridge.TaskError, RuntimeError, ValueError):
    return False


async def recover_pending_publish(
    session: taskbridge.Session,
    timeout_sec: int = 30,
    *,
    deadline: float | None = None,
) -> bool:
  """Replays any pending crash-recovery journal in `SNAPSHOT_ROOT`."""
  cmd = _build_python_cmd(_RECOVER_TX_PY, SNAPSHOT_ROOT)
  try:
    res = await _exec_with_deadline(
        session, cmd, max(5, int(timeout_sec)), deadline=deadline
    )
    return res.get("exit_code") == 0 and not res.get("timed_out")
  except (TimeoutError, taskbridge.TaskError, RuntimeError, ValueError):
    return False


async def restore_deliverables(
    session: taskbridge.Session,
    tag: str,
    current_full_files: dict[str, str],
    *,
    baseline_tag: str = BASELINE_TAG,
    timeout_sec: int = 45,
    deadline: float | None = None,
) -> bool:
  """Restores candidate deliverables AND original baseline inputs cleanly.

  Never deletes original baseline input files; only deletes newly created
  repair-stage stray files not in candidate or baseline.
  """
  snap_dir = posixpath.join(SNAPSHOT_ROOT, re.sub(r"[^A-Za-z0-9_.-]", "_", tag))
  base_dir = posixpath.join(
      SNAPSHOT_ROOT, re.sub(r"[^A-Za-z0-9_.-]", "_", baseline_tag)
  )
  cur_json = json.dumps(sorted(current_full_files.keys()))
  cmd = _build_python_cmd(_RESTORE_PY, snap_dir, base_dir, cur_json)
  try:
    res = await _exec_with_deadline(
        session, cmd, max(5, int(timeout_sec)), deadline=deadline
    )
    return res.get("exit_code") == 0 and not res.get("timed_out")
  except (TimeoutError, taskbridge.TaskError, RuntimeError, ValueError):
    return False


async def host_check_deliverables(
    session: taskbridge.Session,
    deliverables: dict[str, str],
    *,
    contract_spec: gates.ContractSpec | None = None,
    timeout_sec: int = 45,
    deadline: float | None = None,
    path_map: dict[str, str] | None = None,
) -> tuple[bool, list[str]]:
  """Host-side deterministic structural & contract deliverable check."""
  issues: list[str] = []
  if contract_spec is not None:
    req_all = list(contract_spec.required_files)
    for arch_name, _ in contract_spec.archive_members:
      if arch_name not in req_all:
        req_all.append(arch_name)
    if req_all:
      issues.extend(
          gates.reconcile_required_deliverables(
              tuple(req_all),
              deliverables,
              workdir=getattr(session, "workdir", ""),
          )
      )
  if not deliverables:
    return True, issues

  path_pairs = [
      [p, (path_map.get(p, p) if path_map else p)]
      for p in sorted(deliverables.keys())
  ]
  paths_json = json.dumps(path_pairs)
  arch_reqs = (
      {k: list(v) for k, v in contract_spec.archive_members}
      if contract_spec is not None
      else {}
  )
  cmd = _build_python_cmd(_HOST_INTEGRITY_PY, paths_json, json.dumps(arch_reqs))
  try:
    res = await _exec_with_deadline(
        session, cmd, max(5, int(timeout_sec)), deadline=deadline
    )
  except TimeoutError:
    return False, ["host_check_deadline_exceeded"]
  except (taskbridge.TaskError, RuntimeError, ValueError) as exc:
    return False, [f"host_check_exec_error:{exc}"]
  payload, err = _extract_marked_payload(res, _HOST_CHECK_MARKER)
  if err or payload is None:
    return False, [f"host_check_failed:{err}"]
  try:
    parsed = json.loads(payload)
    if not isinstance(parsed, list):
      return False, ["host_check_bad_json"]
    issues.extend(str(x) for x in parsed)
    return True, issues
  except ValueError as exc:
    return False, [f"host_check_json_error:{exc}"]


class Agent:
  """Manages one role's conversation, tools, vision, deadlines, and budgets."""

  def __init__(
      self,
      session: taskbridge.Session,
      registry: MCPRegistry,
      *,
      role: str = "worker",
      record_final: bool = True,
      budget: gates.TokenBudget | None = None,
  ):
    self.session = session
    self.registry = registry
    self.role = role
    self.readonly = role in ("verifier", "contract")
    self.record_final = record_final
    self.budget = budget or gates.TokenBudget(0)
    base = VERIFIER_BASE_TOOLS if self.readonly else BASE_TOOLS
    self.tools = list(base) + registry.extra_tools(readonly=self.readonly)
    self.messages: list[dict[str, Any]] = []
    self.prompt_tokens = 0
    self.output_ceiling = int(os.environ.get("MAX_OUTPUT_TOKENS", "48000"))
    self.context_window: int | None = None
    self.max_output = self.output_ceiling
    self.token_limit = "max_completion_tokens"
    self.effort = {"reasoning_effort": EFFORT}
    self.responses = MODEL.lower().startswith(RESPONSES_MODELS)
    self.vision_supported = True
    self._pending_images: list[tuple[str, str, str]] = []
    self.touched_paths: list[str] = []
    self.readonly_violations: list[str] = []
    self.mcp_read_calls: int = 0
    self.mcp_read_servers: set[str] = set()
    self.mcp_read_evidence: list[dict[str, Any]] = []
    self.staging_dir: str | None = None
    self._tools_token_estimate: int = len(json.dumps(self.tools)) // 4
    left = self.session.time_left()
    self.finish_margin = (
        FINISH_MARGIN_SEC
        if left is None
        else min(FINISH_MARGIN_SEC, max(left, 0) / 6)
    )

  def init_conversation(self, system_template: str, user_prompt: str) -> None:
    left = self.session.time_left()
    mcp_text = (
        self.registry.readonly_prompt_section
        if self.readonly
        else self.registry.prompt_section
    )
    self.messages = [
        {
            "role": "system",
            "content": system_template.format(
                workdir=self.session.workdir,
                mcp=mcp_text,
                minutes=int(left / 60) if left else "unlimited",
            ),
        },
        {"role": "user", "content": user_prompt},
    ]

  async def read_ledger_status(self) -> tuple[str, str, str, int]:
    """Reads `/tmp/_ple_work/ledger.md` distinguishing missing/empty/present."""
    try:
      data = await self.session.read_file(LEDGER_PATH)
    except (taskbridge.TaskError, ValueError, RuntimeError):
      return "missing", "", "", 0
    if not data.strip():
      return "empty", "", hashlib.sha256(data).hexdigest(), 0
    text = data.decode("utf-8", "replace")
    sha = hashlib.sha256(data).hexdigest()
    lines = text.splitlines()
    return "present", text, sha, len(lines)

  async def read_ledger_text(self) -> str:
    """Returns formatted ledger content with full-file metadata."""
    status, text, sha, nlines = await self.read_ledger_status()
    if status != "present":
      return ""
    if len(text) <= 24_000:
      return text.strip()
    head = text[:14_000]
    tail = text[-8_000:]
    return (
        f"[ledger.md: {nlines} lines, {len(text)} chars, sha256={sha[:12]};"
        f" read full file via read_file('{LEDGER_PATH}', offset=..., limit=...)]\n"
        f"{head}\n[... {len(text) - 22_000} middle chars on disk ...]\n{tail}"
    )

  def _remaining_sec(
      self,
      *,
      reserve: float,
      step_deadline: float | None = None,
  ) -> float | None:
    """Computes live remaining seconds under monotone `loop.time()` domain."""
    loop = asyncio.get_running_loop()
    left = self.session.time_left()
    rem = None if left is None else max(0.0, left - reserve)
    if step_deadline is not None:
      step_rem = max(0.0, step_deadline - loop.time())
      rem = step_rem if rem is None else min(rem, step_rem)
    return rem

  async def run_until_answer(
      self,
      *,
      stop_reserve: float | None = None,
      step_deadline_epoch: float | None = None,
  ) -> str:
    """Runs the tool-calling loop until the model finishes or hits its budget."""
    reserve = self.finish_margin if stop_reserve is None else stop_reserve
    nudges, head = 0, ""
    while True:
      rem = self._remaining_sec(
          reserve=reserve, step_deadline=step_deadline_epoch
      )
      if rem is not None and rem < 45:
        return await self.finish(
            "Phase or task time budget is up.",
            step_deadline=step_deadline_epoch,
        )

      try:
        reply = await self.complete(
            reserve=reserve,
            head=head,
            step_deadline=step_deadline_epoch,
        )
      except OutOfBudget:
        await self.session.log(
            f"[{self.role}] token budget cap reached ({self.budget.summary()})"
        )
        # Never bypass Verifier reserve during Worker closeout!
        return await self.finish(
            "Token budget for this phase is reached.",
            step_deadline=step_deadline_epoch,
            bypass_role_reserve=False,
        )
      except OutOfTime:
        return await self.finish(
            "Time is almost up, and the model is not answering.",
            step_deadline=step_deadline_epoch,
        )
      except CutOff:
        return await self.finish(
            "Step or task time is almost up.",
            step_deadline=step_deadline_epoch,
        )

      arguments = [parse_arguments(call) for call in reply.calls.values()]
      if reply.text or reply.calls:
        self.messages.append(reply.message())
      text = visible(head + reply.text)
      if self.record_final and text:
        self.session.final_message = text

      if not reply.calls:
        if visible(reply.text) and reply.finish == "length":
          nudges, head = 0, head + reply.text
          self.messages.append({
              "role": "user",
              "content": (
                  f"Your reply was cut off at the {self.max_output}-token"
                  " output limit. Continue where it stopped, and put long"
                  " content in files with write_file rather than in a reply."
              ),
          })
          continue
        if visible(reply.text) or nudges >= 2:
          return text or (
              self.session.final_message if self.record_final else ""
          )
        nudges += 1
        self.messages.append({
            "role": "user",
            "content": (
                "Continue the task; when it is done, answer with your complete"
                " final response."
            ),
        })
        continue

      nudges, head = 0, ""
      self._pending_images = []
      calls_list = list(zip(reply.calls.values(), arguments))
      can_parallel = len(calls_list) > 1 and all(
          call["name"] in READ_ONLY_TOOLS and isinstance(args, dict)
          for call, args in calls_list
      )
      if can_parallel:
        results = await asyncio.gather(
            *(
                self.run_tool(
                    call["name"], args, step_deadline=step_deadline_epoch
                )
                for call, args in calls_list
            )
        )
      else:
        results = []
        for call, args in calls_list:
          res = (
              await self.run_tool(
                  call["name"], args, step_deadline=step_deadline_epoch
              )
              if isinstance(args, dict)
              else args
          )
          results.append(res)

      for (call, args), result in zip(calls_list, results):
        if reply.finish == "length" and isinstance(args, str):
          result += (
              f" Your reply hit the {self.max_output}-token output limit; write"
              " large files in parts."
          )
        self.messages.append(
            {"role": "tool", "tool_call_id": call["id"], "content": result}
        )

      rem_now = self._remaining_sec(
          reserve=reserve, step_deadline=step_deadline_epoch
      )
      if rem_now is not None:
        self.messages[-1]["content"] += (
            f"\n[{int(rem_now // 60)} minutes left in current phase]"
        )

      if self._pending_images and self.vision_supported:
        batch = self._pending_images[:MAX_IMAGES_PER_TURN]
        labels = ", ".join(lbl for _, _, lbl in batch)
        parts: list[dict[str, Any]] = [{
            "type": "text",
            "text": (
                f"Attached image(s) for visual inspection ({labels}). Inspect"
                " them carefully and continue."
            ),
        }]
        for mime, b64, _ in batch:
          parts.append({
              "type": "image_url",
              "image_url": {"url": f"data:{mime};base64,{b64}"},
          })
        self.messages.append({"role": "user", "content": parts})
        self._prune_old_images(keep_recent=KEEP_RECENT_IMAGE_TURNS)

      if self.prompt_tokens > self.compact_at():
        await self.compact(step_deadline=step_deadline_epoch)

  def _prune_old_images(self, keep_recent: int = 0) -> int:
    """Replaces old base64 `image_url` entries with lightweight text notes."""
    img_indices = [
        idx
        for idx, m in enumerate(self.messages)
        if m.get("role") == "user"
        and isinstance(m.get("content"), list)
        and any(p.get("type") == "image_url" for p in m["content"])
    ]
    to_strip = img_indices[:-keep_recent] if keep_recent > 0 else img_indices
    stripped = 0
    for idx in to_strip:
      new_parts = []
      for p in self.messages[idx]["content"]:
        if p.get("type") == "image_url":
          stripped += 1
          new_parts.append({
              "type": "text",
              "text": "[earlier image omitted to conserve context]",
          })
        else:
          new_parts.append(p)
      self.messages[idx]["content"] = new_parts
    return stripped

  async def finish(
      self,
      why: str,
      *,
      step_deadline: float | None = None,
      bypass_role_reserve: bool = False,
  ) -> str:
    """Prompts for a final answer without tools; never consumes audit reserve."""
    if self.role == "verifier":
      prompt = (
          f"{why} Stop calling tools now and output the 6 GATE lines plus your"
          " final VERDICT (PASS, FAIL with numbered defects, or UNKNOWN for any"
          " unverified gate)."
      )
    elif self.role == "contract":
      prompt = (
          f"{why} Stop calling tools now and summarize the independent contract"
          " items extracted so far."
      )
    else:
      prompt = (
          f"{why} Stop calling tools now and answer with your complete final"
          " engineering summary: every deliverable path, explicit scope"
          " dispositions, verified numerical results, and citations."
      )
    self.messages.append({"role": "user", "content": prompt})
    loop = asyncio.get_running_loop()
    left = self.session.time_left()
    finish_window = (
        60.0
        if left is None
        else max(10.0, min(90.0, taskbridge.time_share(left, 30)))
    )
    finish_deadline = loop.time() + finish_window
    if step_deadline is not None:
      finish_deadline = min(
          finish_deadline, max(loop.time() + 5.0, step_deadline)
      )
    # Worker closeout NEVER bypasses the Verifier token reserve.
    allow_bypass = bypass_role_reserve and self.role != "worker"
    try:
      reply = await self.complete(
          tool_choice="none",
          reserve=5.0,
          head="",
          step_deadline=finish_deadline,
          bypass_role_reserve=allow_bypass,
      )
      text = visible(reply.text)
    except (CutOff, openai.OpenAIError, OutOfTime, OutOfBudget):
      text = ""
    if self.record_final and text:
      self.session.final_message = text
    return text or (self.session.final_message if self.record_final else "")

  async def complete(
      self,
      tool_choice: str = "auto",
      reserve: float | None = None,
      head: str | None = None,
      step_deadline: float | None = None,
      bypass_role_reserve: bool = False,
  ) -> Reply:
    reserve = self.finish_margin if reserve is None else reserve
    waits = iter(RETRY_WAITS)
    while True:
      try:
        reply = await self.stream(
            self.messages,
            tool_choice,
            reserve,
            head,
            step_deadline=step_deadline,
            bypass_role_reserve=bypass_role_reserve,
        )
        if reply.finish is None:
          raise StreamCut("the stream ended without a finish reason")
        await self.report(reply)
        return reply
      except OutOfBudget:
        raise
      except openai.APIStatusError as exc:
        if exc.status_code == 400 and await self.remedy(
            str(exc), step_deadline=step_deadline
        ):
          continue
        if not (exc.status_code in (408, 409, 429) or exc.status_code >= 500):
          raise
        failure = exc
      except StreamBadRequest as exc:
        if await self.remedy(str(exc), step_deadline=step_deadline):
          continue
        raise
      except (openai.APIError, StreamCut) as exc:
        failure = exc
      wait = next(waits, None)
      if wait is None:
        raise failure
      rem = self._remaining_sec(reserve=reserve, step_deadline=step_deadline)
      if rem is not None and rem - wait < 10.0:
        await self.session.log(
            f"[{self.role}] model call failed ({str(failure)[:300]}); no time"
            f" left to wait {wait}s"
        )
        raise OutOfTime(str(failure)[:300]) from failure
      await self.session.log(
          f"[{self.role}] model call failed ({str(failure)[:300]}); again in"
          f" {wait}s"
      )
      await asyncio.sleep(wait)

  async def remedy(
      self, error: str, *, step_deadline: float | None = None
  ) -> bool:
    if IMAGE_REJECTED.search(error) and self._prune_old_images(keep_recent=0):
      self.vision_supported = False
      await self.session.log(
          f"[{self.role}] endpoint rejected image input; disabled vision and"
          " retrying"
      )
      return True
    if CONTEXT_FULL.search(error):
      if self._prune_old_images(keep_recent=0):
        await self.session.log(
            f"[{self.role}] context: stripped cached images"
        )
      sent, measured = self.max_output, self.learn_context(error)
      if (
          measured
          and self.room() >= MIN_OUTPUT
          and self.output_limit() < sent
      ):
        return True
      return bool(
          await self.compact(force=True, step_deadline=step_deadline)
          or (not measured and self.output_limit() < sent)
          or self.cut_unread()
      )
    return (
        self.use_responses(error)
        or self.use_max_tokens(error)
        or self.drop_effort(error)
        or self.shrink_output(error)
    )

  def use_responses(self, error: str) -> bool:
    if self.responses or not RESPONSES_ONLY.search(error):
      return False
    self.responses = True
    return True

  def use_max_tokens(self, error: str) -> bool:
    if (
        self.token_limit != "max_completion_tokens"
        or "max_completion_tokens" not in error
        or not UNSUPPORTED.search(error)
    ):
      return False
    self.token_limit = "max_tokens"
    return True

  def drop_effort(self, error: str) -> bool:
    if not self.effort or not re.search(r"reasoning[._]effort", error):
      return False
    self.effort = {}
    return True

  def shrink_output(self, error: str) -> bool:
    if UNSUPPORTED.search(error):
      return False
    limit = re.search(r"(\d+)\s*\(exclusive\)", error)
    stated = re.search(
        r"at most (\d+)|(\d+), which is the maximum|maximum (?:allowed"
        r" )?(?:number of )?(?:output|"
        r"completion) tokens (?:is |of )?(\d+)",
        error,
        re.I,
    )
    if limit:
      new = int(limit.group(1)) - 1
    elif stated:
      new = int(next(g for g in stated.groups() if g))
    elif re.search(
        r"max_?(completion_)?tokens|maxOutputTokens|output tokens", error, re.I
    ):
      new = self.max_output // 2
    else:
      return False
    if new >= self.max_output or new < MIN_OUTPUT:
      return False
    self.output_ceiling = new
    return True

  def learn_context(self, error: str) -> bool:
    window, prompt = WINDOW_RE.search(error), PROMPT_RE.search(error)
    if window:
      self.context_window = int(next(g for g in window.groups() if g))
    if prompt:
      self.prompt_tokens = int(next(g for g in prompt.groups() if g))
    return bool(prompt and self.context_window)

  def room(self) -> int | None:
    return (
        self.context_window - self.prompt_tokens - CONTEXT_MARGIN
        if self.context_window
        else None
    )

  def output_limit(self) -> int:
    room = self.room()
    return (
        self.output_ceiling
        if room is None
        else max(MIN_OUTPUT, min(self.output_ceiling, room))
    )

  def compact_at(self) -> int:
    if not self.context_window:
      return COMPACT_AT_TOKENS
    room = min(self.output_ceiling, self.context_window // 2)
    return max(
        self.context_window // 4,
        min(COMPACT_AT_TOKENS, self.context_window - room - CONTEXT_MARGIN),
    )

  def estimate_prompt_tokens(
      self, messages: list[dict[str, Any]] | None = None
  ) -> int:
    """Estimates tokens cleanly without over-counting base64 image payloads."""
    msgs = self.messages if messages is None else messages
    total_chars = 0
    image_tokens = 0
    for m in msgs:
      content = m.get("content")
      if isinstance(content, list):
        for p in content:
          if isinstance(p, dict) and p.get("type") == "image_url":
            image_tokens += 1500
          else:
            total_chars += len(json.dumps(p))
        rest = {
            k: v
            for k, v in m.items()
            if k not in ("output_items", "content")
        }
        total_chars += len(json.dumps(rest))
      else:
        total_chars += len(
            json.dumps({k: v for k, v in m.items() if k != "output_items"})
        )
    return max(1, total_chars // 4 + image_tokens + self._tools_token_estimate)

  async def stream(
      self,
      messages: list[dict[str, Any]],
      tool_choice: str,
      reserve: float,
      head: str | None = None,
      step_deadline: float | None = None,
      bypass_role_reserve: bool = False,
  ) -> Reply:
    """Physical provider request entry point with exact budget reserve/settle."""
    rem = self._remaining_sec(reserve=reserve, step_deadline=step_deadline)
    if rem is not None and rem < 1.0:
      raise CutOff()
    budget_sec = None if rem is None else max(1.0, rem)

    est_in = max(
        self.estimate_prompt_tokens(messages),
        self.prompt_tokens if messages is self.messages else 0,
    )
    requested_out = self.output_limit()
    admitted_out = self.budget.max_admissible_output(
        self.role,
        est_in,
        requested_out,
        min_output=MIN_OUTPUT,
        bypass_role_reserve=bypass_role_reserve,
    )
    if admitted_out is None:
      raise OutOfBudget(
          f"cannot admit input={est_in}, min_output={MIN_OUTPUT},"
          f" {self.budget.summary()}"
      )
    self.max_output = admitted_out
    held = self.budget.hold(est_in + admitted_out)
    reply = Reply()
    settled = False

    async def read() -> None:
      if self.responses:
        await self.respond(reply, messages, tool_choice)
        return
      stream = await client.chat.completions.create(
          model=MODEL,
          messages=marked(messages),
          tools=self.tools,
          tool_choice=tool_choice,
          stream=True,
          stream_options={"include_usage": True},
          **self.effort,
          **{self.token_limit: self.max_output},
      )
      async for chunk in stream:
        reply.usage = chunk.usage or reply.usage
        if not chunk.choices:
          continue
        delta = chunk.choices[0].delta
        reply.finish = chunk.choices[0].finish_reason or reply.finish
        reply.text += delta.content or ""
        reply.reasoning += (
            getattr(delta, "reasoning_content", None)
            or getattr(delta, "reasoning", None)
            or ""
        )
        reply.extra = merged(reply.extra, extra_fields(delta, DELTA_FIELDS))
        for part in delta.tool_calls or []:
          reply.add_call(part)

    try:
      await asyncio.wait_for(read(), budget_sec)
      self._settle_reply_budget(reply, est_in, held)
      settled = True
    except (asyncio.TimeoutError, asyncio.CancelledError) as exc:
      if not settled:
        self._settle_reply_budget(reply, est_in, held)
        settled = True
      if self.record_final and head is not None:
        self.session.final_message = (
            visible(head + reply.text) or self.session.final_message
        )
      if isinstance(exc, asyncio.CancelledError):
        raise
      raise CutOff() from None
    except openai.APIError as exc:
      if not settled:
        status_code = getattr(exc, "status_code", None)
        if status_code == 400:
          self.budget.settle(self.role, held, 0, 0, 0)
        else:
          self._settle_reply_budget(reply, est_in, held)
        settled = True
      said = {
          "message": getattr(exc, "message", None) or str(exc),
          "type": getattr(exc, "type", None),
          "code": getattr(exc, "code", None),
      }
      if isinstance(exc, openai.APIStatusError) or isinstance(
          stream_error(said), StreamCut
      ):
        raise
      raise StreamBadRequest(said["message"]) from exc
    finally:
      if not settled:
        self._settle_reply_budget(reply, est_in, held)

    for n, call in reply.calls.items():
      call["id"] = call["id"] or f"call_{n}_{len(self.messages)}"
      call["name"] = call["name"].split("<|")[0].strip()
    return reply

  def _settle_reply_budget(
      self, reply: Reply, est_in: int, held: int
  ) -> None:
    if reply.usage is not None:
      p_tok = reply.usage.prompt_tokens or 0
      c_tok = reply.usage.completion_tokens or 0
      cached = (
          getattr(
              getattr(reply.usage, "prompt_tokens_details", None),
              "cached_tokens",
              0,
          )
          or 0
      )
      self.prompt_tokens = p_tok
      self.budget.settle(self.role, held, p_tok, c_tok, cached)
    else:
      est_out = max(
          256,
          (len(reply.text) + len(reply.reasoning)) // 4
          + sum(len(c.get("arguments", "")) // 4 for c in reply.calls.values()),
      )
      self.prompt_tokens = est_in
      self.budget.settle(self.role, held, est_in, est_out, 0)

  async def respond(
      self, reply: Reply, messages: list[dict[str, Any]], tool_choice: str
  ) -> None:
    effort = self.effort.get("reasoning_effort")
    stream = await client.responses.create(
        model=MODEL,
        input=response_input(messages),
        tools=[
            {"type": "function", **t["function"], "strict": False}
            for t in self.tools
        ],
        tool_choice=tool_choice,
        stream=True,
        store=False,
        include=["reasoning.encrypted_content"],
        max_output_tokens=self.max_output,
        **({"reasoning": {"effort": effort}} if effort else {}),
    )
    async for event in stream:
      kind = getattr(event, "type", "")
      if kind == "response.output_text.delta":
        reply.text += event.delta or ""
      elif kind in ("error", "response.failed"):
        raise stream_error(
            getattr(getattr(event, "response", None), "error", None) or event
        )
      elif kind in ("response.completed", "response.incomplete"):
        done = event.response
        items = [i.model_dump(exclude_none=True) for i in done.output or []]
        reply.extra = {"output_items": items}
        reply.text = "".join(
            part.get("text", "")
            for item in items
            if item.get("type") == "message"
            for part in item.get("content") or []
            if part.get("type") == "output_text"
        )
        for item in items:
          if item.get("type") == "function_call":
            reply.calls[len(reply.calls)] = {
                "id": item.get("call_id") or "",
                "name": item.get("name") or "",
                "arguments": item.get("arguments") or "",
                "extra": {},
                "function_extra": {},
            }
        reply.usage = chat_usage(done.usage)
        reason = getattr(done.incomplete_details, "reason", None)
        if kind == "response.completed":
          reply.finish = "tool_calls" if reply.calls else "stop"
        else:
          reply.finish = reason if reason == "content_filter" else "length"

  async def report(self, reply: Reply) -> None:
    usage = reply.usage
    if usage is None:
      return
    cached = (
        getattr(
            getattr(usage, "prompt_tokens_details", None), "cached_tokens", 0
        )
        or 0
    )
    await self.session.usage(
        MODEL, usage.prompt_tokens or 0, usage.completion_tokens or 0, cached
    )

  async def run_tool(
      self,
      name: str,
      args: dict[str, Any],
      *,
      step_deadline: float | None = None,
  ) -> str:
    await self.session.log(f"[{self.role}] {name} {json.dumps(args)[:400]}")
    rem = self._remaining_sec(
        reserve=min(self.finish_margin, 30.0), step_deadline=step_deadline
    )
    if rem is not None and rem < 2.0:
      return "error: phase deadline reached before tool execution"

    async def _dispatch() -> str:
      nonlocal name, args
      if name == "mcp_call":
        name, args = str(args.get("tool", "")), args.get("arguments") or {}
        args = json.loads(args) if isinstance(args, str) else args
        if name not in self.registry.tools_map:
          return f"error: no tool named {name!r}; use mcp_find"
      if name in self.registry.tools_map:
        if self.readonly and name not in self.registry.readonly_names:
          self.readonly_violations.append(f"mcp:{name}")
          return (
              f"error: {self.role} is read-only; mutating MCP tool {name!r}"
              " is blocked"
          )
        server, t = self.registry.tools_map[name]
        call_res = await server.call(t["name"], args)
        if len(call_res) == 3:
          text, images, is_err = call_res
        else:
          text, images = call_res
          is_err = str(text).startswith("error:")
        if self.readonly and _is_valid_mcp_readback(text, images, is_err):
          self.mcp_read_calls += 1
          srv_name = str(getattr(server, "name", "") or "")
          if srv_name:
            self.mcp_read_servers.add(srv_name)
          self.mcp_read_evidence.append({
              "server": srv_name,
              "tool": str(t.get("name", "")),
              "alias": name,
              "args": args,
              "text": str(text),
              "structured": getattr(server, "last_structured_content", None),
          })
        if images:
          self._pending_images.extend(images)
        return clip(text)
      if name == "mcp_find":
        return self.registry.find(
            str(args.get("query", "")), readonly=self.readonly
        )
      handlers: dict[str, Any] = {
          "bash": lambda **kw: self.bash(**kw, step_deadline=step_deadline),
          "read_file": self.read_file,
          "view_image": self.view_image,
      }
      if not self.readonly:
        handlers["write_file"] = self.write_file
        handlers["edit_file"] = self.edit_file
      handler = handlers.get(name)
      return (
          clip(await handler(**args))
          if handler
          else f"error: there is no tool named {name}"
      )

    try:
      if rem is not None:
        return await asyncio.wait_for(_dispatch(), timeout=max(2.0, rem))
      return await _dispatch()
    except asyncio.TimeoutError:
      return f"error: tool {name} timed out at phase deadline"
    except taskbridge.TaskError as exc:
      return f"error: {exc}"
    except (
        AttributeError,
        KeyError,
        TypeError,
        ValueError,
        RuntimeError,
    ) as exc:
      return f"error: {type(exc).__name__}: {exc}"

  def path(self, path: str) -> str:
    if self.staging_dir:
      stage = posixpath.normpath(self.staging_dir.replace("\\", "/"))
      wd = posixpath.normpath(self.session.workdir.replace("\\", "/"))
      p_clean = path.replace("\\", "/")
      is_abs = p_clean.startswith("/") or (
          len(p_clean) >= 3 and p_clean[1] == ":" and p_clean[2] == "/"
      )
      if not is_abs:
        return posixpath.normpath(posixpath.join(stage, p_clean))
      norm = posixpath.normpath(p_clean)
      if norm == stage or norm.startswith(stage + "/"):
        return norm
      if norm == "/tmp" or norm.startswith("/tmp/"):
        return norm
      if wd == "/":
        # Root workdir: remap official deliverable paths into stage/<rel>.
        rel = norm.lstrip("/")
        return posixpath.normpath(posixpath.join(stage, rel)) if rel else stage
      if (
          norm == wd
          or norm.startswith(wd + "/")
          or norm.lower() == wd.lower()
          or norm.lower().startswith(wd.lower() + "/")
      ):
        rel = norm[len(wd):].lstrip("/")
        return posixpath.normpath(posixpath.join(stage, rel)) if rel else stage
      return norm
    return posixpath.normpath(
        path
        if path.startswith("/")
        else posixpath.join(self.session.workdir, path)
    )

  def _logical_path(self, resolved: str) -> str:
    if not self.staging_dir:
      return resolved
    stage = posixpath.normpath(self.staging_dir)
    wd = posixpath.normpath(self.session.workdir)
    if resolved == stage:
      return wd
    if resolved.startswith(stage + "/"):
      rel = resolved[len(stage):].lstrip("/")
      return posixpath.normpath(posixpath.join(wd, rel))
    return resolved

  def _check_stage_write_allowed(self, resolved: str) -> str | None:
    if not self.staging_dir:
      return None
    stage = posixpath.normpath(self.staging_dir)
    if (
        resolved == stage
        or resolved.startswith(stage + "/")
        or resolved.startswith("/tmp/")
    ):
      return None
    return (
        f"error: isolated repair staging blocks direct writes to {resolved};"
        f" write inside {stage} or use relative paths"
    )

  async def bash(
      self,
      command: str,
      timeout_sec: int = 180,
      *,
      step_deadline: float | None = None,
  ) -> str:
    # Pre-execution read-only write guard for auditor & contract roles.
    if self.readonly:
      safe, reason = gates.is_bash_readonly_safe(command)
      if not safe:
        self.readonly_violations.append(f"bash:{reason}")
        return (
            f"error: {self.role} is read-only; blocked mutating bash command"
            f" ({reason}). Only /tmp/_ple_verify/ may be written."
        )
    exec_command = command
    if self.staging_dir:
      stage = posixpath.normpath(self.staging_dir.replace("\\", "/"))
      wd = posixpath.normpath(self.session.workdir.replace("\\", "/"))
      stripped_cmd = re.sub(
          rf"{re.escape(stage)}(?:/[^\s'\";&|)]*)?",
          "__STAGE__",
          command.replace("\\", "/"),
      )
      if wd == "/":
        # Root workdir: block referencing official deliverable roots outside stage.
        official_roots = ("/app", "/workspace", "/output", "/filesystem")
        hit_root = next(
            (
                r
                for r in official_roots
                if re.search(rf"(?:^|[\s'\"=:(]){re.escape(r)}(?:/|[\s'\";&|)]|$)", stripped_cmd)
            ),
            None,
        )
        if hit_root:
          if self.readonly:
            return (
                f"error: staged audit must inspect candidate files inside"
                f" {stage} (use relative paths or {stage}/...), never official"
                f" {hit_root}"
            )
          safe_wd, reason_wd = gates.is_bash_readonly_safe(stripped_cmd)
          if not safe_wd:
            return (
                f"error: isolated repair staging blocks mutating bash command"
                f" targeting {hit_root} ({reason_wd}); use relative paths"
                f" inside {stage}"
            )
      elif wd in stripped_cmd:
        if self.readonly:
          return (
              f"error: staged audit must inspect candidate files inside"
              f" {stage} (use relative paths or {stage}/...), never official"
              f" {wd}"
          )
        safe_wd, reason_wd = gates.is_bash_readonly_safe(stripped_cmd)
        if not safe_wd:
          return (
              f"error: isolated repair staging blocks mutating bash command"
              f" targeting {wd} ({reason_wd}); use relative paths inside"
              f" {stage}"
          )
      exec_command = f"cd {shlex.quote(stage)} && {command}"
    cap = int(self.session.limits.get("exec_timeout_sec") or 600)
    rem = self._remaining_sec(
        reserve=min(self.finish_margin, 30.0), step_deadline=step_deadline
    )
    if rem is not None:
      cap = min(cap, max(1, int(rem)))
    result = await self.session.exec(
        exec_command, taskbridge.positive_int(timeout_sec, 180, cap)
    )
    note = " (timed out)" if result.get("timed_out") else ""
    return (
        "exit code"
        f" {result['exit_code']}{note}\n{result['output'] or '(no output)'}"
    )

  async def view_image(self, path: str, note: str = "") -> str:
    resolved = self.path(path)
    data = await self.session.read_file(resolved)
    mime = detect_image_mime(data)
    if not mime:
      return (
          f"error: {resolved} is not a supported PNG/JPEG/GIF/WEBP image"
          f" ({len(data)} bytes); convert PDF/SVG/CAD to PNG first using bash."
      )
    if len(data) > MAX_IMAGE_BYTES:
      return (
          f"error: {resolved} is {len(data)} bytes (limit {MAX_IMAGE_BYTES});"
          " resize or lower DPI into /tmp/_ple_work/ and call view_image"
          " again."
      )
    if not self.vision_supported:
      return (
          f"warning: endpoint does not accept image inputs ({resolved},"
          f" {len(data)} bytes); analyze programmatically via bash/python3."
      )
    label = f"{resolved}" + (f" ({note})" if note else "")
    self._pending_images.append((mime, base64.b64encode(data).decode(), label))
    return (
        f"Loaded image {resolved} ({mime}, {len(data)} bytes); attached in the"
        " next message for visual inspection."
    )

  async def read_file(
      self,
      path: str,
      offset: int | None = None,
      limit: int | None = None,
  ) -> str:
    resolved = self.path(path)
    if self.role == "contract" and resolved == LEDGER_PATH:
      return "error: contract extractor cannot read Worker ledger"
    data = await self.session.read_file(resolved)
    mime = detect_image_mime(data)
    if mime:
      return await self.view_image(resolved)
    if b"\0" in data[:8192]:
      return (
          f"{resolved} is a binary file ({len(data)} bytes); inspect it with"
          " bash (python3, unzip -l, pdftoppm, openpyxl, python-docx, ...)"
      )
    text = data.decode("utf-8", "replace")
    if not text:
      return "(empty file)"
    lines = text.splitlines()
    start = max(1, int(offset)) if offset is not None else 1
    count = max(1, min(2000, int(limit))) if limit is not None else 500
    total = len(lines)
    if start > total:
      return f"({resolved} has {total} lines; offset {start} is past EOF)"
    end = min(total, start + count - 1)
    width = len(str(end))
    numbered = "\n".join(
        f"{i:>{width}}: {lines[i - 1]}" for i in range(start, end + 1)
    )
    if end < total:
      numbered += (
          f"\n[showing lines {start}-{end} of {total}; call read_file with"
          f" offset={end + 1} to continue]"
      )
    return numbered

  async def write_file(
      self, path: str, content: str, append: bool = False
  ) -> str:
    resolved = self.path(path)
    blocked = self._check_stage_write_allowed(resolved)
    if blocked:
      return blocked
    size = await self.session.write_file(
        resolved, content, append=bool(append)
    )
    logical = self._logical_path(resolved)
    if not logical.startswith("/tmp/") and logical not in self.touched_paths:
      self.touched_paths.append(logical)
    return f"{resolved} now holds {size} bytes"

  async def edit_file(
      self, path: str, old_text: str, new_text: str, replace_all: bool = False
  ) -> str:
    resolved = self.path(path)
    blocked = self._check_stage_write_allowed(resolved)
    if blocked:
      return blocked
    text = (await self.session.read_file(resolved)).decode("utf-8")
    count = text.count(old_text) if old_text else 0
    if count == 0:
      return f"error: old_text was not found in {resolved}"
    if count > 1 and not replace_all:
      return (
          f"error: old_text occurs {count} times in {resolved}; add context to"
          " make it unique, or set replace_all"
      )
    await self.session.write_file(
        resolved,
        text.replace(old_text, new_text, -1 if replace_all else 1),
    )
    logical = self._logical_path(resolved)
    if not logical.startswith("/tmp/") and logical not in self.touched_paths:
      self.touched_paths.append(logical)
    return f"replaced {count if replace_all else 1} occurrence(s) in {resolved}"

  def unread(self) -> list[dict[str, Any]]:
    last = max(
        (n for n, m in enumerate(self.messages) if m["role"] == "assistant"),
        default=0,
    )
    return [m for m in self.messages[last:] if m["role"] == "tool"]

  async def compact(
      self, force: bool = False, *, step_deadline: float | None = None
  ) -> bool:
    self._prune_old_images(keep_recent=1 if not force else 0)
    unread = {id(m) for m in self.unread()}
    results = [
        (n, m) for n, m in enumerate(self.messages) if m["role"] == "tool"
    ]
    cuts, size = [], max(
        self.estimate_prompt_tokens(), self.prompt_tokens if force else 0
    )
    for n, m in results if force else results[:-KEEP_RECENT_RESULTS]:
      if force and self.context_window and size <= self.compact_at():
        break
      if (
          isinstance(m["content"], str)
          and len(m["content"]) > 600
          and id(m) not in unread
      ):
        size -= (len(m["content"]) - 400) // 4
        m["content"] = (
            m["content"][:400]
            + "\n[... removed to save context; run the tool again if needed"
            " ...]"
        )
        cuts.append(n)
    if cuts:
      await self.session.log(
          f"[{self.role}] context: cut {len(cuts)} old tool results"
      )
      self.prompt_tokens = self.estimate_prompt_tokens()
      if (
          not force
          or not self.context_window
          or self.prompt_tokens <= self.compact_at()
      ):
        return True
    cut = len(self.messages) - 6
    while cut > 3 and self.messages[cut]["role"] == "tool":
      cut -= 1
    if cut < 10:
      return bool(cuts)
    try:
      notes = await self.stream(
          self.messages[:cut] + [{"role": "user", "content": SUMMARY_PROMPT}],
          "none",
          self.finish_margin,
          step_deadline=step_deadline,
      )
    except (
        openai.APIError,
        StreamCut,
        asyncio.TimeoutError,
        OutOfBudget,
    ) as exc:
      await self.session.log(
          f"[{self.role}] context: notes failed"
          f" ({str(exc)[:200] or 'out of time'})"
      )
      return bool(cuts)
    await self.report(notes)
    if notes.finish is None:
      return bool(cuts)
    text = visible(notes.text)
    if not text:
      return bool(cuts)
    if notes.finish == "length":
      text += "\n[the notes were cut off at the output limit]"
    ledger = await self.read_ledger_text() if self.role == "worker" else ""
    ledger_block = (
        f"\n\n=== PERSISTENT LEDGER ({LEDGER_PATH}) ===\n{ledger}"
        if ledger
        else ""
    )
    self.messages = (
        self.messages[:2]
        + [{
            "role": "user",
            "content": (
                "Your notes on the work so far (earlier turns were removed to"
                " save context):\n"
                + text
                + ledger_block
            ),
        }]
        + self.messages[cut:]
    )
    await self.session.log(
        f"[{self.role}] context: replaced {cut - 2} messages with notes"
        + (" + ledger" if ledger else "")
    )
    self.prompt_tokens = self.estimate_prompt_tokens()
    return True

  def cut_unread(self) -> bool:
    unread = [
        m
        for m in self.unread()
        if isinstance(m["content"], str) and len(m["content"]) > 2 * UNREAD_KEEP
    ]
    if not unread:
      return False
    share = None
    if self.context_window:
      rest = (
          self.estimate_prompt_tokens()
          - sum(len(m["content"]) for m in unread) // 4
      )
      share = (self.compact_at() - rest) * 4 // len(unread)
    for m in unread:
      size = len(m["content"])
      keep = size // 2 if share is None or share >= size - 100 else share
      m["content"] = clip(m["content"], max(UNREAD_KEEP, keep))
    self.prompt_tokens = self.estimate_prompt_tokens()
    return True


def parse_verifier_verdict(
    text: str, *, mcp_applicable: bool = False
) -> gates.Verdict:
  """Convenience strict 3-state verdict helper (never false-PASS)."""
  allow_na = (
      frozenset() if mcp_applicable else frozenset({"GATE5_MCP_STATE"})
  )
  verdict, _ = gates.parse_verifier_report(text, allow_na_gates=allow_na)
  return verdict


def _format_manifest(deliverables: dict[str, str]) -> str:
  if not deliverables:
    return "(no new/modified non-/tmp files detected; inspect container filesystem)"
  lines = [
      f"- {path} (sha256={sha[:16]})"
      for path, sha in sorted(deliverables.items())[:120]
  ]
  if len(deliverables) > 120:
    lines.append(f"... ({len(deliverables) - 120} more files)")
  return "\n".join(lines)


async def solve(session: taskbridge.Session) -> str:
  """Runs Pre-Work Blind Contract -> Worker -> Audited Repair Loop."""
  print(
      f"task: workdir {session.workdir}, model {MODEL},"
      f" {len(session.mcp_servers)} MCP server(s)",
      file=sys.stderr,
  )
  loop = asyncio.get_running_loop()
  total_time = session.time_left()
  task_deadline = None if total_time is None else loop.time() + total_time
  budget = gates.TokenBudget(
      MAX_TASK_TOKENS, verifier_reserve_pct=VERIFIER_TOKEN_RESERVE_PCT
  )
  budget.remaining_audits = MAX_REPAIR_ROUNDS + 1

  registry = MCPRegistry(session)
  mcp_connect_timeout = (
      60.0 if total_time is None else max(10.0, min(60.0, total_time * 0.10))
  )
  await registry.connect(timeout_sec=mcp_connect_timeout)
  mcp_configured = registry.configured_servers > 0
  mcp_unavailable = bool(registry.failed_servers)

  verify_enabled = MAX_REPAIR_ROUNDS >= 0 and (
      total_time is None or total_time >= VERIFY_MIN_TOTAL_SEC
  )

  eff_publish_reserve = (
      float(PUBLISH_RESERVE_SEC)
      if total_time is None
      else min(float(PUBLISH_RESERVE_SEC), max(60.0, total_time * 0.08))
  )
  eff_review_reserve = (
      float(REVIEW_RESERVE_SEC)
      if total_time is None
      else min(float(REVIEW_RESERVE_SEC), max(120.0, total_time * 0.12))
  )
  eff_contract_budget = (
      float(CONTRACT_MAX_STEP_SEC)
      if total_time is None
      else min(float(CONTRACT_MAX_STEP_SEC), max(90.0, total_time * 0.10))
  )
  verify_window = (
      0.0
      if not verify_enabled or total_time is None
      else min(
          float(VERIFY_RESERVE_MAX_SEC),
          max(
              min(float(VERIFY_RESERVE_MIN_SEC), total_time * 0.30),
              total_time * VERIFY_RESERVE_PCT,
          ),
      )
  )

  # Phase 0: Baseline workspace scan + full backup of original baseline inputs.
  pre_contract_snap = await scan_workspace_hashes(session)
  if not pre_contract_snap.ok:
    await session.log(
        f"[v3] WARNING: baseline workspace scan failed ({pre_contract_snap.error})"
    )
  baseline_backup_ok = False
  if pre_contract_snap.ok:
    baseline_backup_ok = await backup_deliverables(
        session, pre_contract_snap.files, BASELINE_TAG
    )
    if not baseline_backup_ok:
      await session.log(
          "[v3] WARNING: baseline backup failed; repair rollback will be"
          " restricted"
      )

  # Phase A: True blind contract extraction BEFORE Worker ever runs.
  contract_text = ""
  contract_spec = gates.ContractSpec(valid=False, fingerprint="", reason="not_run")
  if verify_enabled and pre_contract_snap.ok:
    contract_deadline = loop.time() + eff_contract_budget
    if task_deadline is not None:
      contract_deadline = min(
          contract_deadline,
          task_deadline - verify_window - 180.0,
      )
    if loop.time() + 45.0 < contract_deadline:
      extractor = Agent(
          session, registry, role="contract", record_final=False, budget=budget
      )
      extractor.init_conversation(
          CONTRACT_EXTRACTOR_SYSTEM,
          f"## Original Task Instruction\n{session.instruction}\n\n"
          f"Build the independent governing contract at `{CONTRACT_PATH}` from"
          " the raw inputs and read-only MCP state now.",
      )
      await session.log(
          f"[v3] starting pre-work blind contract extraction"
          f" (budget {int(contract_deadline - loop.time())}s;"
          f" max_repairs={MAX_REPAIR_ROUNDS})"
      )
      timed_out_contract = False
      try:
        async with asyncio.timeout_at(contract_deadline):
          await extractor.run_until_answer(
              stop_reserve=eff_publish_reserve + eff_review_reserve,
              step_deadline_epoch=contract_deadline,
          )
      except (asyncio.CancelledError, taskbridge.Cancelled):
        raise
      except (TimeoutError, Exception):
        timed_out_contract = True

      # Strict: ONLY read CONTRACT_PATH on disk; NEVER treat short confirmation
      # messages like "Contract saved." as a valid independent contract!
      if not timed_out_contract:
        try:
          raw_contract = await session.read_file(CONTRACT_PATH)
          contract_text = raw_contract.decode("utf-8", "replace").strip()
        except (taskbridge.TaskError, ValueError, RuntimeError):
          contract_text = ""

      post_contract_snap = await scan_workspace_hashes(session)
      if (
          not post_contract_snap.ok
          or post_contract_snap.files != pre_contract_snap.files
      ):
        await session.log(
            "[v3] WARNING: workspace changed during blind contract extraction;"
            " contract invalidated (UNKNOWN)"
        )
        contract_text = ""
      else:
        contract_spec = gates.parse_contract_spec(
            contract_text, session.instruction
        )
      await session.log(
          f"[v3] pre-work contract fp={contract_spec.fingerprint[:12] or 'NONE'}"
          f" (valid={contract_spec.valid}, reason={contract_spec.reason},"
          f" req_files={len(contract_spec.required_files)},"
          f" {len(contract_text)} chars); {budget.summary()}"
      )

  baseline_hashes = pre_contract_snap.files if pre_contract_snap.ok else {}
  mcp_applicable = mcp_configured or contract_spec.requires_mcp
  allow_na_gates = (
      frozenset() if mcp_applicable else frozenset({"GATE5_MCP_STATE"})
  )

  # Phase B: Initial Worker execution under hard monotone deadline.
  worker_deadline = (
      None
      if task_deadline is None or not verify_enabled
      else max(loop.time() + 120.0, task_deadline - verify_window)
  )
  worker = Agent(
      session, registry, role="worker", record_final=True, budget=budget
  )
  worker.init_conversation(WORKER_SYSTEM, session.instruction)
  try:
    if worker_deadline is not None:
      async with asyncio.timeout_at(worker_deadline):
        summary = await worker.run_until_answer(
            step_deadline_epoch=worker_deadline
        )
    else:
      summary = await worker.run_until_answer()
  except (asyncio.CancelledError, taskbridge.Cancelled):
    raise
  except (TimeoutError, Exception) as exc:
    await session.log(
        f"[v3] initial worker stopped early ({type(exc).__name__}: {str(exc)[:200]})"
    )
    summary = session.final_message
  summary = summary or session.final_message

  if not verify_enabled:
    await session.log(f"[v3] verifier skipped (short task); {budget.summary()}")
    return summary

  if not pre_contract_snap.ok:
    await session.log(
        "[v3] verifier skipped (baseline snapshot failed); returning uncertified"
        f" Worker summary; {budget.summary()}"
    )
    return summary

  left_now = session.time_left()
  if left_now is not None and left_now < min(
      VERIFY_MIN_LEFT_SEC, int(eff_review_reserve + eff_publish_reserve + 30)
  ):
    await session.log(
        f"[v3] verifier skipped: only {int(left_now)}s left; {budget.summary()}"
    )
    return summary

  # Snapshot initial deliverables on disk and back them up by fingerprint.
  initial_full_snap = await scan_workspace_hashes(session)
  if not initial_full_snap.ok:
    await session.log(
        f"[v3] initial deliverable snapshot failed ({initial_full_snap.error});"
        f" returning uncertified summary; {budget.summary()}"
    )
    return summary
  initial_changed, initial_missing = _diff_workspace(
      baseline_hashes, initial_full_snap.files, worker.touched_paths
  )
  initial_candidate = gates.Candidate.from_manifest(
      initial_changed, summary, missing_baseline=initial_missing
  )
  initial_backup_ok = await backup_deliverables(
      session, initial_changed, initial_candidate.fingerprint()[:16]
  )
  if not initial_backup_ok:
    await session.log(
        "[v3] WARNING: initial deliverable backup failed; repair rollback"
        " unavailable"
    )

  # Disable live final_message overwrite during repairs; publish atomically.
  worker.record_final = False
  state: dict[str, Any] = {
      "round": 0,
      "last_safe": initial_candidate,
      "official_candidate": initial_candidate,
      "official_fp": initial_candidate.fingerprint(),
      "official_dirty": False,
      "full_by_fp": {initial_candidate.fingerprint(): dict(initial_full_snap.files)},
      "staged_dir_by_fp": {},
      "path_map_by_fp": {},
      "backed_up_fps": (
          {initial_candidate.fingerprint()} if initial_backup_ok else set()
      ),
  }

  def _merge_non_workdir_roots(
      logical: dict[str, str], logical_to_phys: dict[str, str]
  ) -> tuple[dict[str, str], dict[str, str]]:
    """Preserves files from non-workdir roots alongside staged workdir files."""
    merged_logical = dict(logical)
    merged_phys = dict(logical_to_phys)
    base_official = state["full_by_fp"].get(state["official_fp"], {})
    wd_prefix = ""
    if logical:
      sample = next(iter(logical))
      # Canonical prefix up to the scanned workdir root.
      wd_norm = session.workdir.replace("\\", "/").rstrip("/")
      if sample.replace("\\", "/").lower().startswith(wd_norm.lower() + "/"):
        wd_prefix = wd_norm.lower() + "/"
    for k, v in base_official.items():
      if k in merged_logical:
        continue
      if wd_prefix and k.replace("\\", "/").lower().startswith(wd_prefix):
        continue
      # Only preserve files outside workdir (not deleted workdir files).
      k_parts = k.replace("\\", "/").lower()
      wd_tail = "/" + posixpath.basename(
          session.workdir.replace("\\", "/").rstrip("/")
      ).lower() + "/"
      if wd_tail in k_parts:
        continue
      merged_logical[k] = v
      merged_phys[k] = k
    return merged_logical, merged_phys

  async def _scan_logical_workspace(
      stage_dir: str | None,
      *,
      timeout_sec: int = 45,
      deadline: float | None = None,
  ) -> SnapshotResult:
    if not stage_dir:
      return await scan_workspace_hashes(
          session, timeout_sec=timeout_sec, deadline=deadline
      )
    snap, phys_map = await scan_stage_workspace(
        session, stage_dir, timeout_sec=timeout_sec, deadline=deadline
    )
    if not snap.ok:
      return snap
    logical, _ = _merge_non_workdir_roots(snap.files, phys_map)
    return SnapshotResult(True, logical, "")

  async def verify_candidate(
      candidate: gates.Candidate, review_limit: float
  ) -> gates.Receipt:
    state["round"] += 1
    rno = state["round"]
    cand_fp = candidate.fingerprint()
    expected_full = state["full_by_fp"].get(cand_fp)
    stage_dir: str | None = state["staged_dir_by_fp"].get(cand_fp)
    path_map: dict[str, str] | None = state["path_map_by_fp"].get(cand_fp)
    try:
      pre_full = await _scan_logical_workspace(stage_dir, deadline=review_limit)
      if (
          not pre_full.ok
          or expected_full is None
          or pre_full.files != expected_full
      ):
        await session.log(
            f"[v3] pre-audit full-workspace mismatch or scan error"
            f" ({pre_full.error}); returning UNKNOWN receipt"
        )
        return gates.Receipt(
            candidate_fingerprint="PRE_AUDIT_MISMATCH",
            contract_fingerprint=contract_spec.fingerprint,
            checks={},
            raw_verdict_text="",
            top_verdict=gates.Verdict.UNKNOWN,
        )

      # Host-side deterministic deliverable, archive, JSON, CSV check.
      host_ok, host_issues = await host_check_deliverables(
          session,
          dict(candidate.file_hashes),
          contract_spec=contract_spec,
          deadline=review_limit,
          path_map=path_map,
      )
      if not host_ok:
        await session.log(
            f"[v3] host integrity check errored: {host_issues}; UNKNOWN"
        )
        return gates.Receipt(
            candidate_fingerprint="HOST_CHECK_ERROR",
            contract_fingerprint=contract_spec.fingerprint,
            checks={},
            raw_verdict_text="\n".join(host_issues),
            top_verdict=gates.Verdict.UNKNOWN,
        )

      ledger_status, _, ledger_sha, ledger_lines = (
          await worker.read_ledger_status()
      )
      ledger_preview = await worker.read_ledger_text()
      contract_excerpt = (
          contract_text[:18_000]
          if contract_spec.valid
          else "(MISSING/INVALID independent contract — mark unverified gates UNKNOWN)"
      )
      host_note = (
          "PASS (required deliverables & mechanical archive/JSON/CSV checks passed)"
          if not host_issues
          else "FAIL: " + "; ".join(host_issues[:20])
      )
      mcp_note = (
          f"UNAVAILABLE ({', '.join(registry.failed_servers)})"
          if mcp_unavailable
          else (
              f"CONNECTED ({len(registry.tools_map)} tools)"
              if mcp_configured
              else "NOT CONFIGURED (0 servers)"
          )
      )
      manifest_view = (
          {
              (path_map.get(p, p) if path_map else p): sha
              for p, sha in candidate.file_hashes
          }
          if stage_dir
          else dict(candidate.file_hashes)
      )
      stage_notice = (
          f"Staged Candidate Audit Root: `{stage_dir}` (inspect candidate"
          f" bytes via relative paths or `{stage_dir}/...`; NEVER open"
          f" official `{session.workdir}`)\n"
          if stage_dir
          else ""
      )
      review_prompt = (
          f"## Verification Round {rno}\n"
          f"Candidate Fingerprint: `{cand_fp[:16]}`\n"
          f"Contract Fingerprint: `{contract_spec.fingerprint[:12] or 'MISSING'}`\n"
          f"{stage_notice}"
          f"Host Mechanical Integrity Pre-Check: {host_note}\n"
          f"MCP Server State: {mcp_note}\n\n"
          f"## Original Task Instruction\n{session.instruction}\n\n"
          f"## Independent Governing Contract ({CONTRACT_PATH})\n"
          f"{contract_excerpt}\n\n"
          f"## Final On-Disk Deliverables (full streaming SHA-256)\n"
          f"{_format_manifest(manifest_view)}\n\n"
          f"## Worker Ledger ({LEDGER_PATH}: status={ledger_status},"
          f" lines={ledger_lines}, sha256={ledger_sha[:12]})\n"
          f"{ledger_preview or '(not written)'}\n\n"
          f"## Engineer's Draft Final Summary\n"
          f"{candidate.final_message or '(empty)'}\n\n"
          "Audit ALL SIX GATES directly from the final on-disk bytes now."
          " Output the 6 GATE lines with concrete evidence locators followed by"
          " `VERDICT: PASS`, `VERDICT: FAIL`, or `VERDICT: UNKNOWN`."
      )
      verifier = Agent(
          session, registry, role="verifier", record_final=False, budget=budget
      )
      verifier.staging_dir = stage_dir
      verifier.init_conversation(VERIFIER_SYSTEM, review_prompt)
      step_end = min(review_limit, loop.time() + VERIFIER_MAX_STEP_SEC)
      await session.log(
          f"[v3] starting independent verifier round {rno}"
          f" (budget {int(max(0.0, step_end - loop.time()))}s;"
          f" {budget.summary()})"
      )
      verdict_text = await verifier.run_until_answer(
          stop_reserve=eff_publish_reserve,
          step_deadline_epoch=step_end,
      )
      await session.log(
          f"[v3] verifier round {rno} output: {verdict_text[:1500]}"
      )

      # Any attempted read-only violation by the auditor invalidates the round.
      if verifier.readonly_violations:
        await session.log(
            f"[v3] WARNING: auditor attempted forbidden write in round {rno}"
            f" ({verifier.readonly_violations}); invalidating receipt as UNKNOWN"
        )
        return gates.Receipt(
            candidate_fingerprint="AUDITOR_READONLY_VIOLATION",
            contract_fingerprint=contract_spec.fingerprint,
            checks={},
            raw_verdict_text=verdict_text,
            top_verdict=gates.Verdict.UNKNOWN,
        )

      # Enforce full-workspace read-only invariance (both inputs & deliverables).
      post_full = await _scan_logical_workspace(
          stage_dir, deadline=review_limit
      )
      if not post_full.ok or post_full.files != expected_full:
        await session.log(
            f"[v3] WARNING: post-audit disk mismatch during round {rno}"
            f" ({post_full.error}); invalidating receipt as UNKNOWN"
        )
        return gates.Receipt(
            candidate_fingerprint="POST_AUDIT_MISMATCH",
            contract_fingerprint=contract_spec.fingerprint,
            checks={},
            raw_verdict_text=verdict_text,
            top_verdict=gates.Verdict.UNKNOWN,
        )

      top_verdict, checks = gates.parse_verifier_report(
          verdict_text,
          required_gates=gates.REQUIRED_GATES,
          allow_na_gates=allow_na_gates,
      )
      checks = dict(checks)

      # Host mechanical / required-deliverable failures ALWAYS override GATE1.
      if host_issues:
        checks["GATE1_DELIVERABLES"] = gates.Check(
            gates.Verdict.FAIL, "host_check:" + "; ".join(host_issues[:10])
        )
        top_verdict = gates.Verdict.FAIL
        verdict_text = (
            "HOST MECHANICAL INTEGRITY FAILURES:\n"
            + "\n".join(f"- {x}" for x in host_issues[:20])
            + "\n\n"
            + verdict_text
        )

      # Unavailable MCP server can NEVER be certified PASS or N/A.
      if mcp_unavailable:
        checks["GATE5_MCP_STATE"] = gates.Check(
            gates.Verdict.UNKNOWN,
            "mcp_unavailable:" + ",".join(registry.failed_servers),
        )
        if top_verdict is gates.Verdict.PASS:
          top_verdict = gates.Verdict.UNKNOWN

      # Both pure-MCP and hybrid MCP+file tasks require verified readback evidence.
      mcp_evidence_required = (
          (mcp_configured and not mcp_unavailable) or contract_spec.requires_mcp
      )
      if mcp_evidence_required:
        configured_names = {
            str(s.get("name", ""))
            for s in (getattr(session, "mcp_servers", []) or [])
            if isinstance(s, dict) and s.get("name")
        }
        valid_server_match = (
            not configured_names
            or bool(verifier.mcp_read_servers & configured_names)
        )
        if verifier.mcp_read_calls <= 0 or not valid_server_match:
          checks["GATE5_MCP_STATE"] = gates.Check(
              gates.Verdict.UNKNOWN, "mcp_no_verified_readback"
          )
          if top_verdict is gates.Verdict.PASS:
            top_verdict = gates.Verdict.UNKNOWN
        elif contract_spec.mcp_targets:
          # Match targets strictly against server RESPONSE payloads only
          # (prioritizing structuredContent when present; never request args).
          missing_targets = [
              tgt
              for tgt in contract_spec.mcp_targets
              if not any(
                  _mcp_response_matches_target(
                      str(e.get("text", "")),
                      tgt,
                      structured=e.get("structured"),
                  )
                  for e in verifier.mcp_read_evidence
              )
          ]
          if missing_targets:
            checks["GATE5_MCP_STATE"] = gates.Check(
                gates.Verdict.UNKNOWN,
                "mcp_target_mismatch:" + ",".join(missing_targets[:5]),
            )
            if top_verdict is gates.Verdict.PASS:
              top_verdict = gates.Verdict.UNKNOWN

      if (
          top_verdict in (gates.Verdict.PASS, gates.Verdict.FAIL)
          and not candidate.missing_baseline
          and stage_dir is None
      ):
        state["last_safe"] = candidate

      return gates.Receipt(
          candidate_fingerprint=cand_fp,
          contract_fingerprint=contract_spec.fingerprint,
          checks=checks,
          raw_verdict_text=verdict_text,
          top_verdict=top_verdict,
      )
    finally:
      budget.remaining_audits = max(0, budget.remaining_audits - 1)

  async def repair_candidate(
      candidate: gates.Candidate, receipt: gates.Receipt, repair_limit: float
  ) -> gates.Candidate:
    rno = state["round"]
    if not baseline_backup_ok:
      await session.log(
          "[v3] repair aborted: baseline input backup unavailable"
      )
      return candidate
    if candidate.fingerprint() not in state["backed_up_fps"]:
      ok = await backup_deliverables(
          session,
          dict(candidate.file_hashes),
          candidate.fingerprint()[:16],
          deadline=repair_limit,
      )
      if not ok:
        await session.log(
            "[v3] repair aborted: failed to back up pre-repair snapshot"
        )
        return candidate
      state["backed_up_fps"].add(candidate.fingerprint())

    src_for_stage = (
        state["staged_dir_by_fp"].get(candidate.fingerprint()) or session.workdir
    )
    stage_workdir = posixpath.join(SNAPSHOT_ROOT, f"stage_r{rno}", "workdir")
    stage_ok = await prepare_repair_stage(
        session,
        src_for_stage,
        stage_workdir,
        SNAPSHOT_ROOT,
        deadline=repair_limit,
    )
    if not stage_ok:
      await session.log(
          "[v3] repair aborted: failed to prepare isolated repair staging dir"
      )
      return candidate

    pre_repair_official = state["full_by_fp"].get(state["official_fp"])
    worker.messages.append({
        "role": "user",
        "content": (
            f"An independent Principal Engineering Auditor checked your"
            f" deliverables (Round {rno}) and reported concrete defects:\n\n"
            f"{receipt.raw_verdict_text}\n\n"
            f"ISOLATED REPAIR STAGING: Your workspace copy is isolated at"
            f" `{stage_workdir}`. All relative paths and `{session.workdir}`"
            " edits operate inside this staging copy; verified results will be"
            " promoted atomically to the official deliverables after audit.\n"
            "Fix EVERY verified defect now without regressing any passing hard"
            " constraint or mutating unrelated original input files. Re-verify"
            " programmatically from the FINAL on-disk bytes (and visually via"
            f" `view_image` where applicable), update `{LEDGER_PATH}`, keep"
            " deliverable folders spotless, and reply with your complete"
            " updated final engineering summary."
        ),
    })
    worker.staging_dir = stage_workdir
    try:
      updated_summary = await worker.run_until_answer(
          stop_reserve=eff_publish_reserve + eff_review_reserve,
          step_deadline_epoch=repair_limit,
      )
    finally:
      worker.staging_dir = None
    updated_summary = updated_summary or candidate.final_message

    # Verify whether official workspace remained untouched (isolated staging).
    live_official = await scan_workspace_hashes(session, deadline=repair_limit)
    if not live_official.ok:
      await session.log(
          f"[v3] post-repair official scan failed ({live_official.error});"
          " returning previous candidate"
      )
      return candidate

    if (
        pre_repair_official is not None
        and live_official.files != pre_repair_official
    ):
      # Direct-write fallback (e.g., harness-external mutation): track dirty disk
      # so publish/cancel boundary still rolls back cleanly.
      state["official_dirty"] = True
      new_changed, new_missing = _diff_workspace(
          baseline_hashes, live_official.files, worker.touched_paths
      )
      repaired = gates.Candidate.from_manifest(
          new_changed, updated_summary, missing_baseline=new_missing
      )
      rep_fp = repaired.fingerprint()
      if rep_fp not in state["full_by_fp"]:
        state["full_by_fp"][rep_fp] = dict(live_official.files)
      if rep_fp not in state["backed_up_fps"] and await backup_deliverables(
          session, new_changed, rep_fp[:16], deadline=repair_limit
      ):
        state["backed_up_fps"].add(rep_fp)
      return repaired

    # Normal isolated staging path: official workspace stayed 100% intact!
    stage_snap, stage_phys_map = await scan_stage_workspace(
        session, stage_workdir, deadline=repair_limit
    )
    if not stage_snap.ok:
      await session.log(
          f"[v3] post-repair stage scan failed ({stage_snap.error}); returning"
          " previous candidate"
      )
      return candidate
    logical_full, logical_to_phys = _merge_non_workdir_roots(
        stage_snap.files, stage_phys_map
    )
    new_changed, new_missing = _diff_workspace(
        baseline_hashes, logical_full, worker.touched_paths
    )
    repaired = gates.Candidate.from_manifest(
        new_changed, updated_summary, missing_baseline=new_missing
    )
    rep_fp = repaired.fingerprint()
    if rep_fp == candidate.fingerprint():
      return candidate
    stage_backup_pairs = {
        k: logical_to_phys.get(k, k) for k in new_changed
    }
    if rep_fp not in state["backed_up_fps"]:
      backed_ok = await backup_mapped_deliverables(
          session, stage_backup_pairs, rep_fp[:16], deadline=repair_limit
      )
      if not backed_ok:
        await session.log(
            "[v3] post-repair staged backup failed; discarding unbacked repair"
        )
        return candidate
      state["backed_up_fps"].add(rep_fp)
    state["full_by_fp"][rep_fp] = dict(logical_full)
    state["staged_dir_by_fp"][rep_fp] = stage_workdir
    state["path_map_by_fp"][rep_fp] = dict(logical_to_phys)
    return repaired

  audit_deadline = (
      loop.time() + 1800.0 if task_deadline is None else task_deadline
  )
  # Pure-MCP empty-file exception ONLY when MCP is configured & healthy AND the
  # independent contract requires ZERO filesystem deliverables.
  allow_empty = (
      mcp_configured
      and not mcp_unavailable
      and contract_spec.valid
      and not contract_spec.required_files
  )

  async def _reconcile_disk_to_candidate(
      target: gates.Candidate, pub_deadline: float
  ) -> tuple[bool, bool, str]:
    """Ensures disk matches `target`; returns `(needs_restore, ok, detail)`."""
    if _is_session_cancelled(session):
      return True, False, "session_cancelled"
    expected_full = state["full_by_fp"].get(target.fingerprint())
    live_full = await scan_workspace_hashes(
        session, timeout_sec=30, deadline=pub_deadline
    )
    if not live_full.ok or expected_full is None:
      return True, False, f"scan_failed:{live_full.error}"
    if live_full.files == expected_full:
      state["official_dirty"] = False
      state["official_candidate"] = target
      state["official_fp"] = target.fingerprint()
      return False, True, "already_matched"
    rem_pub = pub_deadline - loop.time()
    if rem_pub < 8.0:
      return True, False, f"insufficient_publish_time:{rem_pub:.1f}s"
    state["official_dirty"] = True
    restored = await restore_deliverables(
        session,
        target.fingerprint()[:16],
        live_full.files,
        baseline_tag=BASELINE_TAG,
        timeout_sec=max(5, min(30, int(rem_pub))),
        deadline=pub_deadline,
    )
    verify_full = await scan_workspace_hashes(
        session, timeout_sec=25, deadline=pub_deadline
    )
    verified = (
        restored and verify_full.ok and verify_full.files == expected_full
    )
    if verified:
      state["official_dirty"] = False
      state["official_candidate"] = target
      state["official_fp"] = target.fingerprint()
    return True, verified, f"restored={restored}, verified={verified}"

  try:
    result = await gates.audit_with_repairs(
        initial_candidate,
        contract_spec.fingerprint,
        gates.REQUIRED_GATES,
        audit_deadline,
        verify_candidate,
        repair_candidate,
        max_repairs=MAX_REPAIR_ROUNDS,
        review_reserve=eff_review_reserve,
        publish_reserve=eff_publish_reserve,
        allow_empty_artifacts=allow_empty,
        cancel_exceptions=(asyncio.CancelledError, taskbridge.Cancelled),
    )
  except (asyncio.CancelledError, taskbridge.Cancelled) as exc:
    is_transport_cancelled = isinstance(
        exc, taskbridge.Cancelled
    ) or _is_session_cancelled(session)
    if is_transport_cancelled:
      # Protocol cancel closes RPC transport immediately: send ZERO follow-up
      # frames. Because repairs ran in isolated staging, official disk stays
      # intact at `official_candidate` unless mutated directly.
      if not state["official_dirty"]:
        session.final_message = state["official_candidate"].final_message
      else:
        session.final_message = (
            "[UNVERIFIED: task cancelled by evaluator while official workspace"
            " was mutating; prior summary withheld]"
        )
      raise
    safe_target: gates.Candidate = state["last_safe"]
    cancel_deadline = loop.time() + max(15.0, min(45.0, eff_publish_reserve))
    try:
      _, ok_cancel, detail_cancel = await _reconcile_disk_to_candidate(
          safe_target, cancel_deadline
      )
      await session.log(
          f"[v3] cancelled during audit; rolled back to"
          f" {safe_target.fingerprint()[:12]} ({detail_cancel})"
      )
      if ok_cancel:
        session.final_message = safe_target.final_message
      else:
        session.final_message = (
            "[UNVERIFIED: task cancelled during repair and rollback could not"
            f" be verified ({detail_cancel})]"
        )
    except Exception:
      session.final_message = (
          "[UNVERIFIED: task cancelled during repair; disk state unverified]"
      )
    raise

  if _is_session_cancelled(session):
    if not state["official_dirty"]:
      session.final_message = state["official_candidate"].final_message
    else:
      session.final_message = (
          "[UNVERIFIED: task cancelled before publish; prior summary withheld]"
      )
    raise taskbridge.Cancelled()

  # Never promote an uncertified staged candidate (FAIL/UNKNOWN) over an intact
  # official workspace; only promote staged repairs that achieved PASS.
  publish_target = result.candidate
  if (
      result.candidate.fingerprint() in state["staged_dir_by_fp"]
      and result.verdict is not gates.Verdict.PASS
  ):
    publish_target = state["official_candidate"]

  # Unified publish & rollback phase under a single absolute deadline.
  publish_deadline = (
      task_deadline
      if task_deadline is not None
      else loop.time() + eff_publish_reserve
  )
  try:
    needs_restore, disk_ok, detail = await _reconcile_disk_to_candidate(
        publish_target, publish_deadline
    )
  except taskbridge.Cancelled:
    if not state["official_dirty"]:
      session.final_message = state["official_candidate"].final_message
    else:
      session.final_message = (
          "[UNVERIFIED: task cancelled during publish; disk state unverified]"
      )
    raise

  final_verdict = result.verdict
  final_certified = result.certified_fingerprint
  published_message = publish_target.final_message

  if needs_restore:
    action_lbl = (
        "promoted staged candidate"
        if publish_target.fingerprint() in state["staged_dir_by_fp"]
        else "rolled back unverified tail edit to candidate"
    )
    await session.log(
        f"[v3] {action_lbl}"
        f" {publish_target.fingerprint()[:12]} ({detail})"
    )
  if not disk_ok:
    final_verdict = gates.Verdict.UNKNOWN
    final_certified = None
    kept_prev = False
    prev_cand: gates.Candidate = state["official_candidate"]
    prev_expected = state["full_by_fp"].get(state["official_fp"])
    if (
        publish_target.fingerprint() != state["official_fp"]
        and prev_expected is not None
        and not _is_session_cancelled(session)
    ):
      await recover_pending_publish(
          session, timeout_sec=15, deadline=publish_deadline
      )
      check_prev = await scan_workspace_hashes(
          session, timeout_sec=15, deadline=publish_deadline
      )
      if check_prev.ok and check_prev.files == prev_expected:
        state["official_dirty"] = False
        published_message = prev_cand.final_message
        kept_prev = True
        await session.log(
            f"[v3] staged publish failed ({detail}); official disk verified"
            f" intact at previous candidate {prev_cand.fingerprint()[:12]}"
        )
    if not kept_prev:
      published_message = (
          "[UNVERIFIED: final disk state could not be verified/restored"
          f" ({detail}); prior summary withheld to avoid disk/summary mismatch]"
      )

  session.final_message = published_message
  await session.log(
      f"[v3] audit complete: verdict={final_verdict.value},"
      f" history={[v.value for v in result.history]},"
      f" certified={bool(final_certified)};"
      f" {budget.summary()}"
  )
  return published_message


if __name__ == "__main__":
  taskbridge.run(solve)
