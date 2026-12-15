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

Architectural upgrades in v3 (task-agnostic, fair-play compliant):
1. Strict 3-state verification (`PASS / FAIL / UNKNOWN`) bound to cryptographic
   fingerprints of final on-disk deliverable bytes + final_message (`gates.py`).
2. Blind independent requirement extraction BEFORE the Verifier sees Worker
   claims or ledger, followed by bidirectional requirement-vs-deliverable
   reconciliation, archive/formula checks, and full-scenario recomputation.
3. Monotone `loop.time()` absolute phase deadlines across Worker, Verifier,
   retries, bash timeouts, and compaction, with reserved verification/publish
   windows and mandatory post-repair re-verification + snapshot rollback.
4. Read-only Verifier enforcement: no file-write tools, fail-closed read-only
   MCP tool filtering, and pre/post deliverable hash invariance check.
5. Shared cross-role `TokenBudget` admission control (`admit()`) with dedicated
   verifier reserve so no single phase can starve audit or cause runaway spend.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import os
import posixpath
import re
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
COMPACT_AT_TOKENS = int(os.environ.get("COMPACT_AT_TOKENS", "450000"))
MAX_TASK_TOKENS = int(os.environ.get("MAX_TASK_TOKENS", "22000000"))
VERIFIER_TOKEN_RESERVE_PCT = float(
    os.environ.get("VERIFIER_TOKEN_RESERVE_PCT", "0.20")
)
TOOL_RESULT_CHARS = 32_000
DIRECT_MCP_CHARS = 65_000
MAX_TOOLS = 128
KEEP_RECENT_RESULTS = 14
FINISH_MARGIN_SEC = 180
VERIFY_MIN_TOTAL_SEC = int(os.environ.get("VERIFY_MIN_TOTAL_SEC", "1200"))
VERIFY_MIN_LEFT_SEC = int(os.environ.get("VERIFY_MIN_LEFT_SEC", "420"))
MAX_VERIFY_ROUNDS = int(os.environ.get("MAX_VERIFY_ROUNDS", "2"))
VERIFY_RESERVE_PCT = float(os.environ.get("VERIFY_RESERVE_PCT", "0.24"))
VERIFY_RESERVE_MIN_SEC = int(os.environ.get("VERIFY_RESERVE_MIN_SEC", "540"))
VERIFY_RESERVE_MAX_SEC = int(os.environ.get("VERIFY_RESERVE_MAX_SEC", "1800"))
REVIEW_RESERVE_SEC = int(os.environ.get("REVIEW_RESERVE_SEC", "240"))
PUBLISH_RESERVE_SEC = int(os.environ.get("PUBLISH_RESERVE_SEC", "90"))
VERIFIER_MAX_STEP_SEC = int(os.environ.get("VERIFIER_MAX_STEP_SEC", "600"))
CONTRACT_MAX_STEP_SEC = int(os.environ.get("CONTRACT_MAX_STEP_SEC", "300"))
LEDGER_PATH = "/tmp/_ple_work/ledger.md"
CONTRACT_PATH = "/tmp/_ple_verify/independent_contract.md"
SNAPSHOT_ROOT = "/tmp/_ple_work/snapshots"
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
- Keep ALL scratch scripts, helper files, and intermediate renders strictly inside `/tmp/_ple_work/` so deliverable directories stay spotless.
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

CONTRACT_EXTRACTOR_SYSTEM = """You are an independent Principal Engineering Auditor performing Phase A (Blind Requirement Extraction) inside an isolated Linux container with no internet access. Your tools are STRICTLY READ-ONLY: bash (read-only inspection and scripts in `/tmp/_ple_verify/` only), read_file, and view_image.{mcp}

CRITICAL INDEPENDENCE RULES:
1. You have NOT been shown the Worker engineer's summary or ledger. Do NOT read `/tmp/_ple_work/ledger.md` or judge the deliverables yet.
2. Inspect ONLY the original task prompt, raw input files/drawings/amendments, and read-only MCP state to independently build the governing engineering contract.
3. NEVER modify, create, move, or delete any file outside `/tmp/_ple_verify/` and NEVER call mutating MCP actions.
4. Write a concise, structured contract file to `/tmp/_ple_verify/independent_contract.md` (via bash heredoc/python inside `/tmp/_ple_verify/`) containing:
   - Exact required deliverable paths, formats, archive members, and required schemas/columns;
   - Complete list of HARD engineering constraints, governing site/code factors, boolean obligations, exclusions, and GLOBAL/SHARED clauses (with exact source file/page/email anchors, applicable objects/scenarios, limits, and units);
   - Required calculations, full-scenario envelopes, spatial clearance/source-to-load reachability checks, register/takeoff reconciliation checks, and MCP world-app actions.
5. Finish quickly and concisely by outputting a short confirmation summarizing the contract item count and key governing sources (no tool call)."""

VERIFIER_SYSTEM = """You are an independent, adversarial Principal Engineering Auditor reviewing another engineer's deliverables inside an isolated Linux container with no internet access. Your tools are STRICTLY READ-ONLY: bash (read-only inspection and check scripts ONLY inside `/tmp/_ple_verify/`), read_file, and view_image.{mcp}

STRICT AUDITOR RULES:
1. NEVER modify, create, move, or delete any file outside `/tmp/_ple_verify/` and NEVER perform write/send/create/delete actions on MCP apps. Any mutation to deliverable files invalidates the entire audit!
2. Do NOT trust the engineer's claims, ledger, or summary without direct verification against the raw input files, your independent contract (`/tmp/_ple_verify/independent_contract.md`), the FINAL ON-DISK DELIVERABLE BYTES, and read-only MCP state.
3. Audit ALL SIX GATES methodically from the final on-disk bytes:
   - GATE1_DELIVERABLES (Paths, Packaging & File Integrity): Verify every requested deliverable exists at the EXACT required path, is non-empty, opens cleanly with Python (`zipfile`, `openpyxl`, `python-docx`, `pypdf`/`fitz`, `ezdxf`, `ifcopenshell`, `json`/`csv`), has valid CRC/no duplicate or stray archive members, and matches required directory/member schemas.
   - GATE2_DATA_VISUAL (Formulas, Cached Values, Cross-File Consistency & Visuals): For `.xlsx`, verify zero formula errors (`#REF!`, `#DIV/0!`, `#VALUE!`, `#NAME?`, `#N/A`, `#NUM!`) and populated cached values (`data_only=True`). Check cross-file totals, keys, counts, and unit consistency. For drawings/PDFs/CAD/plots, render to `/tmp/_ple_verify/` and inspect visually with `view_image` where visual correctness matters.
   - GATE3_CONSTRAINTS_RECALC (Independent Contract Reconciliation & Hard-Constraint Recomputation — G=1):
     a) Reconcile your independent contract (`/tmp/_ple_verify/independent_contract.md`) bidirectionally against the final deliverables (and any required compliance/constraint register): flag EVERY missing hard constraint, missing GLOBAL/SHARED clause across any scenario/circuit/item, wrong/stale row, unit mismatch, or unsubstantiated entry.
     b) Write an independent Python verification script in `/tmp/_ple_verify/` to recompute governing engineering values directly from raw inputs and FINAL deliverable bytes across ALL scenarios/cases — check loads, safety factors, voltage drops, ampacities, settlements, schedules, AND for any spatial/routing task verify BOTH true physical envelope clearances (zero hard clashes) AND physical source-anchor connection + end-to-end source-to-load reachability.
   - GATE4_COMPLETENESS_SCOPE (Rubric Completeness & Crisp Dispositions — O'): Check every explicit prompt question, edge case, stakeholder request, and scope boundary (what IS in scope vs. ruled out). Flag missing items or vague hedging.
   - GATE5_MCP_STATE (Read-Only MCP Verification): If the task uses MCP apps, inspect (read-only) whether required emails/replies, tracker closures, work packages, or updates were actually executed and match the engineering results. If no MCP tools apply to the task, mark `GATE5_MCP_STATE: N/A | no MCP servers for this task`.
   - GATE6_CLEANLINESS_SUMMARY (Workspace Cleanliness & Final Summary Accuracy): Confirm zero stray scratch files pollute deliverable directories, and confirm the engineer's draft final summary accurately matches the FINAL on-disk deliverable numbers, paths, dispositions, and citations.

STRICT OUTPUT FORMAT (REQUIRED — PARSED BY MACHINE):
Output one line per gate citing concrete verified evidence (exact file path, script result, cell/row/page, or MCP record), followed by the final VERDICT line:
GATE1_DELIVERABLES: PASS|FAIL|UNKNOWN | <concrete evidence locator>
GATE2_DATA_VISUAL: PASS|FAIL|UNKNOWN | <concrete evidence locator>
GATE3_CONSTRAINTS_RECALC: PASS|FAIL|UNKNOWN | <concrete evidence locator>
GATE4_COMPLETENESS_SCOPE: PASS|FAIL|UNKNOWN | <concrete evidence locator>
GATE5_MCP_STATE: PASS|FAIL|UNKNOWN|N/A | <concrete evidence locator>
GATE6_CLEANLINESS_SUMMARY: PASS|FAIL|UNKNOWN | <concrete evidence locator>
VERDICT: PASS  (ONLY if ALL applicable gates are PASS with zero material defects!)
— OR —
VERDICT: FAIL
followed by a concise numbered list of concrete, actionable defects (each citing exact path/member/row/calculation/clause and exact fix required).
If you could not verify a required gate due to missing inputs or time, mark that gate UNKNOWN and output `VERDICT: UNKNOWN` — NEVER output `VERDICT: PASS` with caveats or unverified gates."""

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

  async def start(self) -> None:
    """Initializes the MCP session and fetches the server's tool list."""
    await self.initialize()
    self.tools = await self.list_tools()

  async def call(
      self, name: str, arguments: dict[str, Any]
  ) -> tuple[str, list[tuple[str, str, str]]]:
    """Calls tool `name` and returns `(text, extracted_images)`."""
    result = await self.call_tool(name, arguments)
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
    return (f"error: {text}" if result.get("isError") else text), images


class MCPRegistry:
  """Shared MCP connections and tool registry reused by Worker and Verifier."""

  def __init__(self, session: taskbridge.Session):
    self.session = session
    self.tools_map: dict[str, tuple[MCPServer, dict[str, Any]]] = {}
    self.readonly_names: frozenset[str] = frozenset()
    self.direct_functions: list[dict[str, Any]] = []
    self.readonly_direct_functions: list[dict[str, Any]] = []
    self.prompt_section = ""
    self.readonly_prompt_section = ""
    self.uses_catalog = False
    self.readonly_uses_catalog = False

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
            t.get("name") or name, str(t.get("description") or "")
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

  async def connect(self) -> None:
    """Connects to all MCP servers exposed by the task container."""
    for spec in self.session.mcp_servers:
      server = MCPServer(self.session, spec)
      try:
        await server.start()
      except (taskbridge.TaskError, RuntimeError, ValueError) as exc:
        await self.session.log(f"MCP server {server.name} unavailable: {exc}")
        continue
      for t in server.tools:
        name = re.sub(r"[^A-Za-z0-9_-]", "_", f"{server.name}__{t['name']}")
        self.tools_map[unique_name(name, self.tools_map)] = (server, t)
      await self.session.log(
          f"MCP server {server.name}: {len(server.tools)} tools"
      )
    self._rebuild_views()
    if self.tools_map:
      await self.session.log(
          f"MCP tools total={len(self.tools_map)},"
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
        {
            k: v
            for k, v in self.tools_map.items()
            if k in self.readonly_names
        }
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


_SNAPSHOT_PY = r"""
import hashlib, json, os, sys
roots = json.loads(sys.argv[1])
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
for root in seen_roots:
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in skip_dirs and not d.startswith(".ple_")]
        for fn in fns:
            p = os.path.join(dp, fn)
            try:
                if os.path.islink(p) or not os.path.isfile(p):
                    continue
                st = os.stat(p)
                h = hashlib.sha256()
                if st.st_size <= 64 * 1024 * 1024:
                    with open(p, "rb") as f:
                        while True:
                            chunk = f.read(1 << 20)
                            if not chunk:
                                break
                            h.update(chunk)
                else:
                    h.update(f"LARGE:{st.st_size}:{st.st_mtime_ns}".encode())
                    with open(p, "rb") as f:
                        h.update(f.read(65536))
                        f.seek(max(0, st.st_size - 65536))
                        h.update(f.read(65536))
                out[p] = h.hexdigest()
            except OSError:
                continue
print(json.dumps(out, sort_keys=True))
"""

_BACKUP_PY = r"""
import json, os, shutil, sys
snap_dir = sys.argv[1]
paths = json.loads(sys.argv[2])
os.makedirs(snap_dir, exist_ok=True)
saved = []
for idx, p in enumerate(paths):
    if os.path.isfile(p):
        dst = os.path.join(snap_dir, f"f_{idx}")
        shutil.copy2(p, dst)
        saved.append([p, dst])
with open(os.path.join(snap_dir, "manifest.json"), "w", encoding="utf-8") as f:
    json.dump(saved, f)
print(len(saved))
"""

_RESTORE_PY = r"""
import json, os, shutil, sys
snap_dir = sys.argv[1]
current_paths = json.loads(sys.argv[2])
mf = os.path.join(snap_dir, "manifest.json")
if not os.path.isfile(mf):
    sys.exit(2)
with open(mf, "r", encoding="utf-8") as f:
    saved = json.load(f)
keep = {p for p, _ in saved}
for p in current_paths:
    if p not in keep and os.path.isfile(p):
        try:
            os.remove(p)
        except OSError:
            pass
for p, src in saved:
    os.makedirs(os.path.dirname(p) or "/", exist_ok=True)
    shutil.copy2(src, p)
print(len(saved))
"""


def _deliverable_roots(session: taskbridge.Session) -> list[str]:
  return [
      session.workdir,
      "/app",
      "/filesystem",
      "/workspace",
      "/output",
  ]


async def scan_workspace_hashes(
    session: taskbridge.Session, timeout_sec: int = 30
) -> dict[str, str]:
  """Read-only SHA-256 scan of deliverable roots inside the task container."""
  roots_json = json.dumps(_deliverable_roots(session))
  cmd = f"python3 -c {json.dumps(_SNAPSHOT_PY)} {json.dumps(roots_json)}"
  try:
    res = await session.exec(cmd, max(5, int(timeout_sec)))
  except (taskbridge.TaskError, RuntimeError, ValueError):
    return {}
  if res.get("exit_code") != 0:
    return {}
  raw = (res.get("output") or "").strip()
  # Extract trailing JSON object in case any shell startup message appeared.
  idx = raw.rfind("{")
  if idx < 0:
    return {}
  try:
    parsed = json.loads(raw[idx:])
    return (
        {str(k): str(v) for k, v in parsed.items()}
        if isinstance(parsed, dict)
        else {}
    )
  except ValueError:
    return {}


async def snapshot_deliverables(
    session: taskbridge.Session,
    baseline: dict[str, str],
    touched_paths: list[str] | None = None,
    timeout_sec: int = 30,
) -> dict[str, str]:
  """Returns `{path: sha256}` for all files created or modified since baseline."""
  current = await scan_workspace_hashes(session, timeout_sec=timeout_sec)
  changed = {
      p: h for p, h in current.items() if baseline.get(p) != h
  }
  if touched_paths:
    for p in touched_paths:
      if p in current and p not in changed:
        changed[p] = current[p]
  return changed


async def backup_deliverables(
    session: taskbridge.Session,
    deliverables: dict[str, str],
    tag: str,
    timeout_sec: int = 30,
) -> bool:
  """Copies current on-disk deliverable files into `/tmp/_ple_work/snapshots/<tag>`."""
  snap_dir = posixpath.join(SNAPSHOT_ROOT, re.sub(r"[^A-Za-z0-9_.-]", "_", tag))
  paths_json = json.dumps(sorted(deliverables.keys()))
  cmd = (
      f"python3 -c {json.dumps(_BACKUP_PY)}"
      f" {json.dumps(snap_dir)} {json.dumps(paths_json)}"
  )
  try:
    res = await session.exec(cmd, max(5, int(timeout_sec)))
    return res.get("exit_code") == 0
  except (taskbridge.TaskError, RuntimeError, ValueError):
    return False


async def restore_deliverables(
    session: taskbridge.Session,
    tag: str,
    current_deliverables: dict[str, str],
    timeout_sec: int = 30,
) -> bool:
  """Restores deliverable files from a previously backed-up snapshot tag."""
  snap_dir = posixpath.join(SNAPSHOT_ROOT, re.sub(r"[^A-Za-z0-9_.-]", "_", tag))
  cur_json = json.dumps(sorted(current_deliverables.keys()))
  cmd = (
      f"python3 -c {json.dumps(_RESTORE_PY)}"
      f" {json.dumps(snap_dir)} {json.dumps(cur_json)}"
  )
  try:
    res = await session.exec(cmd, max(5, int(timeout_sec)))
    return res.get("exit_code") == 0
  except (taskbridge.TaskError, RuntimeError, ValueError):
    return False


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
    """Returns formatted ledger content with full-file metadata (no silent cut)."""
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

      est_input = max(self.prompt_tokens, self.estimate_prompt_tokens())
      if not self.budget.can_admit(
          self.role, est_input, min(self.output_limit(), 16384)
      ):
        await self.session.log(
            f"[{self.role}] token budget cap reached ({self.budget.summary()})"
        )
        return await self.finish(
            "Token budget for this phase is reached.",
            step_deadline=step_deadline_epoch,
            bypass_role_reserve=True,
        )

      try:
        reply = await self.complete(
            reserve=reserve,
            head=head,
            step_deadline=step_deadline_epoch,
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
    """Prompts the model for a final answer without tools when budget is up."""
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
      finish_deadline = min(finish_deadline, max(loop.time() + 5.0, step_deadline))
    if not bypass_role_reserve and self.budget.enabled and self.budget.remaining < 4096:
      return self.session.final_message if self.record_final else ""
    try:
      reply = await self.complete(
          tool_choice="none",
          reserve=5.0,
          head="",
          step_deadline=finish_deadline,
      )
      text = visible(reply.text)
    except (CutOff, openai.OpenAIError, OutOfTime):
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
        )
        if reply.finish is None:
          raise StreamCut("the stream ended without a finish reason")
        await self.record(reply)
        return reply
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

  def estimate_prompt_tokens(self) -> int:
    """Estimates tokens cleanly without over-counting base64 image payloads."""
    total_chars = 0
    image_tokens = 0
    for m in self.messages:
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
    return total_chars // 4 + image_tokens

  async def stream(
      self,
      messages: list[dict[str, Any]],
      tool_choice: str,
      reserve: float,
      head: str | None = None,
      step_deadline: float | None = None,
  ) -> Reply:
    rem = self._remaining_sec(reserve=reserve, step_deadline=step_deadline)
    if rem is not None and rem < 1.0:
      raise CutOff()
    budget = None if rem is None else max(1.0, rem)
    self.max_output = self.output_limit()
    reply = Reply()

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
      await asyncio.wait_for(read(), budget)
    except (asyncio.TimeoutError, asyncio.CancelledError) as exc:
      if self.record_final and head is not None:
        self.session.final_message = (
            visible(head + reply.text) or self.session.final_message
        )
      if isinstance(exc, asyncio.CancelledError):
        raise
      raise CutOff() from None
    except openai.APIError as exc:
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
    for n, call in reply.calls.items():
      call["id"] = call["id"] or f"call_{n}_{len(self.messages)}"
      call["name"] = call["name"].split("<|")[0].strip()
    return reply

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

  async def record(self, reply: Reply) -> None:
    if reply.usage is None:
      est_in = self.estimate_prompt_tokens()
      est_out = max(
          256,
          (len(reply.text) + len(reply.reasoning)) // 4
          + sum(len(c.get("arguments", "")) // 4 for c in reply.calls.values()),
      )
      self.prompt_tokens = est_in
      self.budget.debit(self.role, est_in, est_out, 0)
      return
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
    self.budget.debit(self.role, p_tok, c_tok, cached)
    await self.report(reply)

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
    try:
      if name == "mcp_call":
        name, args = str(args.get("tool", "")), args.get("arguments") or {}
        args = json.loads(args) if isinstance(args, str) else args
        if name not in self.registry.tools_map:
          return f"error: no tool named {name!r}; use mcp_find"
      if name in self.registry.tools_map:
        if self.readonly and name not in self.registry.readonly_names:
          return (
              f"error: {self.role} is read-only; mutating MCP tool {name!r}"
              " is blocked"
          )
        server, t = self.registry.tools_map[name]
        text, images = await server.call(t["name"], args)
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
    return posixpath.normpath(
        path
        if path.startswith("/")
        else posixpath.join(self.session.workdir, path)
    )

  async def bash(
      self,
      command: str,
      timeout_sec: int = 180,
      *,
      step_deadline: float | None = None,
  ) -> str:
    cap = int(self.session.limits.get("exec_timeout_sec") or 600)
    rem = self._remaining_sec(
        reserve=self.finish_margin, step_deadline=step_deadline
    )
    if rem is not None:
      cap = min(cap, max(1, int(rem)))
    result = await self.session.exec(
        command, taskbridge.positive_int(timeout_sec, 180, cap)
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
    size = await self.session.write_file(
        resolved, content, append=bool(append)
    )
    if not resolved.startswith("/tmp/") and resolved not in self.touched_paths:
      self.touched_paths.append(resolved)
    return f"{resolved} now holds {size} bytes"

  async def edit_file(
      self, path: str, old_text: str, new_text: str, replace_all: bool = False
  ) -> str:
    resolved = self.path(path)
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
    if not resolved.startswith("/tmp/") and resolved not in self.touched_paths:
      self.touched_paths.append(resolved)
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
    except (openai.APIError, StreamCut, asyncio.TimeoutError) as exc:
      await self.session.log(
          f"[{self.role}] context: notes failed"
          f" ({str(exc)[:200] or 'out of time'})"
      )
      return bool(cuts)
    await self.record(notes)
    if notes.finish is None:
      return bool(cuts)
    text = visible(notes.text)
    if not text:
      return bool(cuts)
    if notes.finish == "length":
      text += "\n[the notes were cut off at the output limit]"
    ledger = await self.read_ledger_text()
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


def parse_verifier_verdict(text: str) -> gates.Verdict:
  """Convenience strict 3-state verdict helper (never false-PASS)."""
  verdict, _ = gates.parse_verifier_report(text)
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
  """Runs Worker + Blind Contract Extraction + Audited Repair Loop."""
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

  # Capture pre-work baseline hashes so Candidate fingerprints real on-disk bytes.
  baseline_hashes = await scan_workspace_hashes(session)
  registry = MCPRegistry(session)
  await registry.connect()

  verify_enabled = MAX_VERIFY_ROUNDS > 0 and (
      total_time is None or total_time >= VERIFY_MIN_TOTAL_SEC
  )
  verify_window = (
      0.0
      if not verify_enabled or total_time is None
      else min(
          float(VERIFY_RESERVE_MAX_SEC),
          max(float(VERIFY_RESERVE_MIN_SEC), total_time * VERIFY_RESERVE_PCT),
      )
  )
  worker_deadline = (
      None
      if task_deadline is None or not verify_enabled
      else max(loop.time() + 120.0, task_deadline - verify_window)
  )

  worker = Agent(
      session, registry, role="worker", record_final=True, budget=budget
  )
  worker.init_conversation(WORKER_SYSTEM, session.instruction)
  summary = await worker.run_until_answer(step_deadline_epoch=worker_deadline)
  summary = summary or session.final_message

  if not verify_enabled:
    await session.log(f"[v3] verifier skipped (short task); {budget.summary()}")
    return summary

  left_now = session.time_left()
  if left_now is not None and left_now < VERIFY_MIN_LEFT_SEC:
    await session.log(
        f"[v3] verifier skipped: only {int(left_now)}s left; {budget.summary()}"
    )
    return summary

  # Snapshot initial deliverables on disk and back them up by fingerprint.
  initial_files = await snapshot_deliverables(
      session, baseline_hashes, worker.touched_paths
  )
  initial_candidate = gates.Candidate.from_manifest(initial_files, summary)
  await backup_deliverables(
      session, initial_files, initial_candidate.fingerprint()[:16]
  )

  # Phase A: Independent blind contract extraction BEFORE viewing Worker output.
  contract_deadline = (
      loop.time() + CONTRACT_MAX_STEP_SEC
      if task_deadline is None
      else min(
          loop.time() + CONTRACT_MAX_STEP_SEC,
          task_deadline - PUBLISH_RESERVE_SEC - REVIEW_RESERVE_SEC,
      )
  )
  contract_text = ""
  if loop.time() + 60.0 < contract_deadline:
    extractor = Agent(
        session, registry, role="contract", record_final=False, budget=budget
    )
    extractor.init_conversation(
        CONTRACT_EXTRACTOR_SYSTEM,
        f"## Original Task Instruction\n{session.instruction}\n\n"
        f"Build the independent governing contract at `{CONTRACT_PATH}` from"
        " the raw inputs and read-only MCP state now. Do NOT read"
        f" `{LEDGER_PATH}`.",
    )
    await session.log("[v3] starting blind independent contract extraction")
    contract_summary = await extractor.run_until_answer(
        stop_reserve=PUBLISH_RESERVE_SEC + REVIEW_RESERVE_SEC,
        step_deadline_epoch=contract_deadline,
    )
    try:
      raw_contract = await session.read_file(CONTRACT_PATH)
      contract_text = raw_contract.decode("utf-8", "replace").strip()
    except (taskbridge.TaskError, ValueError, RuntimeError):
      contract_text = contract_summary.strip()

  contract_material = contract_text or session.instruction
  contract_fingerprint = hashlib.sha256(
      contract_material.encode("utf-8")
  ).hexdigest()
  await session.log(
      f"[v3] contract fingerprint={contract_fingerprint[:12]}"
      f" ({len(contract_material)} chars); {budget.summary()}"
  )

  # Track latest on-disk deliverables so rollback can restore last_reviewed.
  state = {
      "round": 0,
      "disk_files": dict(initial_files),
      "disk_fp": initial_candidate.fingerprint(),
  }

  async def verify_candidate(
      candidate: gates.Candidate, review_limit: float
  ) -> gates.Receipt:
    state["round"] += 1
    rno = state["round"]
    pre_hashes = await snapshot_deliverables(
        session, baseline_hashes, worker.touched_paths
    )
    ledger_status, _, ledger_sha, ledger_lines = (
        await worker.read_ledger_status()
    )
    ledger_preview = await worker.read_ledger_text()
    contract_excerpt = (
        contract_text[:18_000]
        if contract_text
        else "(no separate contract file; derive directly from task instruction"
        " and raw input files)"
    )
    review_prompt = (
        f"## Verification Round {rno}\n"
        f"Candidate Fingerprint: `{candidate.fingerprint()[:16]}`\n"
        f"Contract Fingerprint: `{contract_fingerprint[:12]}`\n\n"
        f"## Original Task Instruction\n{session.instruction}\n\n"
        f"## Independent Governing Contract ({CONTRACT_PATH})\n"
        f"{contract_excerpt}\n\n"
        f"## Final On-Disk Deliverables (SHA-256 verified)\n"
        f"{_format_manifest(dict(candidate.file_hashes))}\n\n"
        f"## Worker Ledger ({LEDGER_PATH}: status={ledger_status},"
        f" lines={ledger_lines}, sha256={ledger_sha[:12]})\n"
        f"{ledger_preview or '(not written)'}\n\n"
        f"## Engineer's Draft Final Summary\n"
        f"{candidate.final_message or '(empty)'}\n\n"
        "Audit ALL SIX GATES directly from the final on-disk bytes now. Output"
        " the 6 GATE lines with concrete evidence locators followed by"
        " `VERDICT: PASS`, `VERDICT: FAIL`, or `VERDICT: UNKNOWN`."
    )
    verifier = Agent(
        session, registry, role="verifier", record_final=False, budget=budget
    )
    verifier.init_conversation(VERIFIER_SYSTEM, review_prompt)
    step_end = min(review_limit, loop.time() + VERIFIER_MAX_STEP_SEC)
    await session.log(
        f"[v3] starting independent verifier round {rno}"
        f" (budget {int(max(0.0, step_end - loop.time()))}s;"
        f" {budget.summary()})"
    )
    verdict_text = await verifier.run_until_answer(
        stop_reserve=PUBLISH_RESERVE_SEC,
        step_deadline_epoch=step_end,
    )
    await session.log(f"[v3] verifier round {rno} output: {verdict_text[:1500]}")

    # Enforce read-only invariance: if Verifier mutated deliverables, invalidate.
    post_hashes = await snapshot_deliverables(
        session, baseline_hashes, worker.touched_paths
    )
    if post_hashes != pre_hashes:
      await session.log(
          f"[v3] WARNING: deliverable hashes changed during verifier round"
          f" {rno}; invalidating receipt as UNKNOWN"
      )
      return gates.Receipt(
          candidate_fingerprint="MUTATED_DURING_AUDIT",
          contract_fingerprint=contract_fingerprint,
          checks={},
          raw_verdict_text=verdict_text,
          top_verdict=gates.Verdict.UNKNOWN,
      )

    top_verdict, checks = gates.parse_verifier_report(
        verdict_text,
        required_gates=gates.REQUIRED_GATES,
    )
    return gates.Receipt(
        candidate_fingerprint=candidate.fingerprint(),
        contract_fingerprint=contract_fingerprint,
        checks=checks,
        raw_verdict_text=verdict_text,
        top_verdict=top_verdict,
    )

  async def repair_candidate(
      candidate: gates.Candidate, receipt: gates.Receipt, repair_limit: float
  ) -> gates.Candidate:
    rno = state["round"]
    await backup_deliverables(
        session, state["disk_files"], candidate.fingerprint()[:16]
    )
    worker.messages.append({
        "role": "user",
        "content": (
            f"An independent Principal Engineering Auditor checked your"
            f" deliverables (Round {rno}) and reported concrete defects:\n\n"
            f"{receipt.raw_verdict_text}\n\n"
            "Fix EVERY verified defect now without regressing any passing hard"
            " constraint. Re-verify programmatically from the FINAL on-disk"
            " bytes (and visually via `view_image` where applicable), update"
            f" `{LEDGER_PATH}`, keep deliverable folders spotless, and reply"
            " with your complete updated final engineering summary."
        ),
    })
    updated_summary = await worker.run_until_answer(
        stop_reserve=PUBLISH_RESERVE_SEC + REVIEW_RESERVE_SEC,
        step_deadline_epoch=repair_limit,
    )
    updated_summary = updated_summary or candidate.final_message
    new_files = await snapshot_deliverables(
        session, baseline_hashes, worker.touched_paths
    )
    repaired = gates.Candidate.from_manifest(new_files, updated_summary)
    await backup_deliverables(session, new_files, repaired.fingerprint()[:16])
    state["disk_files"] = dict(new_files)
    state["disk_fp"] = repaired.fingerprint()
    return repaired

  audit_deadline = (
      loop.time() + 1800.0 if task_deadline is None else task_deadline
  )
  result = await gates.audit_with_repairs(
      initial_candidate,
      contract_fingerprint,
      gates.REQUIRED_GATES,
      audit_deadline,
      verify_candidate,
      repair_candidate,
      max_repairs=MAX_VERIFY_ROUNDS,
      review_reserve=float(REVIEW_RESERVE_SEC),
      publish_reserve=float(PUBLISH_RESERVE_SEC),
  )

  # Re-scan live disk after audit_with_repairs so even a cancelled/timed-out
  # repair that partially mutated disk is detected and cleanly rolled back.
  live_files = await snapshot_deliverables(
      session, baseline_hashes, worker.touched_paths
  )
  if sorted(live_files.items()) != list(result.candidate.file_hashes):
    restored = await restore_deliverables(
        session, result.candidate.fingerprint()[:16], live_files
    )
    await session.log(
        f"[v3] rolled back unverified tail edit to candidate"
        f" {result.candidate.fingerprint()[:12]} (restored={restored})"
    )

  session.final_message = result.candidate.final_message
  await session.log(
      f"[v3] audit complete: verdict={result.verdict.value},"
      f" history={[v.value for v in result.history]},"
      f" certified={bool(result.certified_fingerprint)};"
      f" {budget.summary()}"
  )
  return result.candidate.final_message


if __name__ == "__main__":
  taskbridge.run(solve)
