// Discípulo 360° · aviso de sinal vermelho no celular de quem cuida (líder direto e líderes principais).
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
    const [{ data: cons }, { data: st }, { data: me }] = await Promise.all([
      admin.from('d360_consent').select('profile').eq('profile', uid).maybeSingle(),
      admin.from('d360_settings').select('open').eq('id', 1).maybeSingle(),
      admin.from('profiles').select('role').eq('id', uid).maybeSingle(),
    ]);
    if (!cons || (!st?.open && me?.role !== 'admin')) return json({ sent: 0 }, 403);

    // quem pode ler esta pessoa: líder direto e, fora dos coiguais, os líderes principais (mesma regra de d360_can_read)
    const mails = new Set<string>(), to = new Set<string>();
    const { data: d } = await admin.from('discipulado').select('id,parent,grp').eq('email', email).maybeSingle();
    let top = d, n = 0;
    if (d?.parent) {
      const { data: l } = await admin.from('discipulado').select('email').eq('id', d.parent).maybeSingle();
      if (l?.email) mails.add(String(l.email).toLowerCase());
    }
    while (top?.parent && n++ < 50) { const { data: p } = await admin.from('discipulado').select('id,parent,grp').eq('id', top.parent).maybeSingle(); if (!p) break; top = p; }
    if (!top?.grp) {
      const [{ data: adms }, { data: princ }] = await Promise.all([admin.from('profiles').select('id').eq('role', 'admin'), admin.from('disc_principals').select('email')]);
      for (const a of adms || []) to.add(a.id);
      if (d) for (const p of princ || []) mails.add(String(p.email).toLowerCase());
    }
    for (const m of mails) { const { data: p } = await admin.from('profiles').select('id').eq('email', m).maybeSingle(); if (p) to.add(p.id); }
    to.delete(uid);

    // no máximo alguns avisos por dia por pessoa
    const today = new Date(Date.now() - 3 * 3600e3).toISOString().slice(0, 10);
    let ok = false;
    for (let i = 1; i <= POR_DIA && !ok; i++) { const { error } = await admin.from('push_log').insert({ k: 'd360|' + uid + '|' + today + '|' + i }); ok = !error; }
    if (!ok) return json({ sent: 0 });

    const { data: v } = await admin.from('push_vapid').select('public_key,private_key').eq('id', 1).maybeSingle();
    if (!v) return json({ sent: 0 });
    webpush.setVapidDetails('mailto:vila@evolucao.app', v.public_key, v.private_key);
    const payload = JSON.stringify({ title: '🔴 Alguém da sua equipe precisa de você', body: 'Abra a Gestão agora, com discrição.', tag: 'd360-alerta', open: 'painel', app: 'gest' });
    let sent = 0; // pessoas que tiveram ao menos um aparelho avisado
    for (const id of to) {
      const { data: subs } = await admin.from('push_subs').select('endpoint,p256dh,auth').eq('user_id', id);
      let foi = false;
      for (const s of subs || []) {
        try { await webpush.sendNotification({ endpoint: s.endpoint, keys: { p256dh: s.p256dh, auth: s.auth } }, payload, { TTL: 24 * 3600, urgency: 'high' }); foi = true; }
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
