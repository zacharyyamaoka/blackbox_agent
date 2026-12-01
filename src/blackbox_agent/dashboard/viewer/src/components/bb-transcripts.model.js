/* bb-transcripts' pure parts, tested without a DOM (tests/transcripts.test.mjs). */

const day = (ts) => (typeof ts === 'string' && /^\d{4}-\d{2}-\d{2}/.test(ts) ? ts.slice(0, 10) : null);

/** The prior context in one line, from the rows alone: how many chats, over which days, and the first one's ask.
    WHY (Zach, 2026-11-29): "its not clear to me the prior context" on opening a track. Nothing here is written by a
    model; each part is a row's own field (vt serve's summary is his first message in the chat's export). */
export function priorContext(rows) {
  if (!rows.length) return '';
  const days = rows.flatMap((row) => [day(row.started), day(row.last)]).filter(Boolean).sort();
  const span = days.length ? (days[0] === days.at(-1) ? ` on ${days[0]}` : ` from ${days[0]} to ${days.at(-1)}`) : '';
  const readable = rows.filter((row) => row.parts?.length).length;
  const first = rows.find((row) => row.summary);
  const opened = first ? ` It began with “${first.summary}” (${first.title}).` : '';
  return `Prior context: ${rows.length} earlier chat${rows.length === 1 ? '' : 's'}${span}, ${readable} readable here.${opened}`;
}
