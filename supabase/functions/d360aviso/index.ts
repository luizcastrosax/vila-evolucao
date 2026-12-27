// Discípulo 360° · avisos no celular: sinal vermelho (líder direto e principais), pergunta (líder direto) e resposta (discípulo).
// O texto não diz quem é nem o motivo: a notificação pode aparecer na tela bloqueada, à vista de outra pessoa.
import webpush from 'npm:web-push@3.6.7';
import { createClient } from 'npm:@supabase/supabase-js@2';

const cors = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
  'Access-Control-Allow-Methods': 'POST, OPTIONS',
};
const json = (b: unknown, s = 200) => new Response(JSON.stringify(b), { status: s, headers: { ...cors, 'Content-Type': 'application/json' } });
const admin = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!, { auth: { persistSession: false } });
const POR_DIA = 5;

Deno.serve(async (req) => {
  if (req.method === 'OPTIONS') return new Response('ok', { headers: cors });
  try {
    const { data: u } = await admin.auth.getUser((req.headers.get('Authorization') || '').replace(/^Bearer\s+/i, ''));
    const uid = u?.user?.id, email = String(u?.user?.email || '').toLowerCase();
    if (!uid) return json({ error: 'Não autenticado' }, 401);
    const b = await req.json().catch(() => ({}));
    const kind = b.kind === 'pergunta' || b.kind === 'resposta' ? b.kind : 'alerta';
    const [{ data: cons }, { data: st }, { data: me }] = await Promise.all([
      admin.from('d360_consent').select('profile').eq('profile', uid).maybeSingle(),
      admin.from('d360_settings').select('open').eq('id', 1).maybeSingle(),
      admin.from('profiles').select('role').eq('id', uid).maybeSingle(),
    ]);
    if ((kind !== 'resposta' && !cons) || (!st?.open && me?.role !== 'admin')) return json({ sent: 0 }, 403);
    let ask: { id: string; disciple: string; created_at: string; answered_by: string | null; answered_at: string | null } | null = null;
    if (kind !== 'alerta') { // só vale para a pergunta que a própria pessoa acabou de fazer ou de responder
      const { data } = await admin.from('d360_asks').select('id,disciple,created_at,answered_by,answered_at').eq('id', String(b.id || '')).maybeSingle();
      ask = data;
      const dono = ask && (kind === 'pergunta' ? ask.disciple : ask.answered_by) === uid, quando = ask && (kind === 'pergunta' ? ask.created_at : ask.answered_at);
      if (!dono || !quando || Date.now() - Date.parse(quando) > 5 * 60e3) return json({ sent: 0 });
    }

    // quem pode ler esta pessoa: líder direto e, fora dos coiguais, os líderes principais (mesma regra de d360_can_read)
    const mails = new Set<string>(), to = new Set<string>();
    const { data: d } = await admin.from('discipulado').select('id,parent,grp').eq('email', email).maybeSingle();
    let top = d, n = 0;
    if (d?.parent) {
      const { data: l } = await admin.from('discipulado').select('email').eq('id', d.parent).maybeSingle();
      if (l?.email) mails.add(String(l.email).toLowerCase());
    }
    while (top?.parent && n++ < 50) { const { data: p } = await admin.from('discipulado').select('id,parent,grp').eq('id', top.parent).maybeSingle(); if (!p) break; top = p; }
    if (kind === 'resposta') { mails.clear(); to.add(ask!.disciple); }
    else if (!top?.grp && (kind === 'alerta' || !d?.parent)) {
      const [{ data: adms }, { data: princ }] = await Promise.all([admin.from('profiles').select('id').eq('role', 'admin'), admin.from('disc_principals').select('email')]);
      for (const a of adms || []) to.add(a.id);
      if (d) for (const p of princ || []) mails.add(String(p.email).toLowerCase());
    }
    for (const m of mails) { const { data: p } = await admin.from('profiles').select('id').eq('email', m).maybeSingle(); if (p) to.add(p.id); }
    to.delete(uid);

    // no máximo alguns avisos por dia por pessoa
    const today = new Date(Date.now() - 3 * 3600e3).toISOString().slice(0, 10);
    let ok = false;
    if (ask) { const { error } = await admin.from('push_log').insert({ k: 'd360|' + kind + '|' + ask.id }); ok = !error; }
    else for (let i = 1; i <= POR_DIA && !ok; i++) { const { error } = await admin.from('push_log').insert({ k: 'd360|' + uid + '|' + today + '|' + i }); ok = !error; }
    if (!ok) return json({ sent: 0 });

    const { data: v } = await admin.from('push_vapid').select('public_key,private_key').eq('id', 1).maybeSingle();
    if (!v) return json({ sent: 0 });
    webpush.setVapidDetails('mailto:vila@evolucao.app', v.public_key, v.private_key);
    const TXT: Record<string, [string, string]> = { alerta: ['🔴 Alguém da sua equipe precisa de você', 'Abra a Gestão agora, com discrição.'], pergunta: ['💬 Você recebeu uma pergunta', 'Um discípulo seu perguntou na jornada. Toque para responder.'], resposta: ['💬 Seu líder respondeu', 'Toque para ler na Gestão.'] };
    const payload = JSON.stringify({ title: TXT[kind][0], body: TXT[kind][1], tag: 'd360-' + kind, open: 'painel', app: 'gest' });
    let sent = 0; // pessoas que tiveram ao menos um aparelho avisado
    for (const id of to) {
      const { data: subs } = await admin.from('push_subs').select('endpoint,p256dh,auth').eq('user_id', id);
      let foi = false;
      for (const s of subs || []) {
        try { await webpush.sendNotification({ endpoint: s.endpoint, keys: { p256dh: s.p256dh, auth: s.auth } }, payload, { TTL: 24 * 3600, urgency: kind === 'alerta' ? 'high' : 'normal' }); foi = true; }
        catch (e) { const c = (e as { statusCode?: number }).statusCode; if (c === 404 || c === 410) await admin.from('push_subs').delete().eq('endpoint', s.endpoint); }
      }
      if (foi) sent++;
    }
    return json({ sent });
  } catch (e) {
    console.error('d360aviso', (e as Error).message);
    return json({ sent: 0 }, 500);
  }
});
