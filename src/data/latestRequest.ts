/** One active navigation request. Late responses cannot overwrite newer selections. */
export class LatestRequest {
 private current:AbortController|null=null;
 begin(){this.cancel();const controller=new AbortController();this.current=controller;return {signal:controller.signal,isCurrent:()=>this.current===controller&&!controller.signal.aborted};}
 cancel(){this.current?.abort();this.current=null;}
}
