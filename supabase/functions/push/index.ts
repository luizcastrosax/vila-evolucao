// Vila Evolução + Equipe Evolução Gestão · avisos no celular (Web Push).
// A chave privada VAPID é gerada aqui na primeira chamada e fica só no banco (tabela sem acesso público).
import webpush from 'npm:web-push@3.6.7';
import { createClient } from 'npm:@supabase/supabase-js@2';

const cors = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
  'Access-Control-Allow-Methods': 'POST, OPTIONS',
};
const json = (b: unknown, s = 200) => new Response(JSON.stringify(b), { status: s, headers: { ...cors, 'Content-Type': 'application/json' } });
const admin = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!, { auth: { persistSession: false } });

async function vapid() {
  const { data } = await admin.from('push_vapid').select('public_key,private_key').eq('id', 1).maybeSingle();
  if (data) return data;
  const k = webpush.generateVAPIDKeys();
  await admin.from('push_vapid').upsert({ id: 1, public_key: k.publicKey, private_key: k.privateKey }, { onConflict: 'id', ignoreDuplicates: true });
  const { data: d2 } = await admin.from('push_vapid').select('public_key,private_key').eq('id', 1).single();
  return d2!;
}

const ROLE: Record<string, string> = { leader: 'do líder', admin: 'do líder', disciple: 'do discípulo' };
const DIAS = ['domingo', 'segunda', 'terça', 'quarta', 'quinta', 'sexta', 'sábado'];

async function sendTo(userId: string, payload: Record<string, unknown>) {
  const { data: subs } = await admin.from('push_subs').select('endpoint,p256dh,auth').eq('user_id', userId);
  let sent = 0;
  for (const s of subs || []) {
    try {
      await webpush.sendNotification({ endpoint: s.endpoint, keys: { p256dh: s.p256dh, auth: s.auth } }, JSON.stringify(payload), { TTL: 6 * 3600, urgency: 'high' });
      sent++;
    } catch (e) {
      const code = (e as { statusCode?: number }).statusCode;
      if (code === 404 || code === 410) await admin.from('push_subs').delete().eq('endpoint', s.endpoint);
    }
  }
  return sent;
}
// grava a chave de envio uma vez só (evita aviso repetido se o agendador rodar duas vezes)
async function once(k: string) {
  const { error } = await admin.from('push_log').insert({ k });
  return !error;
}

// Relatório de supervisão (mesmas regras da tela da Gestão), resumido para a notificação.
async function supervisao(today: string) {
  const day = (n: number) => new Date(Date.parse(today + 'T12:00:00Z') + n * 864e5).toISOString().slice(0, 10);
  const wd = (d: string) => new Date(d + 'T12:00:00Z').getUTCDay();
  const [{ data: discs }, { data: profs }, { data: cells }, { data: meets }, { data: att }, { data: svcs }, { data: princ }] = await Promise.all([
    admin.from('discipulado').select('email'),
    admin.from('profiles').select('id,email,role,seen_gest'),
    admin.from('cells').select('id,leader_id,weekday,created_at'),
    admin.from('meetings').select('cell_id,day').gte('day', day(-16)),
    admin.from('attendance').select('cell_id,day').gte('day', day(-8)),
    admin.from('services').select('name,weekday'),
    admin.from('disc_principals').select('email'),
  ]);
  const byEmail = new Map((profs || []).map((p) => [String(p.email || '').toLowerCase(), p]));
  const svcDays: string[] = [];
  for (let k = 1; k <= 7; k++) { const d = day(-k); if ((svcs || []).some((s) => +s.weekday === wd(d))) svcDays.push(d); }
  const people = new Map<string, { p?: { id: string; role: string; seen_gest: string | null } }>();
  for (const d of discs || []) people.set(String(d.email).toLowerCase(), { p: byEmail.get(String(d.email).toLowerCase()) });
  for (const c of cells || []) { const p = (profs || []).find((x) => x.id === c.leader_id); if (p) people.set(String(p.email || p.id).toLowerCase(), { p }); }
  let semConta = 0, semAcesso = 0, celula = 0, culto = 0, pend = 0;
  for (const [, r] of people) {
    let any = false;
    const p = r.p;
    if (!p || p.role === 'pending' || p.role === 'blocked') { semConta++; any = true; }
    if (p) {
      if (p.role === 'admin') continue;
      const seen = p.seen_gest ? Date.parse(p.seen_gest) : 0;
      if (!seen || Date.now() - seen >= 7 * 864e5) { semAcesso++; any = true; }
      for (const c of (cells || []).filter((c) => c.leader_id === p.id)) {
        if (c.weekday !== null && c.weekday !== undefined) {
          let kk = 0;
          for (let k = 1; k <= 7; k++) if (wd(day(-k)) === +c.weekday) { kk = k; break; }
          const created = c.created_at ? Date.parse(c.created_at) : 0;
          if (kk && created <= Date.parse(day(-kk) + 'T23:59:59-03:00') && !(meets || []).some((m) => m.cell_id === c.id && m.day >= day(-kk - 1))) { celula++; any = true; }
        }
        const created = c.created_at ? Date.parse(c.created_at) : 0;
        if (svcDays.some((d) => created <= Date.parse(d + 'T23:59:59-03:00') && !(att || []).some((a) => a.cell_id === c.id && a.day === d))) { culto++; any = true; }
      }
    }
    if (any) pend++;
  }
  const to = new Set<string>((profs || []).filter((p) => p.role === 'admin').map((p) => p.id));
  for (const pr of princ || []) { const p = byEmail.get(String(pr.email).toLowerCase()); if (p) to.add(p.id); }
  return { to: [...to], total: people.size, pend, semConta, semAcesso, celula, culto };
}

// Lembretes agendados (de hora em hora, horário de Maceió = UTC-3):
// 8h no dia da célula: "Hoje é o dia da sua célula"; relatório pendente: 22h do dia da célula e depois 9h, 14h e 20h até preencher.
// Segunda e sexta, 8h: relatório de supervisão para o administrador e os líderes principais.
async function cron() {
  const now = new Date(Date.now() - 3 * 3600e3);
  const h = now.getUTCHours(), dow = now.getUTCDay(), today = now.toISOString().slice(0, 10);
  const dayMinus = (n: number) => new Date(Date.parse(today) - n * 864e5).toISOString().slice(0, 10);
  let sent = 0;
  if (h === 8 && (dow === 1 || dow === 5)) {
    const s = await supervisao(today);
    const parts = [s.semAcesso && s.semAcesso + ' sem acessar', s.celula && s.celula + ' relatório' + (s.celula > 1 ? 's' : '') + ' de célula', s.culto && s.culto + ' presença' + (s.culto > 1 ? 's' : '') + ' de culto', s.semConta && s.semConta + ' sem conta'].filter(Boolean);
    for (const id of s.to) {
      if (await once('sup|' + id + '|' + today)) {
        sent += await sendTo(id, {
          title: '📋 Relatório de supervisão · ' + DIAS[dow],
          body: s.pend ? s.pend + ' de ' + s.total + ' com pendência: ' + parts.join(', ') + '. Toque para ver e enviar os ajustes.' : 'Toda a rede está em dia. Glória a Deus! 🙌',
          tag: 'supervisao', open: 'supervisao', app: 'gest',
        });
      }
    }
  }
  const { data: cells } = await admin.from('cells').select('id,leader_id,name,weekday,hour,created_at');
  for (const c of cells || []) {
    if (h === 8 && c.weekday === dow && await once('dia|' + c.id + '|' + today)) {
      sent += await sendTo(c.leader_id, { title: '📅 Hoje é o dia da sua célula!', body: c.name + ' · ' + DIAS[c.weekday] + ' às ' + (c.hour || '19:30') + '. Já organizou tudo? Lanche, louvor, palavra e convites 🙌', tag: 'celula-dia', open: 'meet' });
    }
    const back = (dow - c.weekday + 7) % 7, last = dayMinus(back);
    if (back === 0 && h !== 22) continue;
    if (back !== 0 && ![9, 14, 20].includes(h)) continue;
    if (Date.parse(c.created_at) > Date.parse(last) + 864e5) continue;
    const { data: m } = await admin.from('meetings').select('id').eq('cell_id', c.id).gte('day', dayMinus(back + 1)).limit(1);
    if (m && m.length) continue;
    if (await once('rel|' + c.id + '|' + today + '|' + h)) {
      sent += await sendTo(c.leader_id, { title: '📝 Você ainda não preencheu seu relatório de célula', body: c.name + ' · reunião de ' + DIAS[c.weekday] + ' (' + last.split('-').reverse().slice(0, 2).join('/') + '). Toque para registrar: presentes, visitantes e decisões.', tag: 'celula-relatorio', open: 'meet' });
    }
  }
  await admin.from('push_log').delete().lt('sent_at', new Date(Date.now() - 20 * 864e5).toISOString());
  return sent;
}

Deno.serve(async (req) => {
  if (req.method === 'OPTIONS') return new Response('ok', { headers: cors });
  try {
    const cs = req.headers.get('x-cron-secret');
    if (cs) {
      const { data: sec } = await admin.from('push_cron').select('secret').eq('id', 1).single();
      if (!sec || sec.secret !== cs) return json({ error: 'Chave inválida' }, 401);
      const k = await vapid();
      webpush.setVapidDetails('mailto:vila@evolucao.app', k.public_key, k.private_key);
      return json({ sent: await cron() });
    }
    const token = (req.headers.get('Authorization') || '').replace(/^Bearer\s+/i, '');
    const { data: u } = await admin.auth.getUser(token);
    const me = u?.user;
    if (!me) return json({ error: 'Não autenticado' }, 401);
    const body = await req.json().catch(() => ({}));
    const keys = await vapid();
    if (body.action === 'key') return json({ publicKey: keys.public_key });
    if (body.action === 'sup_preview') {
      const { data: pr } = await admin.from('profiles').select('role').eq('id', me.id).maybeSingle();
      if (pr?.role !== 'admin') return json({ error: 'Somente administradores' }, 403);
      const now = new Date(Date.now() - 3 * 3600e3);
      const s = await supervisao(now.toISOString().slice(0, 10));
      return json({ ...s, to: s.to.length });
    }
    if (body.action === 'creq' && body.req_id) {
      const { data: r } = await admin.from('cell_requests').select('id,user_id,kind,name,note,created_at').eq('id', body.req_id).maybeSingle();
      if (!r || r.user_id !== me.id || Date.now() - Date.parse(r.created_at) > 5 * 60e3) return json({ sent: 0 });
      const { data: from } = await admin.from('profiles').select('name').eq('id', me.id).maybeSingle();
      const { data: adms } = await admin.from('profiles').select('id').eq('role', 'admin');
      webpush.setVapidDetails('mailto:vila@evolucao.app', keys.public_key, keys.private_key);
      let sent = 0;
      for (const a of adms || []) sent += await sendTo(a.id, { title: r.kind === 'fechar' ? '🔒 Pedido para fechar célula' : '🌱 Pedido para abrir célula', body: (from?.name || 'Um líder') + ' · ' + r.name + (r.note ? ' · ' + String(r.note).slice(0, 110) : '') + '. Toque para confirmar.', tag: 'creq-' + r.id, open: 'painel', app: 'gest' });
      return json({ sent });
    }
    if (body.action === 'lreq' && body.req_id) {
      const { data: r } = await admin.from('leader_requests').select('id,user_id,leader_disc_id,to_principals,leader_note,created_at').eq('id', body.req_id).maybeSingle();
      if (!r || r.user_id !== me.id || Date.now() - Date.parse(r.created_at) > 5 * 60e3) return json({ sent: 0 });
      const { data: from } = await admin.from('profiles').select('name').eq('id', me.id).maybeSingle();
      let lead = r.to_principals ? 'Missionário Luiz e Missionária Maiara' : '';
      if (!lead && r.leader_disc_id) { const { data: d } = await admin.from('discipulado').select('nome').eq('id', r.leader_disc_id).maybeSingle(); lead = d?.nome || ''; }
      if (!lead) lead = 'líder ainda não cadastrado: ' + String(r.leader_note || '').slice(0, 80);
      const { data: adms } = await admin.from('profiles').select('id').eq('role', 'admin');
      const { data: princ } = await admin.from('disc_principals').select('email');
      const to = new Set((adms || []).map((a) => a.id));
      for (const pr of princ || []) { const { data: pp } = await admin.from('profiles').select('id').ilike('email', String(pr.email)).maybeSingle(); if (pp) to.add(pp.id); }
      webpush.setVapidDetails('mailto:vila@evolucao.app', keys.public_key, keys.private_key);
      let sent = 0;
      for (const id of to) sent += await sendTo(id, { title: '🙋 Pedido de liderança', body: (from?.name || 'Alguém') + ' entrou na Gestão e escolheu: ' + lead + '. Toque para confirmar.', tag: 'lreq-' + r.id, open: 'painel', app: 'gest' });
      return json({ sent });
    }
    if (body.action !== 'dm' || !body.dm_id) return json({ error: 'Ação inválida' }, 400);
    const { data: dm } = await admin.from('dms').select('id,from_id,to_id,body,created_at').eq('id', body.dm_id).maybeSingle();
    if (!dm || dm.from_id !== me.id) return json({ error: 'Mensagem não encontrada' }, 404);
    if (Date.now() - Date.parse(dm.created_at) > 5 * 60e3) return json({ sent: 0 });
    const { data: from } = await admin.from('profiles').select('name,role').eq('id', me.id).maybeSingle();
    webpush.setVapidDetails('mailto:vila@evolucao.app', keys.public_key, keys.private_key);
    const who = (ROLE[from?.role || ''] || 'de') + ' ' + (from?.name || 'alguém da rede');
    const app = body.app === 'gest' ? 'gest' : '';
    const sent = await sendTo(dm.to_id, { title: '💬 Você tem uma mensagem ' + who, body: String(dm.body).slice(0, 160), tag: 'dm-' + me.id, chat: me.id, app });
    return json({ sent });
  } catch (e) {
    return json({ error: String((e as Error).message || e) }, 500);
  }
});
