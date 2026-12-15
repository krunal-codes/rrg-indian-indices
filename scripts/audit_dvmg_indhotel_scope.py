"""Read-only INDHOTEL scope admission, cutoff, readiness and replay verification."""
import dvmg_indhotel_scope as scope
from audit_dvmg_bse_scope import check as shared_check,run_audit


def check(store,batch,first):return shared_check(store,batch,first,module=scope)


if __name__=='__main__':run_audit(scope)
