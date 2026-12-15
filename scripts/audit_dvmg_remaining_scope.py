"""Audit one explicitly profiled issuer's separate scope admission and replay."""
import sys

from dvmg_remaining_scope import ISSUERS
from audit_dvmg_bse_scope import run_audit


if __name__=='__main__':
    if len(sys.argv)!=2 or sys.argv[1] not in ISSUERS:raise SystemExit('Provide one reviewed issuer symbol')
    run_audit(ISSUERS[sys.argv[1]])
