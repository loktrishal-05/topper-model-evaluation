import type { Experiment, Workspace } from './types';

export function filterExperiments(workspace: Workspace, status: string, verdict: string, dataset: string) {
  return workspace.experiments.filter(item => (status === 'all' || item.status === status) && (verdict === 'all' || item.decision.verdict === verdict) && (dataset === 'all' || item.dataset_id === dataset));
}

export function measuredComparison(experiment: Experiment | undefined, metricKey: string, slice: string) {
  if (!experiment || experiment.results.metrics?.[metricKey]?.status !== 'complete') return [];
  const metric = experiment.results.metrics[metricKey];
  const values = slice === 'all' ? metric : experiment.results.slices?.find(item => item.name === slice)?.metrics[metricKey];
  if (!values || !Number.isFinite(values.baseline) || !Number.isFinite(values.candidate)) return [];
  return [{ name: metric.name, baseline: values.baseline!, candidate: values.candidate! }];
}

export function distribution(items: Experiment[], field: 'status' | 'verdict') {
  const counts = new Map<string, number>();
  for (const item of items) { const key = field === 'status' ? item.status : item.decision.verdict; counts.set(key, (counts.get(key) || 0) + 1); }
  return Array.from(counts, ([name, count]) => ({ name, count }));
}
