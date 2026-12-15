"""Local review/import form for classification records read from NSE quote documents.

No provider requests. Keeps each observed exchange record separately and rejects
unknown identities; classification admission is performed against the taxonomy.
"""
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs
from pathlib import Path
import json
import html

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / 'data/top-down/classification/sources/official-2026-12-14/quotes'


class ImportHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        stocks = json.loads((ROOT/'src/data/topDown.json').read_text())['stocks']
        stocks.sort(key=lambda s: (s['stage'] not in ('Pre-Stage 2', 'Early Stage 2'), s['symbol']))
        queue = [s['symbol'] for s in stocks if not (DIRECTORY/f"{s['symbol']}.json").exists()]
        body = ('<html><body><h1>NSE classification import</h1><p id="status">Pending: '+str(len(queue))+
                '</p><pre id="queue">'+html.escape(json.dumps(queue))+
                '</pre><form method="POST"><label>Observed records<textarea name="records" id="records"></textarea></label>'
                '<button type="submit">Save observed records</button></form></body></html>').encode()
        self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.end_headers(); self.wfile.write(body)

    def do_POST(self):
        if int(self.headers.get('Content-Length','0')) > 2_000_000:
            self.send_error(413); return
        try:
            records=json.loads(parse_qs(self.rfile.read(int(self.headers['Content-Length'])).decode())['records'][0])
            known={s['symbol'] for s in json.loads((ROOT/'src/data/topDown.json').read_text())['stocks']}
            for row in records:
                if row['requestedSymbol'] not in known: raise ValueError('Unknown requested identity')
                if set(row)-{'requestedSymbol','symbol','isin','name','macro','sector','industry','basicIndustry','exchangeUpdatedAt','tradingSeries','error'}:
                    raise ValueError('Unexpected non-classification fields')
            DIRECTORY.mkdir(parents=True,exist_ok=True)
            for row in records:
                target=DIRECTORY/f"{row['requestedSymbol']}.json"
                if target.exists() and json.loads(target.read_text()) != row:
                    target=DIRECTORY/'rechecks'/f"{row['requestedSymbol']}.json"
                    target.parent.mkdir(parents=True,exist_ok=True)
                    if target.exists() and json.loads(target.read_text()) != row: raise ValueError('Existing recheck differs')
                target.write_text(json.dumps(row,indent=2)+'\n')
        except (KeyError,ValueError,TypeError) as error:
            self.send_error(400,str(error)); return
        self.send_response(303);self.send_header('Location','/');self.end_headers()


if __name__=='__main__':
    HTTPServer(('127.0.0.1',8812),ImportHandler).serve_forever()
