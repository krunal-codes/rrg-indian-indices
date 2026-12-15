import {useRef,useState} from 'react';
import {buildStockAnalysisPrompt,type StockAnalysisContext} from '../data/stockAnalysisPrompt';
export function StockAnalysisButton({context}:{context:StockAnalysisContext}){
  const dialog=useRef<HTMLDialogElement>(null);
  const [prompt,setPrompt]=useState('');
  const [message,setMessage]=useState('');
  const open=()=>{setPrompt(buildStockAnalysisPrompt(context));setMessage('');dialog.current?.showModal();};
  const copy=async()=>{
    try{await navigator.clipboard.writeText(prompt);setMessage('Prompt copied. Open ChatGPT, paste it and send.');}
    catch{setMessage('Clipboard unavailable. Select and copy the prompt below, then paste it in ChatGPT.');}
  };
  return <>
    <button type="button" className="stock-analysis-button" onClick={open} aria-label={`Analyze ${context.stock.symbol} with ChatGPT`}>Analyze with ChatGPT</button>
    <dialog ref={dialog} className="stock-analysis-dialog" aria-labelledby={`analysis-title-${context.stock.symbol}`}>
      <header><h2 id={`analysis-title-${context.stock.symbol}`}>Analyze {context.stock.symbol}</h2><button type="button" className="watchlist-chip" onClick={()=>dialog.current?.close()} aria-label="Close stock analysis">Close</button></header>
      <p>Use your ChatGPT account and connected Screener.in MCP. The prompt includes this stock’s Stage, sector/stock rotation, source dates and available scores, and asks for a short review of fundamentals, valuation and red flags.</p>
      <div className="stock-analysis-actions"><button type="button" className="watchlist-chip" onClick={()=>void copy()}>1. Copy prompt</button><a className="watchlist-chip" href="https://chatgpt.com/" target="_blank" rel="noopener noreferrer">2. Open ChatGPT ↗</a></div>
      <p className="terminal-subtitle">Paste the prompt in ChatGPT and send it. The dashboard prepares the request; ChatGPT performs the review using your connected tools.</p>
      {message&&<p role="status">{message}</p>}
      <details><summary>Review or edit the prepared prompt</summary><textarea aria-label="Stock analysis prompt" value={prompt} onChange={event=>setPrompt(event.target.value)} spellCheck={false}/></details>
    </dialog>
  </>;
}
