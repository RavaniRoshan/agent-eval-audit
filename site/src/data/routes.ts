export type CheckStatus = 'pass' | 'partial' | 'hold' | 'unverified';

export interface TraceStep {
  index: string;
  title: string;
  reading: string;
  status: CheckStatus;
  snippet: string;
  explanation: string;
  defaultOpen?: boolean;
}

export interface RouteSummaryTurn {
  label: string;
  reading: string;
  status: CheckStatus;
}

export interface RoutePreset {
  id: string;
  shortLabel: string;
  routePath: string;
  subtitle: string;
  footNote: string;
  turns: [RouteSummaryTurn, RouteSummaryTurn, RouteSummaryTurn];
  checks: TraceStep[];
}

export const STATUS_META: Record<CheckStatus, { glyph: string; label: string }> = {
  pass: { glyph: '✓', label: 'Pass' },
  partial: { glyph: '◐', label: 'Partial' },
  hold: { glyph: '✕', label: 'Hold' },
  unverified: { glyph: '?', label: 'Unverified' },
};

export const ROUTE_PRESETS: RoutePreset[] = [
  {
    id: 'openai-compat',
    shortLabel: 'OpenAI-compat gateway',
    routePath: 'route: openai-compat → gateway → tool-loop',
    subtitle: 'openai-compat → gateway → tool-loop · Turn 1 → Turn 2 → Gate',
    footNote: 'Green Turn-1 streaming does not verify Turn-2 tool continuation.',
    turns: [
      { label: 'Turn 1', reading: '200 SSE · 14 delta chunks', status: 'pass' },
      { label: 'Turn 2', reading: '400 tool_call_id', status: 'hold' },
      { label: 'Gate', reading: 'Fallback unverified', status: 'hold' },
    ],
    checks: [
      {
        index: '01',
        title: 'Protocol & streaming',
        reading: '200 SSE · 14 delta chunks',
        status: 'pass',
        snippet: `POST /v1/chat/completions  →  200 OK (text/event-stream)
data: {"choices":[{"index":0,"delta":{"role":"assistant"}}]}
data: {"choices":[{"index":0,"delta":{"tool_calls":[{"index":0,"id":"call_01"}]}}]}
data: {"choices":[{"index":0,"finish_reason":"tool_calls"}]}
data: [DONE]`,
        explanation:
          'A naive Turn-1 check observes HTTP 200 and a valid [DONE] sentinel, so gateway health checks stay green before tool arguments or continuation fields are inspected.',
      },
      {
        index: '02',
        title: 'Tool-call identity',
        reading: 'call_01 ID dropped on chunk 4',
        status: 'partial',
        snippet: `chunk 02: delta.tool_calls[0] = {"index":0,"id":"call_01","function":{"name":"read_file"}}
chunk 04: delta.tool_calls[0] = {"index":0,"id":null,"function":{"arguments":"{\\"path\\":"}}
chunk 05: delta.tool_calls[0] = {"index":0,"id":"","function":{"arguments":"\\"audit.py\\"}"}}
- observed: accumulator overwrote call_01 with id="" on chunk 5
+ expected: preserve non-empty id="call_01" across streamed deltas`,
        explanation:
          'Arguments still assemble into valid JSON on Turn 1, hiding the fact that an empty-string delta wiped the call ID required to bind the tool result.',
      },
      {
        index: '03',
        title: 'Parallel calls & ordering',
        reading: '2 parallel calls reordered',
        status: 'partial',
        snippet: `streamed: [{"index":0,"id":"call_a1","name":"grep_repo"},
           {"index":1,"id":"call_b2","name":"read_file"}]
- gateway re-indexed by id: [0: call_b2, 1: call_a1]
+ runtime submits tool results in stream order: [call_a1, call_b2]
! mismatch: tool result bound to wrong call index or empty patch (E)`,
        explanation:
          'Turn 1 returns valid JSON for every individual delta chunk, while index permutation silently pairs Turn-2 tool outputs to the wrong logical call.',
      },
      {
        index: '04',
        title: 'Multi-turn continuation',
        reading: 'Turn 2: 400 invalid tool_call_id',
        status: 'hold',
        defaultOpen: true,
        snippet: `POST /v1/chat/completions  (Turn 2 · role:"tool" continuation)
message: {"role":"tool","tool_call_id":"","content":"{\\"ok\\":true}"}
← 400 Bad Request
  {"error":{"code":"invalid_tool_call_id",
   "message":"Expected tool_call_id matching assistant message; got \\"\\""}}`,
        explanation:
          'Turn 1 passed text and finish_reason checks, yet the next request fails immediately after tool execution—leaving an empty patch or stalled agent loop.',
      },
      {
        index: '05',
        title: 'Release recommendation',
        reading: 'Hold route · fallback unverified',
        status: 'unverified',
        snippet: `route_gate:  HOLD (Turn 2 continuation failed · 400 invalid_tool_call_id)
smoke_audit: failures_outside_smoke = ["multi_turn_tool_loop"]
fallback:    ? UNVERIFIED (provider-dependent; no prospective trace)
study_note:  63/100 frozen tasks mixed pass and fail/empty across 10 unchanged runs
decision:    Hold release; inspect full-suite continuation before shipping`,
        explanation:
          'Just as audit.py surfaces failures outside a passing smoke subset, a green Turn-1 check leaves fallback behavior unverified rather than ready to ship.',
      },
    ],
  },
  {
    id: 'anthropic-messages',
    shortLabel: 'Messages API proxy',
    routePath: 'route: anthropic-messages → proxy → parallel-tools',
    subtitle: 'anthropic-messages → proxy → parallel-tools · Turn 1 → Turn 2 → Gate',
    footNote: 'Valid JSON input deltas in Turn 1 can still reject batched tool_result blocks.',
    turns: [
      { label: 'Turn 1', reading: '200 SSE · stop_reason: tool_use', status: 'pass' },
      { label: 'Turn 2', reading: '400 orphan tool_use_id', status: 'hold' },
      { label: 'Gate', reading: 'Hold parallel route', status: 'hold' },
    ],
    checks: [
      {
        index: '01',
        title: 'Protocol & streaming',
        reading: '200 SSE · message_stop received',
        status: 'pass',
        snippet: `POST /v1/messages  →  200 OK (text/event-stream)
event: content_block_start  {"index":1,"content_block":{"type":"tool_use","id":"toolu_01"}}
event: content_block_delta  {"index":1,"delta":{"type":"input_json_delta","partial_json":"..."}}
event: message_delta        {"delta":{"stop_reason":"tool_use"}}
event: message_stop`,
        explanation:
          'Every SSE event frame parses cleanly and terminates with stop_reason="tool_use", so Turn-1 stream health checks pass.',
      },
      {
        index: '02',
        title: 'Tool-call identity',
        reading: 'toolu_01 & toolu_02 preserved',
        status: 'pass',
        snippet: `block 1: {"type":"tool_use","id":"toolu_01","name":"list_dir"}
block 2: {"type":"tool_use","id":"toolu_02","name":"read_file"}
+ observed: both content_block_start IDs retained without truncation`,
        explanation:
          'Both logical tool_use identifiers remain intact across content_block_delta frames before Turn-2 serialization.',
      },
      {
        index: '03',
        title: 'Parallel calls & ordering',
        reading: 'Proxy dropped block 2 before flush',
        status: 'partial',
        snippet: `assistant_turn_1: [text, tool_use(toolu_01), tool_use(toolu_02)]
- proxy compacted assistant message: [text, tool_use(toolu_01)]
+ client sends Turn 2: [tool_result(toolu_01), tool_result(toolu_02)]
! mismatch: assistant history missing toolu_02 block`,
        explanation:
          'A streaming proxy that filters duplicate block indices can drop the second tool_use block from stored Turn-1 history while returning both chunks to the client.',
      },
      {
        index: '04',
        title: 'Multi-turn continuation',
        reading: 'Turn 2: 400 unexpected tool_use_id',
        status: 'hold',
        defaultOpen: true,
        snippet: `POST /v1/messages  (Turn 2 · role:"user" tool_result array)
content: [{"type":"tool_result","tool_use_id":"toolu_02","content":"..."}]
← 400 invalid_request_error
  {"message":"messages.1.content.1: unexpected tool_use_id found in tool_result blocks: toolu_02"}`,
        explanation:
          'Single-turn evaluators never submit the paired tool_result array, so the dropped parallel tool_use block only surfaces on Turn 2.',
      },
      {
        index: '05',
        title: 'Release recommendation',
        reading: 'Hold parallel calls · fallback unverified',
        status: 'unverified',
        snippet: `route_gate:  HOLD (parallel tool_result rejected on Turn 2)
single_tool: PASS (sequential single-call path unaffected in sample)
fallback:    ? UNVERIFIED (secondary provider translation not audited)
decision:    Hold release for multi-tool agents until block history matches`,
        explanation:
          'Single-tool smoke tests stay green while parallel agent loops fail, leaving multi-tool fallback routes unverified.',
      },
    ],
  },
  {
    id: 'responses-api',
    shortLabel: 'Responses stateful router',
    routePath: 'route: responses-api → router → reasoning-loop',
    subtitle: 'responses-api → router → reasoning-loop · Turn 1 → Turn 2 → Gate',
    footNote: 'Failover across stateless upstream backends invalidates stateful response IDs.',
    turns: [
      { label: 'Turn 1', reading: '200 response.completed', status: 'pass' },
      { label: 'Turn 2', reading: '404 previous_response_id', status: 'hold' },
      { label: 'Gate', reading: 'Route unverified', status: 'unverified' },
    ],
    checks: [
      {
        index: '01',
        title: 'Protocol & streaming',
        reading: '200 SSE · response.completed',
        status: 'pass',
        snippet: `POST /v1/responses  →  200 OK (text/event-stream)
event: response.created             {"response":{"id":"resp_9f2a"}}
event: response.output_item.added   {"item":{"type":"function_call","call_id":"fc_01"}}
event: response.completed           {"response":{"status":"completed"}}`,
        explanation:
          'Turn 1 finishes with response.completed and emits a valid function_call item, satisfying basic response-completion monitors.',
      },
      {
        index: '02',
        title: 'Tool-call identity',
        reading: 'call_id fc_01 & args intact',
        status: 'pass',
        snippet: `item.call_id:   "fc_01"
item.name:      "run_audit"
item.arguments: "{\\"smoke\\":\\"example/smoke.txt\\"}"
+ observed: function_call_arguments.done matches JSON schema`,
        explanation:
          'Function arguments and call_id parse cleanly on Turn 1 with zero schema drift.',
      },
      {
        index: '03',
        title: 'Parallel calls & ordering',
        reading: 'Reasoning item omitted on failover',
        status: 'partial',
        snippet: `turn_1_upstream: provider-primary (emits encrypted reasoning + fc_01)
turn_2_router:   round-robin routed Turn 2 to provider-secondary
- missing state: resp_9f2a not replicated to secondary cluster`,
        explanation:
          'Stateful continuation relies on upstream-pinned response IDs that do not survive cross-provider gateway failover.',
      },
      {
        index: '04',
        title: 'Multi-turn continuation',
        reading: 'Turn 2: 404 previous_response_id',
        status: 'hold',
        defaultOpen: true,
        snippet: `POST /v1/responses  (Turn 2 · function_call_output)
body: {"previous_response_id":"resp_9f2a","input":[{"type":"function_call_output","call_id":"fc_01","output":"ok"}]}
← 404 Not Found
  {"error":{"code":"previous_response_not_found",
   "message":"No response found with id 'resp_9f2a' on upstream backend"}}`,
        explanation:
          'Turn 1 reports completed on primary, while Turn 2 fails with 404 when the router dispatches continuation to a secondary replica.',
      },
      {
        index: '05',
        title: 'Release recommendation',
        reading: 'Pin sticky routing · failover unverified',
        status: 'unverified',
        snippet: `route_gate:  HOLD cross-backend failover (404 previous_response_not_found)
sticky_path: ? UNVERIFIED under explicit stateless input replay
study_note:  evaluation error (X) treated as missing outcome, not pass
decision:    Require stateless replay check or sticky affinity before release`,
        explanation:
          'Gateway failover behavior remains unverified until Turn-2 continuation is replayed without assuming shared server-side state.',
      },
    ],
  },
];
