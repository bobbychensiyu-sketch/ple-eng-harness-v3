# Copyright 2026 Chen Siyu (ple-eng-verifier v3)
# Co-engineered by Anni & Lucky with strict 3-state verification gates.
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

"""Verification gates, candidate fingerprinting, verdict parsing, and budgets.

Strictly task-agnostic: no task IDs, hardcoded dev paths, reference files,
or scorer inputs. All checks operate solely on the current task's deliverables,
independent contract, host checks, receipts, and runtime budgets.
"""

from __future__ import annotations

import asyncio
from collections import Counter
from collections.abc import Awaitable, Callable, Mapping
import csv
from dataclasses import dataclass
from enum import Enum
import hashlib
import io
import json
from pathlib import PurePosixPath
import re
import zipfile


class Verdict(str, Enum):
  PASS = "PASS"
  FAIL = "FAIL"
  UNKNOWN = "UNKNOWN"


REQUIRED_GATES: frozenset[str] = frozenset({
    "GATE1_DELIVERABLES",
    "GATE2_DATA_VISUAL",
    "GATE3_CONSTRAINTS_RECALC",
    "GATE4_COMPLETENESS_SCOPE",
    "GATE5_MCP_STATE",
    "GATE6_CLEANLINESS_SUMMARY",
})

GATE_ALIASES: Mapping[str, str] = {
    "GATE1": "GATE1_DELIVERABLES",
    "GATE_1": "GATE1_DELIVERABLES",
    "GATE1_DELIVERABLES": "GATE1_DELIVERABLES",
    "DELIVERABLES": "GATE1_DELIVERABLES",
    "GATE2": "GATE2_DATA_VISUAL",
    "GATE_2": "GATE2_DATA_VISUAL",
    "GATE2_DATA_VISUAL": "GATE2_DATA_VISUAL",
    "DATA_VISUAL": "GATE2_DATA_VISUAL",
    "GATE3": "GATE3_CONSTRAINTS_RECALC",
    "GATE_3": "GATE3_CONSTRAINTS_RECALC",
    "GATE3_CONSTRAINTS_RECALC": "GATE3_CONSTRAINTS_RECALC",
    "CONSTRAINTS_RECALC": "GATE3_CONSTRAINTS_RECALC",
    "GATE4": "GATE4_COMPLETENESS_SCOPE",
    "GATE_4": "GATE4_COMPLETENESS_SCOPE",
    "GATE4_COMPLETENESS_SCOPE": "GATE4_COMPLETENESS_SCOPE",
    "COMPLETENESS_SCOPE": "GATE4_COMPLETENESS_SCOPE",
    "GATE5": "GATE5_MCP_STATE",
    "GATE_5": "GATE5_MCP_STATE",
    "GATE5_MCP_STATE": "GATE5_MCP_STATE",
    "MCP_STATE": "GATE5_MCP_STATE",
    "GATE6": "GATE6_CLEANLINESS_SUMMARY",
    "GATE_6": "GATE6_CLEANLINESS_SUMMARY",
    "GATE6_CLEANLINESS_SUMMARY": "GATE6_CLEANLINESS_SUMMARY",
    "CLEANLINESS_SUMMARY": "GATE6_CLEANLINESS_SUMMARY",
}

GATE_LINE_RE = re.compile(
    r"^\s*(?:[-*•]\s*)?(?:\*\*)?"
    r"(GATE[\s_]*[1-6](?:_[A-Z0-9_]+)?)(?:\s*\([^)]*\))?\s*(?:\*\*)?"
    r"\s*[:\-]\s*(?:\*\*)?(PASS|FAIL|UNKNOWN|N/A)(?:\*\*)?"
    r"(?:\s*[|:\-–—]\s*(.*))?$",
    re.I,
)
# Strict top-level verdict line: rejects "VERDICT: PASS with exceptions" etc.
VERDICT_LINE_RE = re.compile(
    r"^\s*(?:\*\*|__)?VERDICT\s*[:\-]\s*(PASS|FAIL|UNKNOWN)(?:\*\*|__)?\s*$",
    re.I,
)
VERDICT_HEADER_PREFIX_RE = re.compile(
    r"^\s*(?:\*\*|__)?VERDICT\s*[:\-]",
    re.I,
)
MUTATING_MCP_RE = re.compile(
    r"(?:^|[_\-\s(])("
    r"send|create|update|delete|remove|drop|post|put|patch|write|edit|modif(?:y|ie)"
    r"|close|reopen|approve|reject|submit|repl(?:y|ie)|forward|assign|unassign|move"
    r"|cop(?:y|ie)|rename|upload|publish|merge|trigger|execute|run|start|stop|cancel"
    r"|archive|unarchive|mark|set|add|insert|append|replace|clear|reset|save"
    r"|commit|push|comment|note|log_time|complete|resolve|transition"
    r")(?:s|es|ed|ing)?(?=$|[_\-\s.,;:)/])",
    re.I,
)
READONLY_MCP_RE = re.compile(
    r"(?:^|[_\-\s])("
    r"get|list|read|search|find|query|fetch|show|describe|inspect|view|check"
    r"|count|status|info|details|summary|schema|browse|lookup|export_read|ls"
    r")(?:$|[_\-\s])",
    re.I,
)
NEGATED_MUTATION_RE = re.compile(
    r"\b(?:does\s+not|never|will\s+not|cannot|without|read[\s\-]only[^.]{0,20})"
    r"\s+(?:modify|write|update|delete|change|create|send|mutate|edit|alter)\b",
    re.I,
)


@dataclass(frozen=True)
class Fact:
  key: str
  scope: str
  value: str
  unit: str
  source: str


def reconcile(
    expected: list[Fact] | tuple[Fact, ...],
    filed: list[Fact] | tuple[Fact, ...],
) -> list[tuple[str, tuple[str, ...]]]:
  """Bidirectional check between normalized expected and filed facts.

  Canonicalize units, source anchors, and scope BEFORE calling this function.
  """
  issues: list[tuple[str, tuple[str, ...]]] = []

  def index(
      rows: list[Fact] | tuple[Fact, ...], label: str
  ) -> dict[tuple[str, str], Fact]:
    result: dict[tuple[str, str], Fact] = {}
    for row in rows:
      k = (row.key, row.scope)
      if not all(
          isinstance(x, str) and x.strip()
          for x in (row.key, row.scope, row.value, row.unit, row.source)
      ):
        issues.append((label + "_incomplete", k))
      if k in result:
        issues.append((label + "_duplicate", k))
      result[k] = row
    return result

  left, right = index(expected, "expected"), index(filed, "filed")
  if not left:
    issues.append(("empty_contract", ()))
  issues.extend(("missing", k) for k in sorted(left.keys() - right.keys()))
  issues.extend(
      ("unsubstantiated", k) for k in sorted(right.keys() - left.keys())
  )
  for k in sorted(left.keys() & right.keys()):
    for field in ("value", "unit", "source"):
      if getattr(left[k], field) != getattr(right[k], field):
        issues.append(("mismatch_" + field, k))
  return issues


def _unique_json_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
  if len(dict(pairs)) != len(pairs):
    raise ValueError("duplicate JSON key")
  return dict(pairs)


def _reject_json_constant(value: str) -> None:
  raise ValueError(value)


def check_zip(
    payload: bytes,
    schema: Mapping[str, tuple[str, tuple[str, ...] | list[str]]],
    *,
    exact: bool = False,
) -> tuple[list[str], dict[str, object]]:
  """Validates a small archive in memory without extracting to disk.

  Schema maps exact POSIX member names to `(parser, fields)` where parser is
  `'csv'` or `'json'`. Returns `(errors, parsed_tables)`.
  """
  errors: list[str] = []
  tables: dict[str, object] = {}
  if not schema:
    return ["empty_schema"], {}
  try:
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
      info = z.infolist()
      if len(info) > 2048 or sum(i.file_size for i in info) > 32 * 1024**2:
        return ["unsupported_size"], {}
      counts = Counter(i.filename for i in info)
      names = {i.filename for i in info if not i.is_dir()}
      for name, n in counts.items():
        p = PurePosixPath(name)
        if n != 1 or p.is_absolute() or ".." in p.parts or "\\" in name:
          errors.append("ambiguous_member " + name)
      errors.extend("missing " + k for k in sorted(schema.keys() - names))
      if exact:
        errors.extend("extra " + k for k in sorted(names - schema.keys()))
      bad = z.testzip()
      if bad:
        errors.append("crc " + bad)
      for name in sorted(names & schema.keys()):
        kind, fields = schema[name]
        raw = z.read(name)
        if not raw.strip():
          errors.append("blank " + name)
          continue
        try:
          value = raw.decode("utf-8-sig")
          if kind == "csv":
            rows = list(csv.reader(io.StringIO(value, newline=""), strict=True))
            if (
                len(rows) < 2
                or not fields
                or rows[0] != list(fields)
                or len(set(fields)) != len(fields)
                or any(len(r) != len(fields) for r in rows[1:])
            ):
              raise ValueError("csv shape")
            tables[name] = [dict(zip(fields, r)) for r in rows[1:]]
          elif kind == "json":
            obj = json.loads(
                value,
                object_pairs_hook=_unique_json_pairs,
                parse_constant=_reject_json_constant,
            )
            if not isinstance(obj, dict) or not set(fields) <= obj.keys():
              raise ValueError("json shape")
            tables[name] = obj
          else:
            errors.append("unsupported " + name)
        except (ValueError, csv.Error, RecursionError):
          errors.append("schema " + name)
  except (OSError, ValueError, zipfile.BadZipFile, RuntimeError, EOFError):
    errors.append("unreadable_zip")
  return errors, {} if errors else tables


@dataclass(frozen=True)
class Candidate:
  """Immutable identity of a deliverable snapshot paired with its summary."""

  package: bytes
  final_message: str
  file_hashes: tuple[tuple[str, str], ...] = ()
  from_manifest_mode: bool = False

  @classmethod
  def from_manifest(
      cls,
      file_hashes: Mapping[str, str] | list[tuple[str, str]],
      final_message: str,
  ) -> Candidate:
    items = (
        sorted(file_hashes.items())
        if isinstance(file_hashes, Mapping)
        else sorted(file_hashes)
    )
    normalized = tuple((str(p), str(h)) for p, h in items)
    manifest_bytes = (
        json.dumps(
            normalized, separators=(",", ":"), ensure_ascii=True
        ).encode("utf-8")
        if normalized
        else b""
    )
    return cls(
        package=manifest_bytes,
        final_message=final_message or "",
        file_hashes=normalized,
        from_manifest_mode=True,
    )

  @property
  def has_artifacts(self) -> bool:
    if self.from_manifest_mode:
      return bool(self.file_hashes)
    return bool(self.package)

  def fingerprint(self) -> str:
    digest = hashlib.sha256()
    for part in (self.package, self.final_message.encode("utf-8")):
      digest.update(len(part).to_bytes(8, "big"))
      digest.update(part)
    return digest.hexdigest()


@dataclass(frozen=True)
class Check:
  verdict: Verdict
  reference: str


@dataclass(frozen=True)
class Receipt:
  candidate_fingerprint: str
  contract_fingerprint: str
  checks: Mapping[str, Check]
  raw_verdict_text: str = ""
  top_verdict: Verdict = Verdict.UNKNOWN


@dataclass(frozen=True)
class Result:
  candidate: Candidate
  verdict: Verdict
  history: tuple[Verdict, ...]
  certified_fingerprint: str | None


def normalize_gate_name(raw: str) -> str | None:
  cleaned = re.sub(r"[\s\-]+", "_", raw.strip().upper())
  cleaned = re.sub(r"^GATE_([1-6])_", r"GATE\1_", cleaned)
  cleaned = re.sub(r"^GATE_([1-6])$", r"GATE\1", cleaned)
  if cleaned in GATE_ALIASES:
    return GATE_ALIASES[cleaned]
  m = re.match(r"^GATE([1-6])\b", cleaned)
  if m:
    return GATE_ALIASES.get(f"GATE{m.group(1)}")
  return None


def parse_verifier_report(
    text: str,
    *,
    required_gates: frozenset[str] = REQUIRED_GATES,
    allow_na_gates: frozenset[str] = frozenset(),
) -> tuple[Verdict, dict[str, Check]]:
  """Strict 3-state parser for the independent Verifier output.

  - Never fabricates FAIL evidence when the model gave no concrete gate failure.
  - Never false-PASSes on empty, truncated, hedged VERDICT lines, or missing
    evidence references.
  - `allow_na_gates` is determined by the host (e.g. GATE5_MCP_STATE only when
    the task exposes zero MCP servers), never unilaterally by the model.
  """
  cleaned = (text or "").strip()
  if not cleaned:
    return Verdict.UNKNOWN, {}

  checks: dict[str, Check] = {}
  top_verdict: Verdict | None = None
  malformed_verdict_line = False
  contradictory = False

  for raw_line in cleaned.splitlines():
    line = raw_line.strip()
    if not line:
      continue

    if VERDICT_HEADER_PREFIX_RE.match(line):
      vm = VERDICT_LINE_RE.match(line)
      if not vm:
        # e.g. "VERDICT: PASS with exceptions" or "VERDICT: PASS / FAIL"
        malformed_verdict_line = True
        continue
      parsed = Verdict(vm.group(1).upper())
      if top_verdict is not None and top_verdict is not parsed:
        contradictory = True
      top_verdict = parsed
      continue

    gm = GATE_LINE_RE.match(line)
    if gm:
      gate_key = normalize_gate_name(gm.group(1))
      if not gate_key:
        continue
      raw_status = gm.group(2).upper()
      ref = (gm.group(3) or "").strip()
      if raw_status == "N/A":
        if gate_key in allow_na_gates and ref:
          status = Verdict.PASS
        else:
          status = Verdict.UNKNOWN
      else:
        status = Verdict(raw_status)
      prev = checks.get(gate_key)
      if prev is not None and prev.verdict is not status:
        contradictory = True
      checks[gate_key] = Check(status, ref)

  if contradictory or malformed_verdict_line:
    return Verdict.UNKNOWN, checks

  has_evidenced_fail = any(
      c.verdict is Verdict.FAIL and c.reference.strip()
      for k, c in checks.items()
      if k in required_gates
  )

  # Genuine FAIL requires at least one evidenced failing required gate.
  # A bare "VERDICT: FAIL" with no evidenced gate remains UNKNOWN so we never
  # launch unguided repairs on empty or hallucinated failures.
  if has_evidenced_fail:
    if top_verdict is Verdict.PASS:
      return Verdict.UNKNOWN, checks
    return Verdict.FAIL, checks

  if top_verdict is Verdict.FAIL:
    return Verdict.UNKNOWN, checks

  if top_verdict is not Verdict.PASS:
    return Verdict.UNKNOWN, checks

  # Every required gate must explicitly PASS with a non-empty evidence locator.
  for key in required_gates:
    chk = checks.get(key)
    if chk is None or chk.verdict is not Verdict.PASS or not chk.reference.strip():
      return Verdict.UNKNOWN, checks

  return Verdict.PASS, checks


def evaluate(
    candidate: Candidate,
    contract: str,
    required: frozenset[str],
    receipt: Receipt,
    *,
    allow_empty_artifacts: bool = False,
) -> Verdict:
  """Evaluates whether `receipt` certifies `candidate` under `contract`."""
  if (
      (not allow_empty_artifacts and not candidate.has_artifacts)
      or not candidate.final_message.strip()
      or not contract
      or not required
      or receipt.candidate_fingerprint != candidate.fingerprint()
      or receipt.contract_fingerprint != contract
  ):
    return Verdict.UNKNOWN
  evidence = receipt.checks
  if any(
      c.verdict is Verdict.FAIL and c.reference.strip()
      for key, c in evidence.items()
      if key in required
  ):
    return Verdict.FAIL
  if receipt.top_verdict is not Verdict.PASS:
    return Verdict.UNKNOWN
  if all(
      (check := evidence.get(key))
      and check.verdict is Verdict.PASS
      and check.reference.strip()
      for key in required
  ):
    return Verdict.PASS
  return Verdict.UNKNOWN


def audit_status(
    payload: bytes,
    reviewed_sha: str,
    verdict: str,
    required: set[str] | frozenset[str],
    observations: Mapping[str, tuple[str, str]],
) -> str:
  """Compatibility helper matching gate_core.audit_status contract."""
  if not payload or hashlib.sha256(payload).hexdigest() != reviewed_sha:
    return "UNKNOWN"
  if not required or not isinstance(verdict, str):
    return "UNKNOWN"
  lines = verdict.strip().splitlines()
  if lines and lines[0].strip() == "VERDICT: FAIL":
    return "FAIL"
  missing = False
  for check in required:
    status, location = observations.get(check, ("UNKNOWN", ""))
    if status == "FAIL":
      return "FAIL"
    if status != "PASS" or not isinstance(location, str) or not location.strip():
      missing = True
  if missing or lines != ["VERDICT: PASS"]:
    return "UNKNOWN"
  return "PASS"


def admit(
    remaining: int, input_bound: int, output_cap: int, reserve: int
) -> bool:
  """Conservative token admission check."""
  return (
      all(
          type(x) is int and x >= 0
          for x in (remaining, input_bound, output_cap, reserve)
      )
      and input_bound > 0
      and output_cap > 0
      and input_bound + output_cap + reserve <= remaining
  )


class TokenBudget:
  """Shared cross-role token budget with central reserve/settle admission."""

  def __init__(self, total_limit: int, verifier_reserve_pct: float = 0.20):
    self.total_limit = max(0, int(total_limit))
    self.verifier_reserve_pct = max(0.0, min(0.50, float(verifier_reserve_pct)))
    self.used_prompt = 0
    self.used_completion = 0
    self.used_cached = 0
    self.inflight_reserved = 0
    self.remaining_audits = 2
    self.by_role: dict[str, int] = {}

  @property
  def enabled(self) -> bool:
    return self.total_limit > 0

  @property
  def used_total(self) -> int:
    # Conservative: count prompt + completion without subtracting cached tokens.
    return self.used_prompt + self.used_completion

  @property
  def remaining(self) -> int:
    if not self.enabled:
      return 10**12
    return max(0, self.total_limit - self.used_total - self.inflight_reserved)

  def reserve_for_role(self, role: str) -> int:
    """Dynamic verifier reserve that shrinks once audits have completed."""
    if not self.enabled:
      return 0
    if role == "worker":
      if self.remaining_audits <= 0:
        return 0
      base = int(self.total_limit * self.verifier_reserve_pct)
      # Each remaining audit reserves half the total verifier slice (capped at base).
      per_audit = max(1, base // 2)
      return min(base, per_audit * self.remaining_audits)
    return 0

  def can_admit(
      self,
      role: str,
      input_bound: int,
      output_cap: int,
      *,
      extra_reserve: int = 0,
      bypass_role_reserve: bool = False,
  ) -> bool:
    if not self.enabled:
      return True
    role_res = 0 if bypass_role_reserve else self.reserve_for_role(role)
    reserve = role_res + max(0, int(extra_reserve))
    return admit(
        self.remaining,
        max(1, int(input_bound)),
        max(1, int(output_cap)),
        reserve,
    )

  def max_admissible_output(
      self,
      role: str,
      input_bound: int,
      requested_output: int,
      *,
      min_output: int = 1024,
      extra_reserve: int = 0,
      bypass_role_reserve: bool = False,
  ) -> int | None:
    """Returns the admitted output cap (`<= requested_output`), or None if denied."""
    if not self.enabled:
      return max(min_output, int(requested_output))
    role_res = 0 if bypass_role_reserve else self.reserve_for_role(role)
    reserve = role_res + max(0, int(extra_reserve))
    available = self.remaining - max(1, int(input_bound)) - reserve
    if available < min_output:
      return None
    return min(int(requested_output), available)

  def hold(self, tokens: int) -> int:
    if not self.enabled:
      return 0
    held = max(0, int(tokens))
    self.inflight_reserved += held
    return held

  def settle(
      self,
      role: str,
      held: int,
      prompt_tokens: int,
      completion_tokens: int,
      cached_tokens: int = 0,
  ) -> None:
    self.inflight_reserved = max(0, self.inflight_reserved - max(0, int(held)))
    self.debit(role, prompt_tokens, completion_tokens, cached_tokens)

  def debit(
      self,
      role: str,
      prompt_tokens: int,
      completion_tokens: int,
      cached_tokens: int = 0,
  ) -> None:
    p = max(0, int(prompt_tokens))
    c = max(0, int(completion_tokens))
    ch = max(0, int(cached_tokens))
    self.used_prompt += p
    self.used_completion += c
    self.used_cached += ch
    self.by_role[role] = self.by_role.get(role, 0) + p + c

  def summary(self) -> str:
    roles = ", ".join(f"{k}={v:,}" for k, v in sorted(self.by_role.items()))
    return (
        f"used={self.used_total:,}/{self.total_limit:,}"
        f" (prompt={self.used_prompt:,}, completion={self.used_completion:,},"
        f" cached={self.used_cached:,}, rem_audits={self.remaining_audits};"
        f" {roles or 'none'})"
    )


def is_mcp_tool_readonly(name: str, description: str = "") -> bool:
  """Fail-closed read-only classifier for task MCP tools.

  Requires an explicit read-only verb in `name` AND zero un-negated mutating
  verbs in both `name` and `description`.
  """
  if not name or MUTATING_MCP_RE.search(name):
    return False
  if not READONLY_MCP_RE.search(name):
    return False
  if description:
    scrubbed = NEGATED_MUTATION_RE.sub("", description)
    if MUTATING_MCP_RE.search(scrubbed):
      return False
  return True


async def audit_with_repairs(
    initial: Candidate,
    contract: str,
    required: frozenset[str],
    deadline: float,
    verify: Callable[[Candidate, float], Awaitable[Receipt]],
    repair: Callable[[Candidate, Receipt, float], Awaitable[Candidate]],
    *,
    max_repairs: int,
    review_reserve: float,
    publish_reserve: float,
    allow_empty_artifacts: bool = False,
) -> Result:
  """Runs bounded independent audit + repair rounds with mandatory re-read."""
  if max_repairs < 0 or review_reserve <= 0 or publish_reserve < 0:
    raise ValueError("invalid stage limits")
  loop = asyncio.get_running_loop()
  current = initial
  history: list[Verdict] = []
  last_reviewed: Candidate | None = None
  review_limit = deadline - publish_reserve
  for round_no in range(max_repairs + 1):
    if loop.time() >= review_limit:
      break
    try:
      async with asyncio.timeout_at(review_limit):
        receipt = await verify(current, review_limit)
    except TimeoutError:
      history.append(Verdict.UNKNOWN)
      break
    status = evaluate(
        current,
        contract,
        required,
        receipt,
        allow_empty_artifacts=allow_empty_artifacts,
    )
    history.append(status)
    if status is Verdict.PASS:
      return Result(current, status, tuple(history), current.fingerprint())
    if status is Verdict.FAIL:
      last_reviewed = current
    repair_limit = review_limit - review_reserve
    if (
        status is not Verdict.FAIL
        or round_no == max_repairs
        or loop.time() >= repair_limit
    ):
      break
    try:
      async with asyncio.timeout_at(repair_limit):
        repaired = await repair(current, receipt, repair_limit)
    except TimeoutError:
      history.append(Verdict.UNKNOWN)
      break
    if repaired.fingerprint() == current.fingerprint():
      break
    current = repaired
  return Result(last_reviewed or initial, Verdict.UNKNOWN, tuple(history), None)
