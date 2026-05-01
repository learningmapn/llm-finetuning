import { useEffect, useMemo, useRef } from 'react';
import { marked } from 'marked';

// Cấu hình renderer cho dark theme + GFM (table, fenced code).
marked.setOptions({
  gfm: true,
  breaks: false,
  headerIds: true,
  mangle: false,
});

export default function Markdown({ content = '', className = '' }) {
  const html = useMemo(() => marked.parse(content || ''), [content]);
  const ref = useRef(null);

  // Sau khi mount: gắn target=_blank cho external link (nội bộ giữ nguyên).
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.querySelectorAll('a[href^="http"]').forEach((a) => {
      a.target = '_blank';
      a.rel = 'noopener noreferrer';
    });
  }, [html]);

  return (
    <div
      ref={ref}
      className={`markdown-body ${className}`}
      dangerouslySetInnerHTML={{ __html: html }}
    />
  );
}
