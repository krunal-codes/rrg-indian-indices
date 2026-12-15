import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Search, X } from 'lucide-react';
import type { RrgInstrument } from '../types/rrg';
import type { TerminalModule } from '../types/terminal';
import nseCatalog from '../data/nseClassificationCatalog.json';
const nifty500SubIndustries=[...nseCatalog.sector,...nseCatalog.industry,...nseCatalog.basic].filter(group=>group.count>0);

interface CommandItem {
  id: string;
  label: string;
  kind: string;
  onSelect: () => void;
}

interface CommandPaletteProps {
  open: boolean;
  onClose: () => void;
  onOpenModule: (mod: TerminalModule) => void;
  indiaInstruments: RrgInstrument[];
  onFocusIndiaInstrument: (id: string) => void;
  onDrillSubIndustry: (subId: string) => void;
}

export const CommandPalette: React.FC<CommandPaletteProps> = ({
  open,
  onClose,
  onOpenModule,
  indiaInstruments,
  onFocusIndiaInstrument,
  onDrillSubIndustry,
}) => {
  const [query, setQuery] = useState('');
  const inputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    if (open) {
      setQuery('');
      setTimeout(() => inputRef.current?.focus(), 20);
    }
  }, [open]);

  const items = useMemo<CommandItem[]>(() => {
    const mods: CommandItem[] = [
      { id: 'mod-overview', label: 'Market Overview (Phase, Breadth, Regime & Stress)', kind: 'Module', onSelect: () => onOpenModule('market-overview') },
      { id: 'mod-india', label: 'India RRG Terminal', kind: 'Module', onSelect: () => onOpenModule('india') },
      { id: 'mod-stage2', label: 'Stage 2 Stocks (Nifty 500)', kind: 'Module', onSelect: () => onOpenModule('stage2') },
      { id: 'mod-top-down', label: 'Top-Down Opportunities', kind: 'Module', onSelect: () => onOpenModule('top-down') },
      { id: 'mod-dvmg', label: 'DVMG Research (independent financial scores)', kind: 'Module', onSelect: () => onOpenModule('dvmg') },
      { id: 'mod-saved', label: 'Saved Stocks', kind: 'Module', onSelect: () => onOpenModule('saved-stocks') },
      { id: 'mod-ath', label: 'Monthly ATH Breakout (Nifty 500)', kind: 'Module', onSelect: () => onOpenModule('ath-breakout') },
      { id: 'mod-flows', label: 'Macro & FPI Flows', kind: 'Module', onSelect: () => onOpenModule('macro-flows') },
      { id: 'mod-world', label: 'World RRG (Global Macro)', kind: 'Module', onSelect: () => onOpenModule('world') },
    ];
    const insts: CommandItem[] = indiaInstruments.map((inst) => ({
      id: `inst-${inst.id}`,
      label: inst.name,
      kind: `${inst.assetType} · ${inst.watchlist || 'India'}`,
      onSelect: () => {
        onOpenModule('india');
        onFocusIndiaInstrument(inst.id);
      },
    }));
    const subs: CommandItem[] = nifty500SubIndustries.map((sub) => ({
      id: `sub-${sub.id}`,
      label: `Drill Stocks: ${sub.label}`,
      kind: sub.id.startsWith('nse-basic:')?'NSE Basic Industry':sub.id.startsWith('nse-sector:')?'NSE Sector':'NSE Industry',
      onSelect: () => onDrillSubIndustry(sub.id),
    }));
    return [...mods, ...insts, ...subs];
  }, [indiaInstruments, onOpenModule, onFocusIndiaInstrument, onDrillSubIndustry]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return items.slice(0, 14);
    return items.filter((it) => it.label.toLowerCase().includes(q) || it.kind.toLowerCase().includes(q)).slice(0, 18);
  }, [items, query]);

  if (!open) return null;

  return (
    <div className="cmd-backdrop" role="dialog" aria-modal="true" aria-label="Command palette" onClick={onClose}>
      <div className="cmd-modal" onClick={(e) => e.stopPropagation()}>
        <div className="cmd-input-row">
          <Search size={16} color="var(--text-muted)" />
          <input
            ref={inputRef}
            type="text"
            className="cmd-input"
            placeholder="Find a workspace, NSE group or stock…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Escape') onClose();
              if (e.key === 'Enter' && filtered.length > 0) {
                filtered[0].onSelect();
                onClose();
              }
            }}
          />
          <button
            type="button"
            className="pill-remove"
            aria-label="Close command palette"
            onClick={onClose}
          >
            <X size={15} />
          </button>
        </div>
        <div className="cmd-list">
          {filtered.length === 0 ? (
            <div style={{ padding: 14, fontSize: 12.5, color: 'var(--text-muted)' }}>No matching modules, indices, or sub-industries.</div>
          ) : (
            filtered.map((it) => (
              <button
                key={it.id}
                type="button"
                className="cmd-item"
                onClick={() => {
                  it.onSelect();
                  onClose();
                }}
              >
                <span>{it.label}</span>
                <span className="cmd-item-kind">{it.kind}</span>
              </button>
            ))
          )}
        </div>
      </div>
    </div>
  );
};
