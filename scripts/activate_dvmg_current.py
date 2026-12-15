#!/usr/bin/env python3
"""Select a verified current-data snapshot for the local dashboard only."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'data/dvmg/current'


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--directory',type=Path,required=True);args=parser.parse_args()
    directory=args.directory.resolve()
    if not directory.is_relative_to(BASE):raise ValueError('Snapshot outside current-data root')
    snapshot=directory/'snapshot.json';payload=json.loads(snapshot.read_text())
    if not payload.get('stocks') or not payload.get('input_manifest'):raise ValueError('Missing snapshot/source manifest')
    if payload.get('source_policy') and not payload['source_policy'].get('acquisition_complete'):
        raise ValueError('Incomplete source-only acquisition is not a releasable snapshot')
    for source in payload['input_manifest']:
        path=ROOT/source['path']
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=source['sha256']:
            raise ValueError('Snapshot source changed; rebuild and verify before activation: '+source['path'])
    if any(set(s['scores'])!=set('DVMG') for s in payload['stocks']):raise ValueError('Independent scores missing')
    active={'snapshot':str(snapshot.relative_to(BASE)),'sha256':hashlib.sha256(snapshot.read_bytes()).hexdigest(),
            'model_version':payload['model_version'],'activated_at':datetime.now(timezone.utc).isoformat(),
            'universe':payload['universe'],'reference_note':payload['reference_note']}
    tmp=BASE/'active.json.tmp';tmp.write_text(json.dumps(active,indent=2)+'\n');tmp.replace(BASE/'active.json')
    print(json.dumps({'active':active['snapshot'],'counts':payload['counts']}))

if __name__=='__main__':main()
