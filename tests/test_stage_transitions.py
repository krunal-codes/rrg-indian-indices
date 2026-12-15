from scripts.stage_transitions import stage2_entry_status


def test_origin_is_before_current_consecutive_stage2_run_not_a_prior_entry():
    dates=['2026-12-07','2026-12-08','2026-12-09','2026-12-10','2026-12-11']
    row=stage2_entry_status(['Stage 1','Stage 2','Stage 3','Stage 2','Stage 2'],dates)
    assert row=={'stage2EntryDate':'2026-12-10','stage2EntryFrom':'Stage 3','stage2EntryKnown':True,'stage2EntryAsOf':'2026-12-11','stage2EntrySessionsAgo':None}
    row=stage2_entry_status(['Stage 4','Stage 1','Stage 2','Stage 2','Stage 2'],dates)
    assert row['stage2EntryFrom']=='Stage 1' and row['stage2EntryDate']=='2026-12-09'


def test_left_boundary_missing_and_non_stage2_never_infer_stage1():
    row=stage2_entry_status(['Stage 2']*5,['2026-12-01']*5)
    assert row['stage2EntryKnown'] is False and row['stage2EntryFrom'] is None
    assert stage2_entry_status(['Stage 1'],['2026-12-11'])['stage2EntryDate'] is None
    assert stage2_entry_status([],[])['stage2EntryAsOf'] is None


def test_sparse_stock_quotes_do_not_make_old_entry_look_recent():
    row=stage2_entry_status(['Stage 1','Stage 2','Stage 2'],['2026-12-01','2026-12-02','2026-12-11'],['2026-12-01','2026-12-02','2026-12-03','2026-12-04','2026-12-07','2026-12-08','2026-12-09','2026-12-10','2026-12-11'])
    assert row['stage2EntryFrom']=='Stage 1' and row['stage2EntrySessionsAgo']==7
    row=stage2_entry_status(['Stage 1','Stage 2'],['2026-12-10','2026-12-11'],['2026-12-10'])
    assert row['stage2EntrySessionsAgo'] is None
