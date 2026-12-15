"""Synthetic XBRL only: avoid invented revisions through unit/context collisions."""
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from audit_dvmg_revision import compare_instances, parse_instance


def instance(value='0', context='c', unit='u', instant='2026-06-30', currency='INR', extra=''):
    return f'''<x:xbrl xmlns:x="http://www.xbrl.org/2003/instance" xmlns:t="urn:test"
        xmlns:i="urn:currency" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
      <x:context id="{context}"><x:entity><x:identifier scheme="urn:code">517569</x:identifier></x:entity>
        <x:period><x:instant>{instant}</x:instant></x:period></x:context>
      <x:unit id="{unit}"><x:measure>i:{currency}</x:measure></x:unit>
      <t:FundsUtilised contextRef="{context}" unitRef="{unit}" decimals="0">{value}</t:FundsUtilised>{extra}
    </x:xbrl>'''.encode()


def test_context_and_unit_id_renames_do_not_invent_changes():
    a = parse_instance(instance(value='1.0'))
    b = parse_instance(instance(value='1', context='renamed', unit='renamedUnit'))
    assert compare_instances(a, b)['changes'] == []
    for kwargs in [dict(instant='2026-03-31'), dict(currency='USD')]:
        result = compare_instances(a, parse_instance(instance(value='1', **kwargs)))
        assert {c['kind'] for c in result['changes']} == {'added', 'removed'}


def test_zero_empty_nil_and_missing_are_distinct():
    zero = instance()
    empty = instance(value='')
    nil = empty.replace(b'decimals="0"', b'decimals="0" xsi:nil="true"')
    assert [parse_instance(raw)[0]['state'] for raw in [zero, empty, nil]] == ['numeric', 'empty', 'nil']
    assert compare_instances(parse_instance(zero), parse_instance(nil))['changes'][0]['kind'] == 'changed'
    assert compare_instances(parse_instance(nil), [])['changes'][0]['kind'] == 'removed'


def test_duplicate_aspects_unresolved_references_and_entities_are_rejected():
    duplicate = '<t:FundsUtilised contextRef="c" unitRef="u" decimals="0">9</t:FundsUtilised>'
    for raw in [instance(extra=duplicate), instance().replace(b'contextRef="c"', b'contextRef="absent"'),
                b'<!DOCTYPE x [<!ENTITY e "data">]>' + instance(),
                ('<!DOCTYPE x [<!ENTITY e "data">]>' + instance().decode()).encode('utf-16-le'),
                instance(value='NaN')]:
        with pytest.raises(ValueError):
            parse_instance(raw)


def test_changed_amount_and_precision_are_both_retained():
    before = parse_instance(instance())
    after = parse_instance(instance(value='2759890000').replace(b'decimals="0"', b'decimals="-4"'))
    change = compare_instances(before, after)['changes'][0]
    assert change['before']['value'] == '0'
    assert change['after']['value'] == '2759890000'
    assert change['after']['decimals'] == '-4'
