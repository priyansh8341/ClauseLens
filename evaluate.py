"""Synthetic citation-boundary regression checks, not an LLM accuracy benchmark."""
import json
from core import compare, validate_brief

def run():
    evidence=compare('Retain supplier documents for 90 days.','Retain supplier documents for 30 days.')['changes']
    cases=[
        ('supported', 'C001','after','Retain supplier documents for 30 days.',True),
        ('wrong-side','C001','before','Retain supplier documents for 30 days.',False),
        ('fabricated-period','C001','after','Retain supplier documents for 300 days.',False),
        ('unknown-change','C009','after','Retain supplier documents for 30 days.',False),
        ('exact-before','C001','before','Retain supplier documents for 90 days.',True),
    ]
    rows=[]
    for name,cid,side,quote,expected in cases:
        try:
            validate_brief({'findings':[dict(change_id=cid,side=side,quote=quote,explanation='A retention period is stated in the cited version.')]},evidence)
            accepted=True
        except ValueError:accepted=False
        rows.append(dict(case=name,expected_accept=expected,actual_accept=accepted,passed=expected==accepted))
    # A deliberately wrong interpretation passes quotation checks. Record this limit.
    misleading={'findings':[dict(change_id='C001',side='after',quote='Retain supplier documents for 30 days.',explanation='The retention period increased from 90 days to 300 days.')]}
    validate_brief(misleading,evidence)
    return dict(scope='Hand-authored validator regression, not held-out model evaluation',cases=rows,
                semantic_limit='Incorrect interpretation with a valid quotation is accepted; human review is required.')

if __name__=='__main__':
    result=run();print(json.dumps(result,indent=2));raise SystemExit(0 if all(c['passed'] for c in result['cases']) else 1)
