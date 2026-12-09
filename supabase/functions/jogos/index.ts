// Vila Evolução · jogos de CRB e CSA para o Estádio Rei Pelé (Trapichão).
// Chamada só pelo agendador do banco (cabeçalho x-cron-secret). Busca calendário e placar no ESPN e no TheSportsDB
// e grava na tabela public.matches, que o jogo lê. Fora de horário de jogo, sincroniza o calendário a cada 3 horas;
// perto e durante um jogo, atualiza o placar a cada chamada (de 2 em 2 minutos).
import { createClient } from 'npm:@supabase/supabase-js@2';

const admin = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!, { auth: { persistSession: false } });
const json = (b: unknown, s = 200) => new Response(JSON.stringify(b), { status: s, headers: { 'Content-Type': 'application/json' } });

const TEAMS = [
  { name: 'CRB', espn: 9970, tsdb: 135680, re: /\bcrb\b|regatas/i },
  { name: 'CSA', espn: 7531, tsdb: 136187, re: /\bcsa\b|sportivo alagoano/i },
];
const ESPN_LEAGUES = ['bra.1', 'bra.2', 'bra.3', 'bra.copa_do_brazil', 'bra.copa_do_nordeste', 'bra.camp.alagoano'];
type M = { id: string; team: string; home: string; away: string; home_score: number | null; away_score: number | null; kickoff: string; league: string | null; venue: string | null; state: string; detail: string | null; src: string };

const norm = (s: string) => (s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9]/g, '');
const keyOf = (kick: string, home: string, away: string) => new Date(kick).toISOString().slice(0, 13) + '|' + norm(home).slice(0, 4) + norm(away).slice(0, 4);
const num = (v: unknown) => { const x = (v as { value?: unknown })?.value ?? v; if (x === null || x === undefined || x === '') return null; const n = Number(x); return Number.isFinite(n) ? n : null; };

async function get(url: string) {
  try {
    const r = await fetch(url, { headers: { 'User-Agent': 'VilaEvolucao/1.0' }, signal: AbortSignal.timeout(8000) });
    if (!r.ok) return null;
    return await r.json();
  } catch { return null; }
}

async function fromEspn(t: typeof TEAMS[number]) {
  const out: M[] = [];
  for (const lg of ESPN_LEAGUES) {
    for (const q of ['?fixture=true', '']) {
      const d = await get(`https://site.api.espn.com/apis/site/v2/sports/soccer/${lg}/teams/${t.espn}/schedule${q}`);
      for (const ev of d?.events || []) {
        const c = ev?.competitions?.[0]; if (!c) continue;
        const h = c.competitors?.find((x: { homeAway: string }) => x.homeAway === 'home'), a = c.competitors?.find((x: { homeAway: string }) => x.homeAway === 'away');
        if (!h || !a || !ev.date) continue;
        const st = c.status?.type?.state || ev.status?.type?.state || 'pre';
        const home = h.team?.shortDisplayName || h.team?.displayName || '?', away = a.team?.shortDisplayName || a.team?.displayName || '?';
        out.push({ id: keyOf(ev.date, home, away), team: t.name, home, away, home_score: st === 'pre' ? null : num(h.score), away_score: st === 'pre' ? null : num(a.score), kickoff: new Date(ev.date).toISOString(), league: ev.league?.name || ev.seasonType?.name || d?.team?.league || lg, venue: c.venue?.fullName || null, state: ['pre', 'in', 'post'].includes(st) ? st : 'pre', detail: c.status?.type?.shortDetail || c.status?.displayClock || null, src: 'espn' });
      }
    }
  }
  return out;
}

async function fromTsdb(t: typeof TEAMS[number]) {
  const out: M[] = [];
  for (const ep of ['eventsnext', 'eventslast']) {
    const d = await get(`https://www.thesportsdb.com/api/v1/json/123/${ep}.php?id=${t.tsdb}`);
    for (const e of d?.events || d?.results || []) {
      const ts = e.strTimestamp ? e.strTimestamp.replace(' ', 'T') + (/[zZ+]/.test(e.strTimestamp) ? '' : 'Z') : (e.dateEvent && e.strTime ? e.dateEvent + 'T' + e.strTime + 'Z' : null);
      if (!ts || isNaN(Date.parse(ts))) continue;
      const done = /finish|ft|aet|pen/i.test(e.strStatus || '') || (e.intHomeScore != null && Date.parse(ts) < Date.now() - 3 * 3600e3);
      const live = !done && /1h|2h|ht|live|et/i.test(e.strStatus || '');
      out.push({ id: keyOf(ts, e.strHomeTeam, e.strAwayTeam), team: t.name, home: e.strHomeTeam, away: e.strAwayTeam, home_score: done || live ? num(e.intHomeScore) : null, away_score: done || live ? num(e.intAwayScore) : null, kickoff: new Date(ts).toISOString(), league: e.strLeague || null, venue: e.strVenue || null, state: done ? 'post' : live ? 'in' : 'pre', detail: e.strProgress || e.strStatus || null, src: 'tsdb' });
    }
  }
  return out;
}

Deno.serve(async (req) => {
  const cs = req.headers.get('x-cron-secret');
  const { data: sec } = await admin.from('push_cron').select('secret').eq('id', 1).single();
  if (!cs || !sec || sec.secret !== cs) return json({ error: 'Chave inválida' }, 401);
  const now = Date.now();
  const { data: sy } = await admin.from('jogos_sync').select('last_full').eq('id', 1).single();
  const { data: near } = await admin.from('matches').select('id').gte('kickoff', new Date(now - 160 * 60e3).toISOString()).lte('kickoff', new Date(now + 20 * 60e3).toISOString()).neq('state', 'post').limit(1);
  const full = !sy?.last_full || now - Date.parse(sy.last_full) > 3 * 3600e3;
  if (!full && !(near && near.length)) return json({ skipped: true });
  const all: M[] = [];
  for (const t of TEAMS) { all.push(...await fromEspn(t)); all.push(...await fromTsdb(t)); }
  const by = new Map<string, M>();
  for (const m of all) {
    const crbcsa = TEAMS.every((t) => t.re.test(m.home + ' ' + m.away));
    if (crbcsa) m.team = 'CRB x CSA';
    const old = by.get(m.id);
    if (!old || (old.src === 'tsdb' && m.src === 'espn') || (m.state === 'in' && old.state !== 'in')) by.set(m.id, m);
  }
  const rows = [...by.values()].filter((m) => Math.abs(Date.parse(m.kickoff) - now) < 60 * 864e5).map((m) => ({ ...m, updated_at: new Date().toISOString() }));
  if (rows.length) await admin.from('matches').upsert(rows, { onConflict: 'id' });
  await admin.from('matches').delete().lt('kickoff', new Date(now - 15 * 864e5).toISOString());
  if (full) await admin.from('jogos_sync').update({ last_full: new Date().toISOString() }).eq('id', 1);
  return json({ saved: rows.length, full });
});
