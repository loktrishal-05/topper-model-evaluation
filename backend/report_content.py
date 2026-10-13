"""Shared immutable evidence sections for HTML and PDF exports."""
def sections(snapshot):
    manifest = snapshot['manifest']
    results = snapshot['results']
    return [
        ('Metric values, counts and configurations', results.get('metrics', {})),
        ('Frozen metric contract', manifest.get('metric_contract', {})),
        ('Coverage and uncertainty', {k: results.get(k) for k in ['coverage', 'uncertainty']}),
        ('Dataset slices', results.get('slices', [])),
        ('Image collections and feature provenance', results.get('collections', {})),
        ('Frozen release policy', snapshot['decision']['policy']),
        ('Approved policy exceptions', snapshot['decision'].get('exceptions', [])),
        ('Frozen human study and rubric', snapshot.get('study')),
        ('Human evidence summary', snapshot['human']),
        ('Original submitted judgments', snapshot.get('ratings', [])),
        ('Append-only rating corrections', snapshot.get('rating_corrections', [])),
        ('Effective judgments at publication', snapshot.get('effective_ratings', [])),
        ('Independent adjudication', snapshot.get('adjudications', [])),
        ('Failure evidence', snapshot.get('failures', [])),
        ('Artifact provenance', snapshot.get('artifacts', [])),
        ('Frozen image inputs', results.get('artifacts', manifest.get('artifacts', {}))),
        ('Generation provenance and telemetry', snapshot.get('generations', [])),
        ('Model revisions and settings', {side: manifest[side] for side in ['baseline', 'candidate']}),
        ('Runtime environment', results.get('environment', {})),
    ]
