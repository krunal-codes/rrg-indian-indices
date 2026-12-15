export type OpportunityMode = 'sector'|'industry'|'sub-industry';
export type Priority = 'P1'|'P2'|'P3'|'P4';
export interface SectorPeriod {quadrant:string|null; previous?:string; duration?:number; durationLowerBound?:boolean; heading?:string; asOf?:string; reason?:string;rsRatio?:number;rsMomentum?:number;dashboardPrQuadrant?:string|null;dashboardPrRatio?:number;dashboardPrMomentum?:number;dashboardFormulaMatch?:boolean}
export interface OpportunitySector {id:string; name:string; index:string; priority:Priority|null; monthly:SectorPeriod; weekly:SectorPeriod;membershipStatus?:'official'|'industry'|'basket'|'unavailable';membershipBasis?:string;membershipSource?:string;membershipAsOf?:string;membershipRetrievedOn?:string;fullIndexMembers?:number|null;membersOutsideUniverse?:number;basketHistoryStart?:string|null;basketAsOf?:string|null;basketCoverage?:number|null;basketObservedReturns?:number;basketActiveMembers?:number;basketReason?:string|null}
export interface OpportunityPoint {date:string; close:number|null; sma30:number|null; sma200:number|null; mrs:number|null; volume:number|null}
export interface OpportunityStock {
 classification?:{macro?:string;sector?:string;nseIndustry?:string;industry?:string;basicIndustryCode?:string;sourceUrl?:string;classificationProvider?:string;classificationBasis?:string}|null;
 symbol:string;name:string;aliases?:string[];sector:string;sectorIds?:string[];industry?:string;industryIds?:string[];subIndustry?:string;subIndustryIds?:string[];universe:string;stage:string;reason:string;mappingIssue?:string;
 marketCapCr:number|null;marketCapAsOf:string|null;marketCapSource:string|null;
 price?:number;asOf?:string;sourceAsOf?:string;sma30?:number;slope?:number;slopeLabel?:string;sma200?:number|null;
 dist200?:number|null;dist30?:number|null;distHigh?:number|null;historyHigh?:number;highLabel?:string;
 resistance?:number|null;support?:number|null;baseStart?:string|null;baseEnd?:string|null;baseWeeks?:number|null;
 distance?:number|null;breakoutDate?:string|null;breakoutAge?:number|null;breakoutVolume?:number|null;
 relativeVolume?:number|null;volumeDirection?:string;mrs?:number|null;mrs4?:number|null;mrsChange?:number|null;
 mrsState?:string;zeroCross?:string|null;missing?:string[];chart:OpportunityPoint[];
}
export interface NseDataFlow {status:'matched';checkedAt:string;fingerprint:string;benchmark:string;totalStocks:number;mappedStocks:number;unmappedStocks:number;priceCoveredStocks:number;stocksWithoutPrices:string[];mappingSources:Record<string,number>;confirmedChecks:number;levels:{level:string;catalog:number;represented:number;mappedStocks:number;weeklyReady:number;monthlyReady:number;priorityGroups:number;noMembers:string[];awaitingHistory:{name:string;reason:string}[]}[]}
export interface TopDownPayload {dataFlow?:NseDataFlow;version:string;generatedAt:string;asOf:string;fingerprint:string;benchmark:string;sectorBasis:string;priceBasis:string;config:Record<string,number|string|null>;sectors:OpportunitySector[];industries?:OpportunitySector[];subIndustries?:OpportunitySector[];subIndustryCoverage?:{totalGroups:number;eligibleGroups:number;excludedSingleStockGroups:number;groupsWithBothPeriods:number;minimumMembers:number;minimumReturnCoverage:number;universe:string;mappedStocks?:number;totalStocks?:number;unmappedStocks?:number;classificationAsOf?:string;classificationSource?:string;classificationLevel?:string;groupsWithoutCurrentStocks?:number};stocks:OpportunityStock[];limitations:string[]}
