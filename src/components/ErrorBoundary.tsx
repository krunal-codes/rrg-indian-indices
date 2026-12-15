import {Component,type ReactNode} from 'react';
export class ErrorBoundary extends Component<{children:ReactNode;onReset?:()=>void},{failed:boolean}>{
 state={failed:false};
 static getDerivedStateFromError(){return {failed:true};}
 render(){return this.state.failed?<section className="app-recovery" role="alert"><h1>This screen couldn’t load</h1><p>Your saved data is preserved. Reload the app to try again.</p><div><button className="watchlist-chip" onClick={()=>window.location.reload()}>Reload app</button>{this.props.onReset&&<button className="watchlist-chip" onClick={this.props.onReset}>Open India RRG</button>}</div></section>:this.props.children;}
}
