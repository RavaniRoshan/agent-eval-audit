export interface StudyMetric {
  value: string;
  label: string;
}

export interface StudyFigure {
  id: string;
  number: string;
  title: string;
  src: string;
  width: number;
  height: number;
  alt: string;
  caption: string;
  source: string;
}

export interface PolicyRow {
  policy: string;
  expectedDisagreements: string;
  yieldPerRepeat: string;
  shareOfObserved: string;
  repeatsOnPasses: string;
}

export interface PairedDifferenceRow {
  comparison: string;
  countDiff: string;
  countInterval: string;
  rateDiff: string;
  rateInterval: string;
}

export interface PersistenceRow {
  label: string;
  firstMixed: string;
  secondMixed: string;
  againIfMixed: string;
  secondIfNotMixed: string;
  riskDiff: string;
}

export const STUDY_METRICS: StudyMetric[] = [
  { value: '345', label: 'Baseline-success tasks (100 frozen · 245 comparison)' },
  { value: '20,700', label: 'Aligned cells across 6 labels × 10 repeated runs' },
  { value: '63 / 100', label: 'Frozen tasks mixed pass & fail/empty with no version change' },
  { value: '7.83 vs 6.67', label: 'Expected disagreements at budget 20 (95% CI [-1.64, 3.89])' },
];

export const STUDY_FIGURES: StudyFigure[] = [
  {
    id: 'fig1',
    number: 'Figure 1',
    title: 'Historical replay coverage versus missed pass-to-fail observations',
    src: 'figures/fig1_historical_coverage.svg',
    width: 920,
    height: 440,
    alt: 'Across eight dated comparisons there were 300 pass-to-fail observations on baseline successes. The frozen 100 surfaced 202 and missed 98. Of 65 losses on previously stable tasks, 0 were surfaced and 65 were missed.',
    caption:
      'Dated SWE-bench Verified replay: the frozen 100 surfaced 202 of 300 pass-to-fail observations (67.3%) and 0 of 65 losses on previously stable tasks.',
    source: 'work/2026-12-23/reproduction/replay/summary.csv',
  },
  {
    id: 'fig2',
    number: 'Figure 2',
    title: 'Unchanged-agent outcome disagreement rates',
    src: 'figures/fig2_noise_control.svg',
    width: 960,
    height: 440,
    alt: 'On the frozen 100, pairs of repeated Devstral-2 temperature-zero runs disagree 23.69 to 24.60 percent. The zero-versus-default setting comparison is 24.44 percent. On the other 245 baseline successes the rates are 8.41 and 9.02 percent.',
    caption:
      'Unchanged-agent noise control: 63 of 100 frozen tasks changed outcome across ten temperature-zero runs with no software version change (24.18% paired disagreement).',
    source: 'data/observations.csv · data/repeats/observations.csv',
  },
  {
    id: 'fig3',
    number: 'Figure 3',
    title: 'Persistence of task-level outcome instability between five-run blocks',
    src: 'figures/fig3_persistence.svg',
    width: 980,
    height: 560,
    alt: 'Frozen 100. For each configuration label, the bar pair shows the percentage of tasks mixed in runs 5-9 among tasks mixed in runs 0-4, and among tasks not mixed in runs 0-4.',
    caption:
      'Task-level mixing persists across blocks on all six labels (on M0: 33/46 = 71.7% mixed again vs 17/54 = 31.5% others, +40.3 pp [21.8, 58.5]).',
    source: 'work/2026-12-23/results/persistence_primary.csv',
  },
  {
    id: 'fig4',
    number: 'Figure 4',
    title: 'Equal-budget repeat allocation on M0 frozen 100 (budget = 20)',
    src: 'figures/fig4_equal_budget.svg',
    width: 980,
    height: 520,
    alt: 'At budget 20 expected disagreements are 7.83 for historical mixing, 6.67 for first-result, 6.96 for recent pair and 5.00 for uniform out of 25 observed in the pool. The line panel shows budgets 10, 20 and 40.',
    caption:
      'At budget 20 on M0 frozen 100, historical mixing yields 7.83 expected disagreements versus 6.67 (first-result), 6.96 (recent pair), and 5.00 (uniform).',
    source: 'work/2026-12-23/results/policy_comparison.csv',
  },
  {
    id: 'fig5',
    number: 'Figure 5',
    title: 'Primary paired differences with descriptive bootstrap intervals',
    src: 'figures/fig5_paired_intervals.svg',
    width: 920,
    height: 420,
    alt: 'On M0 frozen 100 at budget 20, historical mixing minus first-result is plus 1.16 with interval minus 1.64 to 3.89; minus recent pair is plus 0.87 with interval minus 1.82 to 3.91; minus uniform is plus 2.83 with interval 0.97 to 4.93.',
    caption:
      'Descriptive 95% whole-task bootstrap intervals (2,000 resamples): differences against first-result and recent pair both cross zero.',
    source: 'work/2026-12-23/results/paired_differences.csv',
  },
  {
    id: 'fig6',
    number: 'Figure 6',
    title: 'Configuration-specific reversals where a simpler rule wins',
    src: 'figures/fig6_reversals.svg',
    width: 1000,
    height: 580,
    alt: 'Six equal-budget comparisons show a simpler policy finding more expected disagreements than historical mixing: M6 all 345 and other 245 first-result; D0 other 245 and all 345 recent pair; D6 frozen 100 recent pair; runs 7/8 frozen 100 recent pair.',
    caption:
      'Direct reversals occur across model families, pools, and temporal splits (M6 first-result 28.36 vs 20.91; D0 recent pair 29.00 vs 28.35; runs 7/8 7.83 vs 6.96).',
    source: 'work/2026-12-23/results/policy_comparison.csv',
  },
];

export const POLICY_COMPARISON: PolicyRow[] = [
  {
    policy: 'Historical mixing',
    expectedDisagreements: '7.83',
    yieldPerRepeat: '39.1%',
    shareOfObserved: '31.3%',
    repeatsOnPasses: '9.13 / 20',
  },
  {
    policy: 'Recent pair (runs 3–4)',
    expectedDisagreements: '6.96',
    yieldPerRepeat: '34.8%',
    shareOfObserved: '27.8%',
    repeatsOnPasses: '8.70 / 20',
  },
  {
    policy: 'First-result failure',
    expectedDisagreements: '6.67',
    yieldPerRepeat: '33.3%',
    shareOfObserved: '26.7%',
    repeatsOnPasses: '0 / 20',
  },
  {
    policy: 'Uniform',
    expectedDisagreements: '5.00',
    yieldPerRepeat: '25.0%',
    shareOfObserved: '20.0%',
    repeatsOnPasses: '11.00 / 20',
  },
];

export const PAIRED_DIFFERENCES: PairedDifferenceRow[] = [
  {
    comparison: 'Historical − first-result',
    countDiff: '+1.16',
    countInterval: '[-1.64, 3.89]',
    rateDiff: '+5.8 pp',
    rateInterval: '[-8.2, 19.5] pp',
  },
  {
    comparison: 'Historical − recent pair',
    countDiff: '+0.87',
    countInterval: '[-1.82, 3.91]',
    rateDiff: '+4.3 pp',
    rateInterval: '[-9.1, 19.5] pp',
  },
  {
    comparison: 'Historical − uniform',
    countDiff: '+2.83',
    countInterval: '[0.97, 4.93]',
    rateDiff: '+14.1 pp',
    rateInterval: '[4.9, 24.7] pp',
  },
];

export const PERSISTENCE_ROWS: PersistenceRow[] = [
  {
    label: 'M0',
    firstMixed: '46',
    secondMixed: '50',
    againIfMixed: '33/46 = 71.7%',
    secondIfNotMixed: '17/54 = 31.5%',
    riskDiff: '+40.3 pp [21.8, 58.5]',
  },
  {
    label: 'M6',
    firstMixed: '51',
    secondMixed: '46',
    againIfMixed: '35/51 = 68.6%',
    secondIfNotMixed: '11/49 = 22.4%',
    riskDiff: '+46.2 pp [29.1, 62.6]',
  },
  {
    label: 'Q0',
    firstMixed: '9',
    secondMixed: '12',
    againIfMixed: '7/9 = 77.8%',
    secondIfNotMixed: '5/91 = 5.5%',
    riskDiff: '+72.3 pp [41.1, 96.8]',
  },
  {
    label: 'Q6',
    firstMixed: '15',
    secondMixed: '11',
    againIfMixed: '6/15 = 40.0%',
    secondIfNotMixed: '5/85 = 5.9%',
    riskDiff: '+34.1 pp [8.2, 61.6]',
  },
  {
    label: 'D0',
    firstMixed: '23',
    secondMixed: '23',
    againIfMixed: '14/23 = 60.9%',
    secondIfNotMixed: '9/77 = 11.7%',
    riskDiff: '+49.2 pp [27.6, 71.2]',
  },
  {
    label: 'D6',
    firstMixed: '30',
    secondMixed: '43',
    againIfMixed: '22/30 = 73.3%',
    secondIfNotMixed: '21/70 = 30.0%',
    riskDiff: '+43.3 pp [23.2, 62.1]',
  },
];
