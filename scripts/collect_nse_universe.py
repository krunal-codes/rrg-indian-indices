"""Loopback UI for saving publicly displayed NSE company classifications."""
from http.server import BaseHTTPRequestHandler,HTTPServer
from pathlib import Path
from urllib.parse import parse_qs
import html
import json
import re
from nse_universe import ROOT,UNIVERSE,SOURCES

DIRECTORY=SOURCES/'quotes'


def pending_queue():
    existing=json.loads((ROOT/'data/india-rrg/classification/nse-current-2026-12-14.json').read_text())
    known={row['exchangeSymbol']:row for row in existing['stocks']}
    result=[]
    for stock in json.loads(UNIVERSE.read_text())['stocks']:
        symbol=stock['Symbol']
        if (DIRECTORY/f'{symbol}.json').exists():continue
        if symbol in known and stock['ISIN Code']==known[symbol]['isin']:continue
        if not stock['series']:continue
        result.append({'symbol':symbol,'series':stock['series'],'segment':stock['segment']})
    return result


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        queue=pending_queue()
        content=('<h1>NSE stock-universe classification import</h1><p id="status">Pending: '+str(len(queue))+
                 '</p><pre id="queue">'+html.escape(json.dumps(queue))+'</pre><form method="POST">'
                 '<label>Observed records<textarea name="records"></textarea></label><button>Save records</button></form>').encode()
        self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers();self.wfile.write(content)

    def do_POST(self):
        try:
            size=int(self.headers['Content-Length'])
            if size>2_000_000:raise ValueError('Import too large')
            rows=json.loads(parse_qs(self.rfile.read(size).decode())['records'][0])
            metadata={row['Symbol']:row for row in json.loads(UNIVERSE.read_text())['stocks']}
            for row in rows:
                symbol=row['requestedSymbol']
                if symbol not in metadata:raise ValueError('Unknown NSE identity')
                if set(row)-{'requestedSymbol','symbol','isin','name','macro','sector','industry','basicIndustry','exchangeUpdatedAt','tradingSeries','error'}:raise ValueError('Unexpected fields')
                if not row.get('error'):
                    if not re.fullmatch(r'IN[A-Z0-9]{10}',row.get('isin','')):raise ValueError('Invalid NSE ISIN')
                    if metadata[symbol]['ISIN Code'] and metadata[symbol]['ISIN Code']!=row.get('isin'):raise ValueError('NSE ISIN mismatch '+symbol)
                    if not metadata[symbol]['ISIN Code'] and row.get('symbol')!=symbol:raise ValueError('Unknown changed identity')
                target=DIRECTORY/f'{symbol}.json'
                if target.exists() and json.loads(target.read_text())!=row:raise ValueError('Existing observation differs')
            DIRECTORY.mkdir(parents=True,exist_ok=True)
            for row in rows:(DIRECTORY/f"{row['requestedSymbol']}.json").write_text(json.dumps(row,indent=2)+'\n')
        except (ValueError,KeyError,TypeError) as exc:
            self.send_error(400,str(exc));return
        self.send_response(303);self.send_header('Location','/');self.end_headers()


if __name__=='__main__':HTTPServer(('127.0.0.1',8812),Handler).serve_forever()
