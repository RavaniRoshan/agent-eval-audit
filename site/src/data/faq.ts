export interface FaqItem {
  question: string;
  answer: string;
}

export const FAQ_ITEMS: FaqItem[] = [
  {
    question: 'Why did Aperture close product investment on historical repeat allocation?',
    answer:
      'Across 345 baseline-success tasks and 20,700 aligned cells, historical mixing yielded 7.83 expected disagreements at budget 20 versus 6.67 for repeating first-result failures and 6.96 for the recent pair. Paired bootstrap intervals included zero against both simpler comparators, and direct reversals appeared across model families and pools.',
  },
  {
    question: 'Why can a Turn-1 SSE 200 response still break an agent loop?',
    answer:
      'Single-turn health checks only inspect HTTP status, SSE framing, and valid JSON syntax on Turn 1. If a gateway drops a tool_call_id on a delta chunk, reorders parallel tool indices, or routes Turn 2 to a backend missing previous_response_id, the next request fails with HTTP 400 or 404 after tool execution.',
  },
  {
    question: 'Why does Aperture separate ? Unverified from ✕ Hold?',
    answer:
      'Conflating missing evidence with a pass or a confirmed failure hides blind spots. Aperture marks untested fallback paths or unverified configurations as ? Unverified while reserving ✕ Hold for observed protocol or continuation breaks.',
  },
  {
    question: 'Is any telemetry on this site coming from live production runs?',
    answer:
      'No. All route traces in the Concept preview are static, illustrative examples constructed from known protocol edge cases. All empirical numbers, figures, and tables on the Research page come strictly from the pinned December 23, 2026 static dataset.',
  },
  {
    question: 'How do I reproduce the December 23 research study locally?',
    answer:
      'Clone the repository and run python3 reproduce.py with Python 3.10 or newer. With zero external dependencies or network calls, it verifies 96 input files, regenerates all 13 result CSV/JSON files byte-identically, builds the 6 SVG figures, and runs the release verification suite.',
  },
];
