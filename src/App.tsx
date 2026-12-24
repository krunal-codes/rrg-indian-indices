import { formatDisplayDate } from './data/displayDate';
import {stepWindowEndIndex} from './data/rrgWindow';
import {replaceCheckedType,toggleCheckedView} from './data/rrgSelection';
import {supportedBenchmarkIds} from './data/benchmarkSupport';
import {selectNseChartGroups} from './data/nseClassification';
import {ErrorBoundary} from './components/ErrorBoundary';
import {LatestRequest} from './data/latestRequest';
import {modules,moduleFromSearch,moduleUrl} from './data/navigation';
import { readApiJson } from './data/apiResponse';
import {Suspense, lazy, useEffect, useMemo, useRef, useState} from 'react';
import {
  ChevronLeft,
  ChevronRight,
  Download,
  FileSpreadsheet,
  Info,
  Maximize2,
  Minimize2,
  Moon,
  Search,
  Sun,
  Wand2,
  X,
} from 'lucide-react';
import { RrgChart } from './components/RrgChart';
import { RrgSidebar } from './components/RrgSidebar';
import { RrgTable } from './components/RrgTable';
import {NseMembers,type NseMember} from './components/NseMembers';
import { SectorRotationIntel } from './components/SectorRotationIntel';
import { CommandPalette } from './components/CommandPalette';
import { SectorInspectorCard } from './components/SectorInspectorCard';

const MarketOverview = lazy(() =>
  import('./components/MarketOverview').then((m) => ({ default: m.MarketOverview })),
);
const MacroFlowsDashboard = lazy(() =>
  import('./components/MacroFlowsDashboard').then((m) => ({ default: m.MacroFlowsDashboard })),
);
const TopDownView = lazy(() => import('./components/TopDownView').then(m => ({ default: m.TopDownView })));
const EmergingLeadersView = lazy(() => import('./components/EmergingLeadersView').then(m => ({ default: m.EmergingLeadersView })));
const VlrtStrategyView = lazy(() => import('./components/VlrtStrategyView').then(m => ({ default: m.VlrtStrategyView })));
const BandhanStrategyView = lazy(() => import('./components/BandhanStrategyView').then(m => ({ default: m.BandhanStrategyView })));
const DataHealthView = lazy(() => import('./components/DataHealthView').then(m => ({ default: m.DataHealthView })));
const DvmgView = lazy(() => import('./components/DvmgView').then((m) => ({ default: m.DvmgView })));
const Stage2View = lazy(() =>
  import('./components/Stage2View').then((m) => ({ default: m.Stage2View })),
);
const AthBreakoutView = lazy(() =>
  import('./components/AthBreakoutView').then((m) => ({ default: m.AthBreakoutView })),
);
import {
  DEFAULT_IDS_BY_TYPE,
  WORLD_DEFAULT_IDS_BY_TYPE,
  getBootstrapData,
  getWorldBootstrapData,
} from './data/rrgData';
import { exportRrgTableCsv } from './data/terminalData';
import { useSavedStocks } from './data/savedStocks';
import { applyRefreshedPayloads } from './data/liveData';
import type { TerminalModule } from './types/terminal';
import type {
  AssetType,
  CurrencyMode,
  RrgBootstrapPayload,
  RrgUniverse,
  Timeframe,
  ZoneFilter,
} from './types/rrg';
import { getQuadrant, pickReferenceEndDate, resolveSeriesWindow } from './types/rrg';

const DISTINCT_PALETTE = [
  '#1677ff', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6',
  '#06b6d4', '#ec4899', '#f97316', '#6366f1', '#14b8a6',
  '#84cc16', '#0ea5e9', '#d946ef', '#e11d48', '#059669',
];

export function App() {
  const savedStocks = useSavedStocks();
  const indiaRequests=useRef(new LatestRequest());
  const [activeModule,setActiveModule]=useState<TerminalModule>(()=>moduleFromSearch(window.location.search));
  useEffect(()=>{
    const update=()=>setActiveModule(moduleFromSearch(window.location.search));
    window.addEventListener('popstate',update);
    return()=>window.removeEventListener('popstate',update);
  },[]);
  useEffect(()=>{
    const next=moduleUrl(window.location.href,activeModule);
    if(next!==window.location.pathname+window.location.search+window.location.hash)window.history.pushState(null,'',next);
    if(activeModule==='india'||activeModule==='world'){
      setUniverse(activeModule);
      setTimeframeByUniverse(prev=>({...prev,[activeModule]:'monthly'}));
    }
    setRefreshFeedback(null);
    if(activeModule!=='india')indiaRequests.current.cancel();
    setIsAnimating(false);
    document.title=`${modules.find(m=>m.id===activeModule)?.label??'India RRG'} · Relative Strength Terminal`;
  },[activeModule]);
  const [universe, setUniverse] = useState<RrgUniverse>(()=>moduleFromSearch(window.location.search)==='world'?'world':'india');
  const [dataByUniverse, setDataByUniverse] = useState<
    Record<RrgUniverse, RrgBootstrapPayload>
  >(() => ({
    india: getBootstrapData(),
    world: getWorldBootstrapData(),
  }));

  const [currencyMode, setCurrencyMode] = useState<CurrencyMode>('usd');

  const bootstrap = dataByUniverse[universe];
  const allInstruments = bootstrap.instruments;
  const benchmarks =
    universe === 'world' && currencyMode === 'local' && bootstrap.benchmarksLocal
      ? bootstrap.benchmarksLocal
      : bootstrap.benchmarks;

  const [refreshFeedback, setRefreshFeedback] = useState<{kind: 'success' | 'error'; text: string} | null>(null);
  const [nseMembership,setNseMembership]=useState<{name:string;members:NseMember[]}|null>(null);

  const [timeframeByUniverse, setTimeframeByUniverse] = useState<
    Record<RrgUniverse, Timeframe>
  >({
    india: 'monthly',
    world: 'monthly',
  });
  const timeframe = timeframeByUniverse[universe];
  const setTimeframe = (nextTf: Timeframe) => {
    setTimeframeByUniverse((prev) => ({ ...prev, [universe]: nextTf }));
    if (
      universe === 'india' &&
      activeTab === 'Index' &&
      selectedIds.length > 0 &&
      selectedIds.every((id) => id.startsWith('SUB_')||id.startsWith('IND_NSE_')||id.startsWith('SEC_NSE_'))
    ) {
      const selection = selectNseChartGroups(selectedInstruments, nextTf);
      const plotted = selection.plotted;
      setCheckedByUniverse((prev) => ({
        ...prev,
        india: replaceCheckedType(prev.india,dataByUniverse.india.instruments,'Index',plotted),
      }));
      setRefreshFeedback({
        kind: 'success',
        text: `${selection.ready.length} NSE groups with confirmed ${nextTf} RRG · ${plotted.length} plotted. Use Zone or table checkboxes to change the selection.`,
      });
    }
  };

  const [benchmarkByUniverse, setBenchmarkByUniverse] = useState<
    Record<RrgUniverse, string>
  >(() => ({
    india:
      dataByUniverse.india.benchmarks.find((b) => b.id === 'NIFTY_50_TRI')?.id ??
      dataByUniverse.india.benchmarks.find((b) => b.id === 'NIFTY_50')?.id ??
      dataByUniverse.india.benchmarks[0]?.id ??
      'NIFTY_50',
    world: dataByUniverse.world.benchmarks[0]?.id ?? 'ACWI',
  }));
  const benchmarkId = benchmarkByUniverse[universe];
  const setBenchmarkId = (nextId: string) => {
    setBenchmarkByUniverse((prev) => ({ ...prev, [universe]: nextId }));
  };

  const [tailLengthByUniverse, setTailLengthByUniverse] = useState<
    Record<RrgUniverse, number>
  >({
    india: 6,
    world: 6,
  });
  const tailLength = tailLengthByUniverse[universe];
  const setTailLength = (nextLen: number) => {
    setTailLengthByUniverse((prev) => ({ ...prev, [universe]: nextLen }));
  };

  const [includePartial, setIncludePartial] = useState<boolean>(false);
  const [windowEndIndex, setWindowEndIndex] = useState<number>(99);
  const [zoneFilter, setZoneFilter] = useState<ZoneFilter>('All');
  const [showAllLegend, setShowAllLegend] = useState<boolean>(false);
  const [showInfo, setShowInfo] = useState<boolean>(false);
  const [isAnimating, setIsAnimating] = useState<boolean>(false);
  const [playbackSpeed, setPlaybackSpeed] = useState<0.5 | 1 | 2>(1);
  const [displayMode, setDisplayMode] = useState<'All' | 'Leading' | 'Improving' | 'Weakening' | 'Lagging'>('All');
  const [isFullscreen, setIsFullscreen] = useState<boolean>(false);
  const [inspectedId, setInspectedId] = useState<string | null>(null);
  const [cmdOpen, setCmdOpen] = useState<boolean>(false);
  const [theme, setTheme] = useState<'light' | 'dark'>(() => {
    if (typeof window !== 'undefined' && window.localStorage.getItem('rrg-theme') === 'dark') {
      return 'dark';
    }
    return 'light';
  });

  useEffect(() => {
    if (typeof document !== 'undefined') {
      document.documentElement.setAttribute('data-theme', theme);
    }
    if (typeof window !== 'undefined') {
      window.localStorage.setItem('rrg-theme', theme);
    }
  }, [theme]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setCmdOpen((v) => !v);
      } else if (e.key === 'Escape' && isFullscreen) {
        setIsFullscreen(false);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [isFullscreen]);

  const [tabByUniverse, setTabByUniverse] = useState<
    Record<RrgUniverse, AssetType>
  >({
    india: 'Index',
    world: 'Index',
  });
  const CORE_INDIA_BENCHMARKS = new Set(['NIFTY_TOTAL_MARKET', 'NIFTY_50', 'NIFTY_500', 'NIFTY_50_TRI']);
  const activeTab = tabByUniverse[universe];

  const setActiveTab = (nextTab: AssetType) => {
    setTabByUniverse((prev) => ({ ...prev, [universe]: nextTab }));
    if (universe === 'india' && nextTab !== 'Stock' && !CORE_INDIA_BENCHMARKS.has(benchmarkId)) {
      setBenchmarkByUniverse((prev) => ({ ...prev, india: 'NIFTY_50' }));
    }
  };

  const [selectedByUniverse, setSelectedByUniverse] = useState<
    Record<RrgUniverse, Record<AssetType, string[]>>
  >(() => ({
    india: {
      Index: [...DEFAULT_IDS_BY_TYPE.Index],
      Stock: [...DEFAULT_IDS_BY_TYPE.Stock],
      ETF: [...DEFAULT_IDS_BY_TYPE.ETF],
    },
    world: {
      Index: [...WORLD_DEFAULT_IDS_BY_TYPE.Index],
      Stock: [...WORLD_DEFAULT_IDS_BY_TYPE.Stock],
      ETF: [...WORLD_DEFAULT_IDS_BY_TYPE.ETF],
    },
  }));
  const selectedIdsByType = selectedByUniverse[universe];

  const [checkedByUniverse, setCheckedByUniverse] = useState<
    Record<RrgUniverse, Set<string>>
  >(() => ({
    india: new Set([
      ...DEFAULT_IDS_BY_TYPE.Index,
      ...DEFAULT_IDS_BY_TYPE.Stock,
      ...DEFAULT_IDS_BY_TYPE.ETF,
    ]),
    world: new Set([
      ...WORLD_DEFAULT_IDS_BY_TYPE.Index,
      ...WORLD_DEFAULT_IDS_BY_TYPE.ETF,
    ]),
  }));
  const checkedIds = checkedByUniverse[universe];

  const selectedIds = selectedIdsByType[activeTab];
  const visibleBenchmarks = useMemo(() => {
    if (universe !== 'india') return benchmarks;
    const candidates=activeTab==='Stock'?benchmarks:benchmarks.filter(b=>CORE_INDIA_BENCHMARKS.has(b.id));
    const selected=allInstruments.filter(instrument=>selectedIds.includes(instrument.id));
    const supported=new Set(supportedBenchmarkIds(selected,candidates.map(b=>b.id)));
    return candidates.filter(b=>supported.has(b.id));
  }, [universe,activeTab,benchmarks,allInstruments,selectedIds]);
  useEffect(()=>{
    if(universe==='india'&&visibleBenchmarks.length&&!visibleBenchmarks.some(b=>b.id===benchmarkId)){
      setBenchmarkByUniverse(prev=>({...prev,india:visibleBenchmarks.find(b=>b.id==='NIFTY_50_TRI')?.id??visibleBenchmarks[0].id}));
    }
  },[universe,visibleBenchmarks,benchmarkId]);


  const svgRef = useRef<SVGSVGElement | null>(null);

  const benchmark = useMemo(
    () => benchmarks.find((b) => b.id === benchmarkId) ?? benchmarks[0],
    [benchmarks, benchmarkId],
  );

  const activeBenchmark = useMemo(() => {
    if (!benchmark.series) return benchmark;
    const filterPts = (pts: NonNullable<typeof benchmark.series>['weekly']) =>
      includePartial ? pts : pts.filter((pt) => !pt.isPartial);
    return {
      ...benchmark,
      series: {
        weekly: filterPts(benchmark.series.weekly),
        monthly: filterPts(benchmark.series.monthly),
      },
    };
  }, [benchmark, includePartial]);

  const activeInstruments = useMemo(() => {
    const filterPts = (pts: (typeof allInstruments)[number]['series']['weekly']) =>
      includePartial ? pts : pts.filter((pt) => !pt.isPartial);
    const useLocalWorld = universe === 'world' && currencyMode === 'local';
    return allInstruments.map((inst) => {
      const baseSeries = useLocalWorld
        ? inst.localSeriesByBenchmark?.[benchmarkId] ??
          inst.localSeries ??
          inst.seriesByBenchmark?.[benchmarkId] ??
          inst.series
        : inst.seriesByBenchmark?.[benchmarkId] ?? (universe==='india'&&inst.seriesByBenchmark?{weekly:[],monthly:[]}:inst.series);
      return {
        ...inst,
        changePct:
          useLocalWorld && inst.localChangePct !== undefined
            ? inst.localChangePct
            : inst.changePct,
        series: {
          weekly: filterPts(baseSeries.weekly),
          monthly: filterPts(baseSeries.monthly),
        },
      };
    });
  }, [allInstruments, benchmarkId, includePartial, universe, currencyMode]);

  const selectedInstruments = useMemo(() => {
    const usedColors = new Set<string>();
    return selectedIds
      .map((id) => activeInstruments.find((inst) => inst.id === id))
      .filter((inst): inst is NonNullable<typeof inst> => Boolean(inst))
      .map((inst) => {
        let color = inst.color;
        if (usedColors.has(color)) {
          const available = DISTINCT_PALETTE.find((c) => !usedColors.has(c));
          if (available) color = available;
        }
        usedColors.add(color);
        return color === inst.color ? inst : { ...inst, color };
      });
  }, [activeInstruments, selectedIds]);

  const maxWindowIndex = useMemo(() => {
    const pool = selectedInstruments.length > 0 ? selectedInstruments : activeInstruments;
    let maxLen = 1;
    for (const inst of pool) {
      const len = inst.series[timeframe]?.length ?? 0;
      if (len > maxLen) maxLen = len;
    }
    return Math.max(1, maxLen - 1);
  }, [selectedInstruments, activeInstruments, timeframe]);

  useEffect(() => {
    setWindowEndIndex(maxWindowIndex);
  }, [universe, timeframe, includePartial, benchmarkId, currencyMode, maxWindowIndex]);

  const effectiveWindowEndIndex = Math.min(windowEndIndex, maxWindowIndex);

  const currentEndDate = useMemo(() => {
    const pool = selectedInstruments.length > 0 ? selectedInstruments : activeInstruments;
    return (
      pickReferenceEndDate(pool, timeframe, effectiveWindowEndIndex) ??
      bootstrap.asOfDate
    );
  }, [selectedInstruments, activeInstruments, timeframe, effectiveWindowEndIndex, bootstrap.asOfDate]);

  const availableSelectedInstruments = useMemo(()=>selectedInstruments.filter(inst=>{
    const {endPoint}=resolveSeriesWindow(inst.series[timeframe],effectiveWindowEndIndex,0,currentEndDate);
    return endPoint&&Number.isFinite(endPoint.rsRatio)&&Number.isFinite(endPoint.rsMomentum);
  }),[selectedInstruments,timeframe,effectiveWindowEndIndex,currentEndDate]);

  const zoneFilteredInstruments = useMemo(() => {
    return availableSelectedInstruments.filter((inst) => {
      const { endPoint: pt } = resolveSeriesWindow(
        inst.series[timeframe],
        effectiveWindowEndIndex,
        0,
        currentEndDate,
      );
      const q = pt ? getQuadrant(pt.rsRatio, pt.rsMomentum) : null;
      if (zoneFilter !== 'All' && q !== zoneFilter) return false;
      if (displayMode !== 'All') {
        if (!pt || !q) return false;
        return q === displayMode;
      }
      return true;
    });
  }, [availableSelectedInstruments, zoneFilter, displayMode, timeframe, effectiveWindowEndIndex, currentEndDate]);

  const visibleIds = useMemo(() => {
    const allowed = new Set(zoneFilteredInstruments.map((i) => i.id));
    return new Set([...checkedIds].filter((id) => allowed.has(id)));
  }, [zoneFilteredInstruments, checkedIds]);

  // Historic animation playback
  useEffect(() => {
    if (!isAnimating) return;
    const ms = Math.round(220 / playbackSpeed);
    const timer = window.setInterval(() => {
      setWindowEndIndex((prev) => {
        if (prev >= maxWindowIndex) {
          setIsAnimating(false);
          return maxWindowIndex;
        }
        return prev + 1;
      });
    }, ms);
    return () => window.clearInterval(timer);
  }, [isAnimating, maxWindowIndex, playbackSpeed]);

  const handleAnimateClick = () => {
    if (isAnimating) {
      setIsAnimating(false);
      return;
    }
    setWindowEndIndex(Math.min(maxWindowIndex, Math.max(tailLength + 1, 10)));
    setIsAnimating(true);
  };

  const handleToggleOne = (id: string) => {
    setCheckedByUniverse((prev) => {
      const next = new Set(prev[universe]);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return { ...prev, [universe]: next };
    });
  };

  const handleToggleAll = (checked: boolean) => {
    setCheckedByUniverse((prev) => ({
      ...prev,
      [universe]: toggleCheckedView(prev[universe],zoneFilteredInstruments.map(item=>item.id),checked),
    }));
  };

  const handleAddInstrument = (id: string) => {
    setSelectedByUniverse((prev) => {
      const list = prev[universe][activeTab];
      if (list.includes(id)) return prev;
      return {
        ...prev,
        [universe]: { ...prev[universe], [activeTab]: [...list, id] },
      };
    });
    setCheckedByUniverse((prev) => ({
      ...prev,
      [universe]: new Set([...prev[universe], id]),
    }));
  };

  const handleAddInstruments = (ids: string[]) => {
    setSelectedByUniverse((prev) => {
      const set = new Set(prev[universe][activeTab]);
      ids.forEach((id) => set.add(id));
      return {
        ...prev,
        [universe]: { ...prev[universe], [activeTab]: Array.from(set) },
      };
    });
    setCheckedByUniverse((prev) => {
      const next = new Set(prev[universe]);
      ids.forEach((id) => next.add(id));
      return { ...prev, [universe]: next };
    });
  };

  const handleRemoveInstrument = (id: string) => {
    setSelectedByUniverse((prev) => ({
      ...prev,
      [universe]: {
        ...prev[universe],
        [activeTab]: prev[universe][activeTab].filter((x) => x !== id),
      },
    }));
    setCheckedByUniverse((prev) => {
      const next = new Set(prev[universe]);
      next.delete(id);
      return { ...prev, [universe]: next };
    });
  };

  const [customWatchlistsByUniverse, setCustomWatchlistsByUniverse] = useState<
    Record<RrgUniverse, Array<{ name: string; ids: string[] }>>
  >(() => {
    try {
      const raw = window.localStorage.getItem('rrg_custom_watchlists_v1');
      if (raw) return JSON.parse(raw);
    } catch {
      // ignore storage errors
    }
    return { india: [], world: [] };
  });

  const saveWatchlist = (name: string) => {
    const ids = [...selectedIds];
    setCustomWatchlistsByUniverse((prev) => {
      const filtered = prev[universe].filter((w) => w.name !== name);
      const next = {
        ...prev,
        [universe]: [...filtered, { name, ids }],
      };
      try {
        window.localStorage.setItem('rrg_custom_watchlists_v1', JSON.stringify(next));
      } catch {
        // ignore storage errors
      }
      return next;
    });
  };

  const deleteWatchlist = (name: string) => {
    setCustomWatchlistsByUniverse((prev) => {
      const next = {
        ...prev,
        [universe]: prev[universe].filter((w) => w.name !== name),
      };
      try {
        window.localStorage.setItem('rrg_custom_watchlists_v1', JSON.stringify(next));
      } catch {
        // ignore storage errors
      }
      return next;
    });
  };

  const handleAddWatchlist = (watchlistName: string) => {
    const matches = allInstruments
      .filter((inst) => {
        if (universe === 'world') {
          return (
            watchlistName === 'All Markets' ||
            inst.watchlist === watchlistName ||
            inst.categories?.includes(watchlistName)
          );
        }
        return inst.assetType === activeTab && inst.watchlist === watchlistName;
      })
      .map((inst) => inst.id);
    setSelectedByUniverse((prev) => ({
      ...prev,
      [universe]: { ...prev[universe], [activeTab]: matches },
    }));
    setCheckedByUniverse((prev) => {
      const next = new Set(prev[universe]);
      matches.forEach((id) => next.add(id));
      return { ...prev, [universe]: next };
    });
  };

  const handleReplaceSelection = (ids: string[]) => {
    setSelectedByUniverse((prev) => ({
      ...prev,
      [universe]: { ...prev[universe], [activeTab]: ids },
    }));
    setCheckedByUniverse((prev) => {
      const next = new Set(prev[universe]);
      ids.forEach((id) => next.add(id));
      return { ...prev, [universe]: next };
    });
  };

  const handleOpenModule = (mod: TerminalModule) => {
    setActiveModule(mod);
    setRefreshFeedback(null);
    if (mod === 'india') setUniverse('india');
    if (mod === 'world') setUniverse('world');
    if (typeof window !== 'undefined') {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  };

  const handleJumpToIndiaSector = (sectorId: string) => {
    setIsAnimating(false);
    setZoneFilter('All');
    setUniverse('india');
    setActiveModule('india');
    setTabByUniverse((prev) => ({ ...prev, india: 'Index' }));
    handleAddInstrument(sectorId);
    if (typeof window !== 'undefined') {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  };

  const handleDrillSectorStocks = async (sectorId: string) => {
    const request=indiaRequests.current.begin();
    setIsAnimating(false);
    setZoneFilter('All');
    setUniverse('india');
    setActiveModule('india');
    setTabByUniverse((prev) => ({ ...prev, india: 'Stock' }));
    setNseMembership(null);
    const isNseUnclassified=sectorId==='nse-unclassified';
    const isNseSector=sectorId.startsWith('nse-sector:');
    const isNseBasic=sectorId.startsWith('nse-basic:');
    const isNseIndustry=sectorId.startsWith('nse-industry:');
    const isIndustry = sectorId.startsWith('ind:');
    const isSubIndustry = sectorId.startsWith('sub:');
    const displayLabel = isIndustry || isSubIndustry ? sectorId.slice(4) : sectorId;
    setRefreshFeedback({ kind: 'success', text: `Loading ${displayLabel} constituent stocks (Weekly & Monthly)…` });
    try {
      const url = isNseBasic||isNseIndustry||isNseSector||isNseUnclassified
        ? `/api/india/nse-classification-stocks?level=${isNseUnclassified?'unclassified':isNseBasic?'basic':isNseSector?'sector':'industry'}&code=${encodeURIComponent(sectorId.split(':')[1]||'')}`
        : isSubIndustry
        ? `/api/india/sub-industry-stocks?subIndustry=${encodeURIComponent(displayLabel)}&benchmark=NIFTY_50_TRI`
        : isIndustry
          ? `/api/india/industry-stocks?industry=${encodeURIComponent(displayLabel)}&benchmark=NIFTY_50`
          : `/api/india/sector-stocks?sectorId=${encodeURIComponent(sectorId)}`;
      const resp = await fetch(url,{signal:request.signal});
      const data = await readApiJson(resp);
      if(!request.isCurrent())return;
      if (!resp.ok || !data.ok || !Array.isArray(data.instruments)) {
        throw new Error(data.error || `Failed to load ${sectorId} stocks`);
      }
      const fetchedInsts = data.instruments as RrgBootstrapPayload['instruments'];
      const fetchedBenchmarks = (data.benchmarks ?? []) as RrgBootstrapPayload['benchmarks'];
      const defaultBench = (data.defaultBenchmarkId as string) || 'NIFTY_50';

      setDataByUniverse((prev) => {
        const cur = prev.india;
        const instMap = new Map(cur.instruments.map((i) => [i.id, i]));
        for (const fi of fetchedInsts) {
          instMap.set(fi.id, fi);
        }
        const benchMap = new Map(cur.benchmarks.map((b) => [b.id, b]));
        for (const fb of fetchedBenchmarks) {
          benchMap.set(fb.id, fb);
        }
        return {
          ...prev,
          india: {
            ...cur,
            benchmarks: Array.from(benchMap.values()),
            instruments: Array.from(instMap.values()),
          },
        };
      });

      if(Array.isArray(data.members))setNseMembership({name:data.membershipName||displayLabel,members:data.members});
      const stockIds = fetchedInsts.map((i) => i.id);
      const readyIds=selectNseChartGroups(fetchedInsts,timeframe).ready;
      const initialChecked = readyIds.length <= 30 ? readyIds : readyIds.slice(0, 20);
      setBenchmarkByUniverse((prev) => ({ ...prev, india: defaultBench }));
      setWindowEndIndex(999);
      setSelectedByUniverse((prev) => ({
        ...prev,
        india: { ...prev.india, Stock: stockIds },
      }));
      setCheckedByUniverse((prev) => ({
        ...prev,
        india: new Set([
          ...Array.from(prev.india).filter((id) => !stockIds.includes(id)),
          ...initialChecked,
        ]),
      }));
      setRefreshFeedback({
        kind: 'success',
        text: `Loaded ${stockIds.length} priced stocks for ${data.membershipName||displayLabel} vs ${defaultBench} (Weekly & Monthly).${stockIds.length > 30 ? ' Top 20 checked on chart; use table checkboxes for all.' : ''}`,
      });
      if (typeof window !== 'undefined') {
        window.scrollTo({ top: 0, behavior: 'smooth' });
      }
    } catch (err) {
      if(!request.isCurrent())return;
      setRefreshFeedback({
        kind: 'error',
        text: err instanceof Error ? err.message : 'Failed to load sector stocks',
      });
    }
  };

  const handleLoadSubIndustriesIndex = async (level:'sector'|'industry'|'basic'='sector') => {
    const request=indiaRequests.current.begin();
    loadedNseHierarchy.current=level;
    setNseMembership(null);
    const groupLabel={sector:'NSE Sectors',industry:'NSE Industries',basic:'NSE Basic Industries'}[level];
    setIsAnimating(false);
    setZoneFilter('All');
    setUniverse('india');
    setActiveModule('india');
    setTabByUniverse((prev) => ({ ...prev, india: 'Index' }));
    setRefreshFeedback({ kind: 'success', text: `Loading ${groupLabel} against Nifty 50 TRI…` });
    try {
      const resp = await fetch(`/api/india/nse-classification-rrg?level=${level}`,{signal:request.signal});
      const data = await readApiJson(resp);
      if(!request.isCurrent())return;
      if (!resp.ok || !data.ok || !Array.isArray(data.instruments)) {
        throw new Error(data.error || 'Failed to load sub-industries');
      }
      confirmedNseHierarchy.current=level;
      const fetchedInsts = data.instruments as RrgBootstrapPayload['instruments'];
      const fetchedBenchmarks=(data.benchmarks??[]) as RrgBootstrapPayload['benchmarks'];
      setDataByUniverse((prev) => {
        const cur = prev.india;
        const instMap = new Map(cur.instruments.filter(i=>!i.id.startsWith('SUB_')&&!i.id.startsWith('IND_')&&!i.id.startsWith('SEC_NSE_')).map((i) => [i.id, i]));
        for (const fi of fetchedInsts) {
          instMap.set(fi.id, fi);
        }
        return {
          ...prev,
          india: {
            ...cur,
            benchmarks:[...cur.benchmarks.filter(b=>!fetchedBenchmarks.some(next=>next.id===b.id)),...fetchedBenchmarks],
            instruments: Array.from(instMap.values()),
          },
        };
      });
      const subIds = fetchedInsts.map((i) => i.id);
      const selection = selectNseChartGroups(fetchedInsts, timeframe);
      const initialChecked = selection.plotted;
      setBenchmarkByUniverse((prev) => ({ ...prev, india: 'NIFTY_50_TRI' }));
      setWindowEndIndex(999);
      setSelectedByUniverse((prev) => ({
        ...prev,
        india: { ...prev.india, Index: subIds },
      }));
      setCheckedByUniverse((prev) => ({
        ...prev,
        india: replaceCheckedType(prev.india,[...dataByUniverse.india.instruments,...fetchedInsts],'Index',initialChecked),
      }));
      setRefreshFeedback({
        kind: 'success',
        text: `${data.catalogCount} ${groupLabel} · ${selection.ready.length} with confirmed ${timeframe} RRG · ${initialChecked.length} plotted · ${data.mappedStocks}/${data.totalStocks} stocks mapped.`,
      });
    } catch (err) {
      if(!request.isCurrent())return;
      setRefreshFeedback({
        kind: 'error',
        text: err instanceof Error ? err.message : 'Failed to load sub-industries',
      });
    }
  };

  const loadedNseHierarchy=useRef<'sector'|'industry'|'basic'|null>(null);
  const confirmedNseHierarchy=useRef<'sector'|'industry'|'basic'|null>(null);
  useEffect(()=>{
    if(activeModule==='india'&&(!confirmedNseHierarchy.current||confirmedNseHierarchy.current!==loadedNseHierarchy.current)){
      void handleLoadSubIndustriesIndex(loadedNseHierarchy.current??'sector');
    }
    const refresh=()=>{if(activeModule==='india'&&loadedNseHierarchy.current)void handleLoadSubIndustriesIndex(loadedNseHierarchy.current);};
    window.addEventListener('rrg-refresh-complete',refresh);
    return()=>window.removeEventListener('rrg-refresh-complete',refresh);
  },[activeModule,timeframe]);

  const handleMarketUpdated = (payloads: Parameters<typeof applyRefreshedPayloads>[0]) => {
    applyRefreshedPayloads(payloads);
    setDataByUniverse(prev => ({india: payloads.india ?? prev.india, world: payloads.world ?? prev.world}));
  };

  const handleDownloadSnapshot = () => {
    const svgEl = svgRef.current;
    if (!svgEl) return;

    const serializer = new XMLSerializer();
    const svgString = serializer.serializeToString(svgEl);
    const svgBlob = new Blob([svgString], {
      type: 'image/svg+xml;charset=utf-8',
    });
    const url = URL.createObjectURL(svgBlob);

    const img = new Image();
    img.onload = () => {
      const canvas = document.createElement('canvas');
      canvas.width = 1720;
      canvas.height = 1120;
      const ctx = canvas.getContext('2d');
      if (ctx) {
        ctx.fillStyle = '#ffffff';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
        const pngUrl = canvas.toDataURL('image/png');
        const link = document.createElement('a');
        link.href = pngUrl;
        link.download = `rrg-snapshot-${timeframe}.png`;
        link.click();
      }
      URL.revokeObjectURL(url);
    };
    img.src = url;
  };

  const unitLabel = timeframe === 'weekly' ? 'weeks' : 'months';

  const windowLeftPct = Math.max(
    0,
    ((effectiveWindowEndIndex - tailLength) / maxWindowIndex) * 100,
  );
  const windowWidthPct = Math.max(
    4,
    ((tailLength + 1) / (maxWindowIndex + 1)) * 100,
  );

  return (
    <div className={`rrg-page ${activeModule === 'market-overview' ? 'overview-screen' : activeModule === 'ath-breakout' ? 'ath-screen' : (activeModule === 'stage2' || activeModule === 'saved-stocks') ? 'stage-screen' : ''}`}>
      <header className="rrg-topbar">
        <label className="mobile-module-nav">Workspace<select aria-label="Open workspace" value={activeModule} onChange={e=>handleOpenModule(e.target.value as TerminalModule)}>{modules.map(m=><option key={m.id} value={m.id}>{m.label}</option>)}</select></label>
        <nav className="rrg-page-nav" aria-label="Terminal Modules">
          <button type="button" className={`page-nav-btn ${activeModule === 'market-overview' ? 'active' : ''}`}
            onClick={() => handleOpenModule('market-overview')}>Market Overview</button>
          <span className="nav-group-divider" aria-hidden="true" />
          <button
            type="button"
            className={`page-nav-btn ${activeModule === 'macro-flows' ? 'active' : ''}`}
            onClick={() => handleOpenModule('macro-flows')}
          >
            <span>Macro &amp; Flows</span>
          </button>
          <span className="nav-group-divider" aria-hidden="true" />
          <button
            type="button"
            className={`page-nav-btn ${activeModule === 'india' ? 'active' : ''}`}
            onClick={() => {
              setIsAnimating(false);
              setZoneFilter('All');
              setRefreshFeedback(null);
              setUniverse('india');
              setActiveModule('india');
            }}
          >
            <span aria-hidden="true">🇮🇳</span>
            <span>India RRG</span>
          </button>
          <button
            type="button"
            className={`page-nav-btn ${activeModule === 'world' ? 'active' : ''}`}
            onClick={() => {
              setIsAnimating(false);
              setZoneFilter('All');
              setRefreshFeedback(null);
              setUniverse('world');
              setActiveModule('world');
            }}
          >
            <span aria-hidden="true">🌐</span>
            <span>World RRG</span>
          </button>
          <span className="nav-group-divider" aria-hidden="true" />
          <button type="button" className={`page-nav-btn ${activeModule === 'top-down' ? 'active' : ''}`} onClick={() => handleOpenModule('top-down')}>Top-Down Opportunities</button>
          <button type="button" className={`page-nav-btn ${activeModule === 'ers' ? 'active' : ''}`} onClick={() => handleOpenModule('ers')}>Emerging Leaders</button>
          <button type="button" className={`page-nav-btn ${activeModule === 'vlrt' ? 'active' : ''}`} onClick={() => handleOpenModule('vlrt')}>VLRT Strategy</button>
          <button type="button" className={`page-nav-btn ${activeModule === 'bandhan' ? 'active' : ''}`} onClick={() => handleOpenModule('bandhan')}>Bandhan GARP</button>
          <button
            type="button"
            className={`page-nav-btn ${activeModule === 'stage2' ? 'active' : ''}`}
            onClick={() => handleOpenModule('stage2')}
          >
            <span>Stage 2</span>
          </button>
          <button
            type="button"
            className={`page-nav-btn ${activeModule === 'ath-breakout' ? 'active' : ''}`}
            onClick={() => handleOpenModule('ath-breakout')}
          >
            <span>ATH Breakout</span>
          </button>
          <span className="nav-group-divider" aria-hidden="true" />
          <button type="button" className={`page-nav-btn ${activeModule === 'dvmg' ? 'active' : ''}`} onClick={() => handleOpenModule('dvmg')}>DVMG Research</button>
          <button type="button" className={`page-nav-btn ${activeModule === 'saved-stocks' ? 'active' : ''}`} onClick={()=>handleOpenModule('saved-stocks')}>Saved Stocks{savedStocks.payload.totalStocks ? ` (${savedStocks.payload.totalStocks})` : ''}</button>
          <span className="nav-group-divider" aria-hidden="true" />
          <button type="button" className={`page-nav-btn ${activeModule === 'data-health' ? 'active' : ''}`} onClick={() => handleOpenModule('data-health')}>Data Health</button>
        </nav>
        <div className="topbar-actions-group">
          <div className="topbar-meta">
            <span>RRG observations through {formatDisplayDate(bootstrap.asOfDate)}</span>
          </div>
          <button
            type="button"
            className="cmd-trigger-btn"
            onClick={() => setCmdOpen(true)}
            title="Open Command Palette (⌘K / Ctrl+K)"
          >
            <Search size={13} />
            <span>Search</span>
            <kbd className="cmd-kbd">⌘K</kbd>
          </button>
          <button
            type="button"
            className="theme-toggle-btn"
            onClick={() => setTheme((t) => (t === 'light' ? 'dark' : 'light'))}
            aria-label={`Switch to ${theme === 'light' ? 'dark' : 'light'} theme`}
          >
            {theme === 'light' ? <Moon size={13} /> : <Sun size={13} />}
            <span>{theme === 'light' ? 'Dark' : 'Light'}</span>
          </button>
        </div>
      </header>

      <CommandPalette
        open={cmdOpen}
        onClose={() => setCmdOpen(false)}
        onOpenModule={handleOpenModule}
        indiaInstruments={dataByUniverse.india.instruments}
        onFocusIndiaInstrument={handleAddInstrument}
        onDrillSubIndustry={handleDrillSectorStocks}
      />



      <ErrorBoundary key={activeModule} onReset={()=>handleOpenModule('india')}><Suspense fallback={<div className="terminal-page"><div className="module-skeleton">Loading intelligence module…</div></div>}>
      {activeModule === 'market-overview' && <MarketOverview onOpenIndiaRrg={() => handleOpenModule('india')} />}
      {(activeModule === 'stage2' || activeModule === 'saved-stocks') && <Stage2View savedOnly={activeModule === 'saved-stocks'} onOpenResults={()=>handleOpenModule('stage2')} onOpenSaved={()=>handleOpenModule('saved-stocks')} />}
      {activeModule === 'ath-breakout' && <AthBreakoutView />}
      {activeModule === 'dvmg' && <DvmgView />}
      {activeModule === 'top-down' && <TopDownView />}
      {activeModule === 'ers' && <EmergingLeadersView />}
      {activeModule === 'vlrt' && <VlrtStrategyView />}
      {activeModule === 'bandhan' && <BandhanStrategyView />}
      {activeModule === 'data-health' && <DataHealthView onMarketUpdated={handleMarketUpdated} />}
      {activeModule === 'macro-flows' && (
        <MacroFlowsDashboard onJumpToIndiaSector={handleJumpToIndiaSector} />
      )}
      </Suspense></ErrorBoundary>
      {activeModule==='india'&&activeTab==='Stock'&&nseMembership&&<NseMembers {...nseMembership}/>}
      {(activeModule === 'india' || activeModule === 'world') && refreshFeedback && (
        <div className="global-refresh-banner-wrap"><div className={`refresh-banner ${refreshFeedback.kind}`} role="status"><span>{refreshFeedback.text}</span><button type="button" className="refresh-banner-close" aria-label="Dismiss refresh status" onClick={() => setRefreshFeedback(null)}><X size={13}/></button></div></div>
      )}
      {(activeModule === 'india' || activeModule === 'world') && (
      <div className="rrg-layout">
        {/* Left Main Card */}
      <main className={`rrg-main-card ${isFullscreen ? 'rrg-fullscreen' : ''}`}>
          {/* Header Row */}
          <div className="rrg-header-row">
            <div className="rrg-title-group">
              <h1 className="rrg-title">Relative Strength Rotation</h1>
              <div className="info-wrap">
                <button
                  type="button"
                  className="info-btn"
                  aria-label="About RRG-style methodology"
                  onClick={() => setShowInfo((v) => !v)}
                >
                  <Info size={16} />
                </button>
                {showInfo && (
                  <div className="info-popover" role="tooltip">
                    RRG-style chart plotting 10/30 SMA relative-strength ratio
                    (RS-Ratio) against 9-period ratio momentum (RS-Momentum),
                    centered at 100 across Leading, Weakening, Lagging, and
                    Improving quadrants.
                    {universe === 'world' && (
                      <>
                        {' '}
                        Global comparisons default to USD-normalized series (toggle
                        Local for domestic returns). PR = Price Return, TR = Total
                        Return, FUT = Futures Roll. Relative performance reflects
                        return rotation, not actual net fund flows.
                      </>
                    )}
                  </div>
                )}
              </div>
            </div>

            <div className="timeframe-group">
              {universe === 'world' && (
                <div
                  className="currency-toggle"
                  role="group"
                  aria-label="World RRG currency basis"
                >
                  <button
                    type="button"
                    className={`currency-btn ${currencyMode === 'usd' ? 'active' : ''}`}
                    onClick={() => setCurrencyMode('usd')}
                  >
                    USD
                  </button>
                  <button
                    type="button"
                    className={`currency-btn ${currencyMode === 'local' ? 'active' : ''}`}
                    onClick={() => setCurrencyMode('local')}
                  >
                    Local
                  </button>
                </div>
              )}
              <label htmlFor="candle-timeframe" className="control-label-inline">
                Candle timeframe
              </label>
              <div className="select-wrap">
                <select
                  id="candle-timeframe"
                  className="sharp-select"
                  value={timeframe}
                  onChange={(e) => setTimeframe(e.target.value as Timeframe)}
                >
                  <option value="weekly">Weekly candle</option>
                  <option value="monthly">Monthly candle</option>
                </select>
              </div>
            </div>
          </div>

          {/* Controls Row 1: Benchmark, Tail length, Include partial candles */}
          <div className="controls-row-1">
            <div className="control-block benchmark-block">
              <label htmlFor="benchmark-select" className="control-label">
                Benchmark:
              </label>
              <div className="select-wrap full-w">
                <select
                  id="benchmark-select"
                  className="sharp-select full-w"
                  value={benchmarkId}
                  disabled={visibleBenchmarks.length<=1}
                  title="Only benchmarks with computed coordinates for every selected item are available"
                  onChange={(e) => setBenchmarkId(e.target.value)}
                >
                  {!visibleBenchmarks.length&&<option value={benchmarkId}>No common calculated benchmark</option>}
                  {visibleBenchmarks.map((b) => (
                    <option key={b.id} value={b.id}>
                      {b.name}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="control-block tail-block">
              <label htmlFor="tail-slider" className="control-label">
                Tail length: <strong>{tailLength} {unitLabel}</strong>
              </label>
              <input
                id="tail-slider"
                type="range"
                min={0}
                max={30}
                disabled={isAnimating}
                value={tailLength}
                onChange={(e) => setTailLength(Number(e.target.value))}
                className="tail-range"
                style={{
                  background: `linear-gradient(to right, #1677ff ${(tailLength / 30) * 100}%, #e5e7eb ${(tailLength / 30) * 100}%)`,
                }}
              />
            </div>

            <div className="partial-block">
              <span className="partial-label">Include partial candles</span>
              <button
                type="button"
                role="switch"
                aria-checked={includePartial}
                aria-label="Include partial candles"
                disabled={isAnimating}
                className={`toggle-switch ${includePartial ? 'on' : ''}`}
                onClick={() => setIncludePartial((v) => !v)}
              >
                <span className="toggle-thumb" />
              </button>
            </div>
          </div>

          {/* Controls Row 2: Historic Window Slider + Animate / Download / Zone */}
          <div className="controls-row-2">
            <div className="historic-block">
              <div className="historic-label">
                Showing data for <strong>{tailLength + 1} {unitLabel}</strong> ending{' '}
                <strong>{currentEndDate}</strong>
                {zoneFilteredInstruments.some(
                  (inst) =>
                    resolveSeriesWindow(
                      inst.series[timeframe],
                      effectiveWindowEndIndex,
                      tailLength,
                      currentEndDate,
                    ).endPoint?.isPartial,
                ) && (
                  <span className="basis-pill">Partial thru {formatDisplayDate(bootstrap.asOfDate)}</span>
                )}
              </div>
              <div className="historic-slider-track">
                <div
                  className="historic-window-fill"
                  style={{
                    left: `${Math.min(windowLeftPct, 100 - windowWidthPct)}%`,
                    width: `${Math.min(windowWidthPct, 100)}%`,
                  }}
                />
                <input
                  type="range"
                  aria-label="Historic data window"
                  min={Math.min(Math.max(1, tailLength), maxWindowIndex)}
                  max={maxWindowIndex}
                  value={effectiveWindowEndIndex}
                  onChange={(e) => {
                    setIsAnimating(false);
                    setWindowEndIndex(Number(e.target.value));
                  }}
                  className="historic-range-input"
                />
              </div>
            </div>

            <div className="action-buttons">
              <div className="playback-controls-group">
                <button
                  type="button"
                  className="playback-step-btn"
                  title="Step backward 1 period"
                  aria-label="Step backward"
                  onClick={() => {
                    setIsAnimating(false);
                    setWindowEndIndex((prev) => stepWindowEndIndex(prev,maxWindowIndex,tailLength,-1));
                  }}
                >
                  <ChevronLeft size={13} />
                </button>
                <button
                  type="button"
                  className="animate-btn"
                  onClick={handleAnimateClick}
                >
                  <span>{isAnimating ? 'Pause' : 'Play'}</span>
                  {isAnimating ? <X size={14} /> : <Wand2 size={14} />}
                </button>
                <button
                  type="button"
                  className="playback-step-btn"
                  title="Step forward 1 period"
                  aria-label="Step forward"
                  onClick={() => {
                    setIsAnimating(false);
                    setWindowEndIndex((prev) => stepWindowEndIndex(prev,maxWindowIndex,tailLength,1));
                  }}
                >
                  <ChevronRight size={13} />
                </button>
                <button
                  type="button"
                  className="playback-speed-btn"
                  title="Cycle playback speed"
                  onClick={() => setPlaybackSpeed((s) => (s === 1 ? 2 : s === 2 ? 0.5 : 1))}
                >
                  {playbackSpeed}×
                </button>
              </div>

              <button
                type="button"
                className="icon-action-btn"
                title={isFullscreen ? 'Exit Fullscreen (Esc)' : 'Fullscreen RRG'}
                aria-label={isFullscreen ? 'Exit Fullscreen' : 'Fullscreen RRG'}
                onClick={() => setIsFullscreen((v) => !v)}
              >
                {isFullscreen ? <Minimize2 size={16} /> : <Maximize2 size={16} />}
              </button>

              <button
                type="button"
                className="icon-action-btn"
                title="Download Snapshot"
                aria-label="Download Snapshot"
                onClick={handleDownloadSnapshot}
              >
                <Download size={16} />
              </button>

              <button
                type="button"
                className="icon-action-btn"
                title="Export CSV"
                aria-label="Export CSV"
                onClick={() =>
                  exportRrgTableCsv(
                    `rrg-${universe}-${timeframe}-${currentEndDate}.csv`,
                    zoneFilteredInstruments,
                    benchmarkId,
                    timeframe,
                    tailLength,
                    effectiveWindowEndIndex,
                    universe === 'world' ? currencyMode : 'local',
                    universe === 'world',
                    currentEndDate,
                  )
                }
              >
                <FileSpreadsheet size={16} />
              </button>
            </div>
          </div>

          {/* Display Mode Filter Pills */}
          <div className="mode-pills-row">
            <div className="mode-pills" role="group" aria-label="RRG display modes">
              {(['All', 'Leading', 'Improving', 'Weakening', 'Lagging'] as const).map((mode) => (
                <button
                  key={mode}
                  type="button"
                  className={`mode-pill ${displayMode === mode ? 'active' : ''}`}
                  onClick={() => setDisplayMode(mode)}
                >
                  {mode === 'All' ? `All (${availableSelectedInstruments.length})` : mode}
                </button>
              ))}
            </div>
            <span style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>
              Hover trail to isolate · Click point to inspect
            </span>
          </div>

          {/* RRG Chart */}
          <RrgChart
            instruments={zoneFilteredInstruments}
            visibleIds={visibleIds}
            timeframe={timeframe}
            windowEndIndex={effectiveWindowEndIndex}
            tailLength={tailLength}
            svgRef={svgRef}
            selectedId={inspectedId}
            convictionRings={[2, 5, 8]}
            onSelectInstrument={(id) => setInspectedId((cur) => (cur === id ? null : id))}
          />

          {/* Interactive Legend */}
          {(() => {
            const collapseLegend = zoneFilteredInstruments.length > 24 && !showAllLegend;
            const legendItems = collapseLegend
              ? zoneFilteredInstruments.filter((inst) => checkedIds.has(inst.id))
              : zoneFilteredInstruments;
            return (
              <div className="rrg-legend" aria-label="Series legend">
                {legendItems.map((inst) => {
                  const isVisible = checkedIds.has(inst.id);
                  return (
                    <button
                      key={inst.id}
                      type="button"
                      className={`legend-item ${isVisible ? '' : 'hidden'}`}
                      onClick={() => handleToggleOne(inst.id)}
                    >
                      <span className="legend-swatch" aria-hidden="true">
                        <span
                          className="legend-line"
                          style={{ backgroundColor: isVisible ? inst.color : '#cbd5e1' }}
                        />
                        <span
                          className="legend-dot"
                          style={{ backgroundColor: isVisible ? inst.color : '#cbd5e1' }}
                        />
                      </span>
                      <span className="legend-code">{inst.shortCode}</span>
                    </button>
                  );
                })}
                {zoneFilteredInstruments.length > 24 && (
                  <button
                    type="button"
                    className="watchlist-chip"
                    onClick={() => setShowAllLegend((v) => !v)}
                  >
                    {showAllLegend
                      ? 'Show plotted only'
                      : `+ Show all ${zoneFilteredInstruments.length} in legend`}
                  </button>
                )}
              </div>
            );
          })()}

          {/* Data Table */}
          <RrgTable
            instruments={zoneFilteredInstruments}
            checkedIds={checkedIds}
            onToggleOne={handleToggleOne}
            onToggleAll={handleToggleAll}
            timeframe={timeframe}
            windowEndIndex={effectiveWindowEndIndex}
            tailLength={tailLength}
            benchmark={activeBenchmark}
            universe={universe}
            currencyMode={universe === 'world' ? currencyMode : 'local'}
          />
        </main>

        {/* Right Sidebar */}
        <div className="rrg-sidebar-col">
          {inspectedId && (() => {
            const inst = activeInstruments.find((i) => i.id === inspectedId);
            if (!inst) return null;
            return (
              <SectorInspectorCard
                instrument={inst}
                timeframe={timeframe}
                windowEndIndex={effectiveWindowEndIndex}
                refEndDate={currentEndDate}
                onClose={() => setInspectedId(null)}
                onDrillStocks={universe === 'india' ? handleDrillSectorStocks : undefined}
              />
            );
          })()}
          <RrgSidebar
          universe={universe}
          activeTab={activeTab}
          onTabChange={setActiveTab}
          allInstruments={activeInstruments}
          selectedInstruments={selectedInstruments}
          timeframe={timeframe}
          windowEndIndex={effectiveWindowEndIndex}
          onAddInstrument={handleAddInstrument}
          onAddInstruments={handleAddInstruments}
          onReplaceSelection={handleReplaceSelection}
          onRemoveInstrument={handleRemoveInstrument}
          onAddWatchlist={handleAddWatchlist}
          customWatchlists={customWatchlistsByUniverse[universe]}
          onSaveCustomWatchlist={saveWatchlist}
          onDeleteCustomWatchlist={deleteWatchlist}
          onDrillSectorStocks={universe === 'india' ? handleDrillSectorStocks : undefined}
          onLoadSubIndustriesIndex={universe === 'india' ? handleLoadSubIndustriesIndex : undefined}
        />
        </div>
      </div>
      )}
      {activeModule === 'india' && (
        <details className="rotation-intel-outer optional-rotation"><summary>Published-index rotation &amp; institutional flows</summary>
          <SectorRotationIntel
            instruments={dataByUniverse.india.instruments}
            onFocusInstrument={handleAddInstrument}
            onDrillSectorStocks={handleDrillSectorStocks}
            onOpenMarketOverview={() => handleOpenModule('market-overview')}
            onOpenMacroFlows={() => handleOpenModule('macro-flows')}
          />
        </details>
      )}
    </div>
  );
}

export default App;
