import React, { useEffect, useRef, useState } from 'react';

const WIDGET_SCRIPT_SRC = 'https://cdn-static.trendlyne.com/static/js/webwidgets/tl-widgets.js';

function currentTheme(): 'light' | 'dark' {
  return document.documentElement.getAttribute('data-theme') === 'light' ? 'light' : 'dark';
}

export const TrendlyneWidget: React.FC<{ symbol: string }> = ({ symbol }) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const [theme, setTheme] = useState<'light' | 'dark'>(currentTheme);

  useEffect(() => {
    const observer = new MutationObserver(() => setTheme(currentTheme()));
    observer.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    const host = containerRef.current;
    if (!host) return;
    host.innerHTML = '';

    const quote = document.createElement('blockquote');
    quote.className = 'trendlyne-widgets';
    quote.setAttribute(
      'data-get-url',
      `https://trendlyne.com/web-widget/qvt-widget/Poppins/${encodeURIComponent(symbol)}/?posCol=00A25B&primaryCol=006AFF&negCol=EB3B00&neuCol=F7941E`,
    );
    quote.setAttribute('data-theme', theme);

    const script = document.createElement('script');
    script.async = true;
    script.charset = 'utf-8';
    script.src = WIDGET_SCRIPT_SRC;

    host.appendChild(quote);
    host.appendChild(script);

    return () => {
      host.innerHTML = '';
    };
  }, [symbol, theme]);

  return (
    <div className="s2-trendlyne-widget" ref={containerRef} aria-label={`${symbol} Trendlyne QVT widget`} />
  );
};
