/* Analysis previews use the same committed report URL as the full page so relative media resolves. */
import { mediaUrl } from './notes.js';
import { routeOf } from './route.js';
import { adoptCss } from './tokens.js';

export function reportUrl(row, site) {
  if (typeof row._report !== 'string' || !/^(site|analysis|reports|proposals)\//.test(row._report)) return null;
  // Encode filename punctuation before using the same box-path mapping as Markdown media.
  const path = row._report.split('/').map(encodeURIComponent).join('/');
  return mediaUrl('/' + path, { site }).url;
}

export function analysisPageUrl(row, dashboard) {
  const url = new URL(dashboard);
  url.hash = routeOf('analysis', { entry: row.id });
  return url.href;
}

export function analysisPages(renderNote, { stateUrl, dashboard, analysis, references }) {
  const site = stateUrl ? new URL('../', stateUrl).href : null;
  const entries = new Map((analysis || []).map((row) => [row.id, row]));
  return (host, details) => {
    const source = details.row;
    const row = references ? entries.get(source._analysis) : source;
    if (!row) return renderNote(host, details);
    const rich = reportUrl(row, site);
    const bar = document.createElement('div');
    bar.className = 'bb-analysis-bar';
    const open = document.createElement('a');
    open.href = rich || analysisPageUrl(row, dashboard);
    open.target = '_blank';
    open.rel = 'noopener';
    open.textContent = 'Open full page ↗';
    bar.append(open);
    const panel = document.createElement('div');
    host.append(bar, panel);

    let note;
    let iframe;
    if (rich) {
      iframe = document.createElement('iframe');
      iframe.className = 'bb-analysis-frame';
      iframe.title = row.title || 'Report';
      // WHY isolate report scripts from the dashboard while allowing interactive charts and relative media.
      iframe.setAttribute('sandbox', 'allow-scripts allow-popups allow-popups-to-escape-sandbox');
      iframe.src = rich;
      host.append(iframe);
      panel.hidden = true;
      if (typeof row._note === 'string') {
        const toggle = document.createElement('button');
        toggle.type = 'button';
        toggle.className = 'dv-btn';
        toggle.textContent = 'Show Markdown';
        toggle.addEventListener('click', () => {
          iframe.hidden = !iframe.hidden;
          panel.hidden = !iframe.hidden;
          toggle.textContent = iframe.hidden ? 'Show report' : 'Show Markdown';
          if (iframe.hidden && !note) note = renderNote(panel, { ...details, row });
        });
        bar.prepend(toggle);
      }
    } else {
      note = renderNote(panel, { ...details, row });
    }
    return { update() {}, destroy() { note?.destroy(); } };
  };
}

adoptCss('bb-analysis', `
.bb-analysis-bar { display: flex; align-items: center; justify-content: flex-end; gap: 12px; margin: 0 0 12px; font-size: 13px; }
.bb-analysis-bar a { color: var(--bb-accent); }
.bb-analysis-frame { width: 100%; height: max(420px, 70vh); border: 1px solid var(--bb-border); border-radius: var(--bb-radius); box-sizing: border-box; }
/* WHY (Zach, 2026-11-29, "read these files full screen"): under data-ui's full page (⤢) the report fills the screen and a
   Markdown note keeps a readable column, centred */
data-views.dv-page-full .bb-analysis-frame { height: calc(100vh - 180px); }
data-views.dv-page-full [data-page-host] > div:not(.bb-analysis-bar) { max-width: 860px; margin-inline: auto; }
`);
