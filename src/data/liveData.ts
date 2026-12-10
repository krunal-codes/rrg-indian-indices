import { useSyncExternalStore } from 'react';
import terminalRaw from './terminalIntelligence.json';
import regimeRaw from './riskRegimeData.json';
import stage2Raw from './stage2Stocks.json';
import athRaw from './athBreakouts.json';
import { getBootstrapData, getWorldBootstrapData } from './rrgData';
import type { TerminalIntelligencePayload, Stage2StocksPayload, AthBreakoutsPayload } from '../types/terminal';
import type { RiskRegimeDatasetPayload } from '../types/riskRegime';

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
