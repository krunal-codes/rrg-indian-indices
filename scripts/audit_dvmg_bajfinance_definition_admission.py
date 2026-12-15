"""Audit separately timed NBFC source definitions."""
import dvmg_bajfinance_definitions as module
from audit_dvmg_apar_definition_admission import run_audit

if __name__=='__main__':run_audit(module)
