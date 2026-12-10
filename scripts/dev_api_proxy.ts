import type { ProxyOptions } from 'vite';

export function dynamicApiProxy(resolveTarget: () => string): ProxyOptions {
  return {
    target: resolveTarget(), timeout: 0, proxyTimeout: 0,
    configure(proxy, liveOptions) {
      // Vite copies options for its middleware after configure(). Mutate this
      // original object, which http-proxy actually retains, on each request.
      liveOptions.bypass = () => { liveOptions.target = resolveTarget(); };
      proxy.on('error', (_error, _req, res) => {
        if ('writeHead' in res && !res.headersSent && !res.writableEnded) {
          res.writeHead(503, {'Content-Type':'application/json; charset=utf-8'});
          res.end(JSON.stringify({ok:false,error:'The local data service is unavailable. Open the RRG desktop shortcut to start it, then reload this page.'}));
        }
      });
    },
  };
}
