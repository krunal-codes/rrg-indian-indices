"""Audit HDFCBANK separate banking metadata admission."""
import dvmg_hdfc_metadata as module
from audit_dvmg_apar_metadata_admission import run_audit

if __name__=='__main__':run_audit(module)
