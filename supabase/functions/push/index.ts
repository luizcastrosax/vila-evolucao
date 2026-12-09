// Vila Evolução · avisos no celular (Web Push) para mensagens do Zap da Vila.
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

Deno.serve(async (req) => {
  if (req.method === 'OPTIONS') return new Response('ok', { headers: cors });
  try {
    const token = (req.headers.get('Authorization') || '').replace(/^Bearer\s+/i, '');
    const { data: u } = await admin.auth.getUser(token);
    const me = u?.user;
    if (!me) return json({ error: 'Não autenticado' }, 401);
    const body = await req.json().catch(() => ({}));
    const keys = await vapid();
    if (body.action === 'key') return json({ publicKey: keys.public_key });
    if (body.action !== 'dm' || !body.dm_id) return json({ error: 'Ação inválida' }, 400);
    const { data: dm } = await admin.from('dms').select('id,from_id,to_id,body,created_at').eq('id', body.dm_id).maybeSingle();
    if (!dm || dm.from_id !== me.id) return json({ error: 'Mensagem não encontrada' }, 404);
    if (Date.now() - Date.parse(dm.created_at) > 5 * 60e3) return json({ sent: 0 });
    const { data: from } = await admin.from('profiles').select('name').eq('id', me.id).maybeSingle();
    const { data: subs } = await admin.from('push_subs').select('endpoint,p256dh,auth').eq('user_id', dm.to_id);
    webpush.setVapidDetails('mailto:vila@evolucao.app', keys.public_key, keys.private_key);
    const payload = JSON.stringify({ title: '💬 ' + (from?.name || 'Vila Evolução'), body: String(dm.body).slice(0, 160), tag: 'dm-' + me.id, chat: me.id });
    let sent = 0;
    for (const s of subs || []) {
      try {
        await webpush.sendNotification({ endpoint: s.endpoint, keys: { p256dh: s.p256dh, auth: s.auth } }, payload, { TTL: 86400, urgency: 'high' });
        sent++;
      } catch (e) {
        const code = (e as { statusCode?: number }).statusCode;
        if (code === 404 || code === 410) await admin.from('push_subs').delete().eq('endpoint', s.endpoint);
      }
    }
    return json({ sent });
  } catch (e) {
    return json({ error: String((e as Error).message || e) }, 500);
  }
});
