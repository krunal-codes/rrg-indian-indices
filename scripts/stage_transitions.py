"""Observed Stage 2 entry origin; never infer Stage 1 from a short Stage 2 run."""
def stage2_entry_status(stages,dates,market_dates=None):
    result={'stage2EntryDate':None,'stage2EntryFrom':None,'stage2EntryKnown':False,'stage2EntryAsOf':str(dates[-1])[:10] if len(dates) else None,'stage2EntrySessionsAgo':None}
    if len(stages)!=len(dates) or not stages or stages[-1]!='Stage 2':return result
    start=len(stages)-1
    while start>0 and stages[start-1]=='Stage 2':start-=1
    result['stage2EntryDate']=str(dates[start])[:10]
    if start>0 and stages[start-1] in ('Stage 1','Stage 3','Stage 4'):
        result.update(stage2EntryFrom=stages[start-1],stage2EntryKnown=True)
    if result['stage2EntryKnown'] and market_dates is not None:
        observed=sorted(set(str(date)[:10] for date in market_dates))
        if observed and observed[-1]>=result['stage2EntryAsOf'] and result['stage2EntryDate'] in observed:
            result['stage2EntrySessionsAgo']=sum(result['stage2EntryDate']<date<=result['stage2EntryAsOf'] for date in observed)
    return result
