/** Step from the displayed end, including loaders that request the latest point. */
export function stepWindowEndIndex(index:number,max:number,tail:number,delta:number){
 const start=Math.min(Math.max(1,tail),max);
 return Math.min(max,Math.max(start,Math.min(index,max)+delta));
}
