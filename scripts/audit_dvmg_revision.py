"""Offline comparison of preserved flat XBRL instances for the bounded KEI case.

This is an evidence comparator, not a taxonomy validator or PIT reconstruction.
No schema fetch, entity expansion, network request or production fact import.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
import io
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from audit_dvmg_membership import verified_bytes

ROOT = Path(__file__).resolve().parents[1]
XBRLI = 'http://www.xbrl.org/2003/instance'
XBRLDI = 'http://xbrl.org/2006/xbrldi'
XSI = 'http://www.w3.org/2001/XMLSchema-instance'


def signature(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'))


def parse_instance(raw: bytes) -> list[dict]:
    # Reject UTF-16/32 NUL encoding as well as non-UTF-8 before the literal DTD
    # guard, so encoded declarations cannot bypass the bounded parser policy.
    raw.decode('utf-8')
    if len(raw) > 10_000_000 or b'\x00' in raw or b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():
        raise ValueError('Only bounded XML without DTD/entities is supported')
    namespaces = {}
    for _, (prefix, uri) in ET.iterparse(io.BytesIO(raw), events=['start-ns']):
        if prefix in namespaces and namespaces[prefix] != uri:
            raise ValueError('Namespace rebinding is unsupported; refuse ambiguous QNames')
        namespaces[prefix] = uri
    root = ET.fromstring(raw)
    if root.tag != f'{{{XBRLI}}}xbrl':
        raise ValueError('Not an XBRL instance')

    def qname(text):
        prefix, sep, local = text.partition(':')
        if not sep:
            local, prefix = prefix, ''
        if prefix not in namespaces:
            raise ValueError('Unresolved QName')
        return '{' + namespaces[prefix] + '}' + local

    def tree(el):
        # Context/unit IDs are references, not economic aspects. Typed-domain
        # text remains literal; only schema-defined QName positions are resolved.
        attrs = {k: (qname(v) if k == 'dimension' else v)
                 for k, v in el.attrib.items() if k != 'id'}
        text = el.text.strip() if el.text else None
        if text and el.tag in [f'{{{XBRLI}}}measure', f'{{{XBRLDI}}}explicitMember']:
            text = qname(text)
        return [el.tag, attrs, text, [tree(child) for child in el]]

    contexts, units = {}, {}
    for el in root:
        target = contexts if el.tag == f'{{{XBRLI}}}context' else units if el.tag == f'{{{XBRLI}}}unit' else None
        if target is not None:
            key = el.attrib.get('id')
            if not key or key in target:
                raise ValueError('Missing or duplicate context/unit ID')
            target[key] = tree(el)
    facts, seen = [], set()
    for el in root:
        if 'contextRef' not in el.attrib:
            continue
        if list(el):
            raise ValueError('Structured facts/tuples are unsupported')
        context_id, unit_id = el.attrib['contextRef'], el.attrib.get('unitRef')
        if context_id not in contexts or (unit_id is not None and unit_id not in units):
            raise ValueError('Unresolved fact context/unit')
        aspects = {'concept': el.tag, 'context': contexts[context_id],
                   'unit': units[unit_id] if unit_id is not None else None,
                   'language': el.attrib.get('{http://www.w3.org/XML/1998/namespace}lang')}
        key = signature(aspects)
        if key in seen:
            raise ValueError('Duplicate fact aspects; refuse last-value-wins')
        seen.add(key)
        text = el.text.strip() if el.text else None
        nil = el.attrib.get(f'{{{XSI}}}nil', 'false')
        if nil not in ['true', 'false', '1', '0']:
            raise ValueError('Invalid nil attribute')
        state = 'nil' if nil in ['true', '1'] else 'empty' if text is None else 'numeric' if unit_id else 'text'
        if state == 'nil' and text is not None:
            raise ValueError('Nil fact carries content')
        value = text
        if state == 'numeric':
            try:
                number = Decimal(text)
            except InvalidOperation as exc:
                raise ValueError('Invalid numeric fact') from exc
            if not number.is_finite():
                raise ValueError('Non-finite numeric fact')
            value = format(number, 'f')
        facts.append({'aspects': aspects, 'context_id': context_id, 'unit_id': unit_id,
                      'state': state, 'value': value, 'decimals': el.attrib.get('decimals'),
                      'precision': el.attrib.get('precision')})
    if not facts:
        raise ValueError('No flat XBRL facts')
    return facts


def compare_instances(before: list[dict], after: list[dict]) -> dict:
    maps = [{signature(f['aspects']): f for f in facts} for facts in [before, after]]
    changes, unchanged = [], 0
    for key in sorted(maps[0].keys() | maps[1].keys()):
        old, new = maps[0].get(key), maps[1].get(key)
        fields = ['state', 'decimals', 'precision']
        same_value = old is not None and new is not None and (
            Decimal(old['value']) == Decimal(new['value'])
            if old['state'] == new['state'] == 'numeric' else old['value'] == new['value'])
        if old is not None and new is not None and same_value and all(old[k] == new[k] for k in fields):
            unchanged += 1
            continue
        changes.append({'kind': 'added' if old is None else 'removed' if new is None else 'changed',
                        'before': old, 'after': new})
    return {'before_facts': len(before), 'after_facts': len(after),
            'unchanged_facts': unchanged, 'changes': changes}


def main():
    base = ROOT / 'research/dvmg/reports'
    directory = base / 'pilot-kei-revision'
    manifest = json.loads((directory / 'xml-retrieval.json').read_text())
    metadata = json.loads((base / 'pilot/metadata-discovery.json').read_text())
    records = {str(r['sequence_id']): r for req in metadata['requests'] if req['symbol'] == 'KEI'
               for r in req['records'] if r['sequence_id'] in ['181927', '181957']}
    instances, sources = [], []
    for sequence in ['181927', '181957']:
        source = next(a for a in manifest['attempts'] if a['sequence_id'] == sequence)
        if source['url'] != records[sequence]['xbrl_url']:
            raise ValueError('Source URL does not match preserved exchange metadata')
        facts = parse_instance(verified_bytes(ROOT, source))
        def field(name):
            matches = [f for f in facts if f['aspects']['concept'].endswith('}' + name) and f['context_id'] == 'OneD']
            if len(matches) != 1:
                raise ValueError('Missing/ambiguous issuer or basis')
            return matches[0]['value']
        if (field('Symbol'), field('ISIN'), field('NatureOfReportStandaloneConsolidated')) != ('KEI', 'INE878B01027', 'Standalone'):
            raise ValueError('Issuer or accounting scope mismatch')
        # Explicitly inspect the duration/entity of the current-period context.
        context = next(f['aspects']['context'] for f in facts if f['context_id'] == 'OneD')
        for expected in ['517569', '2026-04-01', '2026-06-30']:
            if expected not in signature(context):
                raise ValueError('Unexpected period/entity')
        instances.append(facts)
        sources.append({'sequence_id': sequence, 'source': source, 'metadata': records[sequence]})
    result = compare_instances(*instances)
    # Demonstrate reversibility at parsed-fact level against a complete observed
    # base. This cannot reconstruct XML serialization or its publication time.
    restored = {signature(f['aspects']): f for f in instances[1]}
    for change in result['changes']:
        before, after = change['before'], change['after']
        key = signature((before or after)['aspects'])
        if before is None:
            restored.pop(key)
        else:
            restored[key] = before
    if compare_instances(instances[0], list(restored.values()))['changes']:
        raise ValueError('Parsed fact reconstruction failed')
    result.update(scope='All supported flat facts in the two currently retrievable XML instances; not taxonomy validation',
                  sources=sources, original_vintage_certified=False, point_in_time_ready=False,
                  parsed_fact_reverse_reconstruction_matches=True,
                  publication_limit='Retrieved after filing; exchange metadata labels versions but does not certify these exact bytes at original publication')
    (directory / 'comparison.json').write_text(json.dumps(result, indent=2) + '\n')
    for sequence, facts in zip(['181927', '181957'], instances):
        (directory / f'facts-{sequence}.json').write_text(json.dumps(facts, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ['before_facts', 'after_facts', 'unchanged_facts']}))
    print('Changed facts:', len(result['changes']))


if __name__ == '__main__':
    main()
