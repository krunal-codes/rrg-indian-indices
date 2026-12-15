import { useSyncExternalStore } from 'react';
import terminalUrl from './terminalIntelligence.json?url';
import {loadAsset} from './loadAsset';
import regimeUrl from './riskRegimeData.json?url';
import stage2Url from './stage2Stocks.json?url';
import athUrl from './athBreakouts.json?url';
import { getBootstrapData, getWorldBootstrapData } from './rrgData';
import type { TerminalIntelligencePayload, Stage2StocksPayload, AthBreakoutsPayload } from '../types/terminal';
import type { RiskRegimeDatasetPayload } from '../types/riskRegime';

const [terminalRaw,regimeRaw,stage2Raw,athRaw]=await Promise.all([
 loadAsset<TerminalIntelligencePayload>(terminalUrl),loadAsset<RiskRegimeDatasetPayload>(regimeUrl),
 loadAsset<Stage2StocksPayload>(stage2Url),loadAsset<AthBreakoutsPayload>(athUrl),
]);
let snapshot = {
  india: getBootstrapData(), world: getWorldBootstrapData(),
  terminal: terminalRaw as unknown as TerminalIntelligencePayload,
  riskRegime: regimeRaw as unknown as RiskRegimeDatasetPayload,
  stage2: stage2Raw as Stage2StocksPayload,
  athBreakouts: athRaw as AthBreakoutsPayload,
};
export type AppDatasets = typeof snapshot;
const listeners = new Set<() => void>();
const subscribe = (listener: () => void) => { listeners.add(listener); return () => { listeners.delete(listener); }; };
export const getAppDatasets = () => snapshot;
export function applyRefreshedPayloads(payloads: Partial<AppDatasets>) {
  snapshot = { ...snapshot, ...Object.fromEntries(Object.entries(payloads).filter(([, value]) => value != null)) };
  listeners.forEach(listener => listener());
}
export function useAppDatasets() { return useSyncExternalStore(subscribe, getAppDatasets, getAppDatasets); }
