"""Exact document comparison and citation validation; no model required."""
import difflib
import hashlib
import math
import re
from collections import Counter
from pydantic import BaseModel, ConfigDict, Field

MAX_CHARS = 80000
MAX_LINES = 1600


class Finding(BaseModel):
    model_config = ConfigDict(extra='forbid')
    change_id: str
    side: str = Field(pattern='^(before|after)$')
    quote: str = Field(min_length=8, max_length=600)
    explanation: str = Field(min_length=10, max_length=700)


class Brief(BaseModel):
    model_config = ConfigDict(extra='forbid')
    findings: list[Finding] = Field(max_length=8)


def clean(text):
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    if not text.strip():
        raise ValueError('Both documents must contain text.')
    if len(text) > MAX_CHARS or len(text.splitlines()) > MAX_LINES:
        raise ValueError('Each document is limited to 80,000 characters / 1,600 lines.')
    if '\x00' in text:
        raise ValueError('Binary documents are unsupported; use text or Markdown.')
    return text


def compare(before, after):
    before, after = clean(before), clean(after)
    a, b = before.splitlines(), after.splitlines()
    changes = []
    for tag, i, j, k, l in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == 'equal':
            continue
        changes.append(dict(id=f'C{len(changes)+1:03}', kind=tag,
                            before='\n'.join(a[i:j]), after='\n'.join(b[k:l]),
                            search_context='\n'.join(a[max(0,i-2):i]+b[max(0,k-2):k]),
                            before_lines=[i+1, j] if j > i else None,
                            after_lines=[k+1, l] if l > k else None))
    if len(changes) > 200:
        raise ValueError('More than 200 change blocks; split the document into sections.')
    return dict(before_hash=hashlib.sha256(before.encode()).hexdigest(),
                after_hash=hashlib.sha256(after.encode()).hexdigest(), changes=changes)


def tokens(text):
    return re.findall(r'[a-z0-9]+', text.lower())


def retrieve(changes, question, limit=6):
    """Small BM25 index over changed blocks only. No hidden unchanged-document search."""
    if not question.strip():
        return changes[:limit]
    docs = [tokens(x['before']+' '+x['after']+' '+x.get('search_context','')) for x in changes]
    if not docs:
        return []
    avg = sum(map(len, docs))/len(docs) or 1
    scored = []
    for change, doc in zip(changes, docs):
        counts = Counter(doc)
        score = 0
        for term in set(tokens(question)):
            freq = counts[term]
            df = sum(term in d for d in docs)
            score += math.log(1+(len(docs)-df+0.5)/(df+0.5))*freq*2.5/(freq+1.5*(0.25+0.75*len(doc)/avg))
        if score > 0:
            scored.append((score, change))
    return [c for _, c in sorted(scored, key=lambda pair: -pair[0])[:limit]]


def validate_brief(raw, selected):
    brief = Brief.model_validate(raw)
    evidence = {c['id']: c for c in selected}
    seen = set()
    for finding in brief.findings:
        if finding.change_id not in evidence:
            raise ValueError('Model cited a change outside the retrieved evidence.')
        if finding.quote not in evidence[finding.change_id][finding.side]:
            raise ValueError('Model quotation is not an exact match on the cited side.')
        key = (finding.change_id, finding.side, finding.quote)
        if key in seen:
            raise ValueError('Duplicate finding.')
        seen.add(key)
    return brief.model_dump()
