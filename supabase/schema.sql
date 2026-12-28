-- Vila Evolução · banco no Supabase
-- Cole este arquivo inteiro em Supabase > SQL Editor > New query e clique em Run.
-- Pode rodar de novo sem perder dados (usa "if not exists" / "or replace").

-- ============ PERFIS ============
create table if not exists public.profiles (
  id uuid primary key references auth.users on delete cascade,
  name text not null default 'Líder',
  email text,
  role text not null default 'pending' check (role in ('pending','leader','admin','blocked')),
  skin smallint not null default 0 check (skin between 0 and 2),
  hair smallint not null default 0 check (hair between 0 and 2),
  coat smallint not null default 0 check (coat between 0 and 3),
  created_at timestamptz not null default now()
);

create or replace function public.is_member() returns boolean
language sql stable security definer set search_path = public as $$
  select exists(select 1 from public.profiles where id = auth.uid() and role in ('leader','admin'))
$$;
create or replace function public.is_admin() returns boolean
language sql stable security definer set search_path = public as $$
  select exists(select 1 from public.profiles where id = auth.uid() and role = 'admin')
$$;

-- Novo cadastro entra como "pending". O primeiro cadastro do sistema vira administrador.
create or replace function public.handle_new_user() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  insert into public.profiles (id, name, email, role)
  values (new.id,
          coalesce(nullif(trim(new.raw_user_meta_data->>'name'), ''), split_part(new.email, '@', 1)),
          new.email,
          case when exists(select 1 from public.profiles) then 'pending' else 'admin' end)
  on conflict (id) do nothing;
  return new;
end $$;
drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created after insert on auth.users
  for each row execute function public.handle_new_user();

alter table public.profiles enable row level security;
drop policy if exists profiles_read on public.profiles;
create policy profiles_read on public.profiles for select to authenticated
  using (id = auth.uid() or public.is_member());
drop policy if exists profiles_update_self on public.profiles;
create policy profiles_update_self on public.profiles for update to authenticated
  using (id = auth.uid()) with check (id = auth.uid());
-- Cada pessoa só altera nome e aparência; o papel muda apenas pela função set_role (admin).
revoke update on public.profiles from authenticated;
grant update (name, skin, hair, coat) on public.profiles to authenticated;

create or replace function public.set_role(target uuid, new_role text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not public.is_admin() then raise exception 'Somente administradores'; end if;
  if new_role not in ('pending','leader','admin','blocked') then raise exception 'Papel inválido'; end if;
  if target = auth.uid() and new_role <> 'admin' then raise exception 'Você não pode remover o próprio acesso de administrador'; end if;
  update public.profiles set role = new_role where id = target;
end $$;
revoke all on function public.set_role(uuid, text) from public, anon;
grant execute on function public.set_role(uuid, text) to authenticated;

-- ============ CÉLULAS ============
create table if not exists public.cells (
  id uuid primary key default gen_random_uuid(),
  leader_id uuid not null unique references public.profiles on delete cascade,
  name text not null check (char_length(name) between 2 and 80),
  bairro text not null,
  weekday smallint not null check (weekday between 0 and 6),
  hour text not null default '19:30',
  created_at timestamptz not null default now()
);
alter table public.cells enable row level security;
drop policy if exists cells_read on public.cells;
create policy cells_read on public.cells for select to authenticated using (public.is_member());
drop policy if exists cells_insert on public.cells;
create policy cells_insert on public.cells for insert to authenticated
  with check (leader_id = auth.uid() and public.is_member());
drop policy if exists cells_update on public.cells;
create policy cells_update on public.cells for update to authenticated
  using (leader_id = auth.uid() and public.is_member()) with check (leader_id = auth.uid());
drop policy if exists cells_delete on public.cells;
create policy cells_delete on public.cells for delete to authenticated
  using (leader_id = auth.uid() or public.is_admin());

-- ============ REUNIÕES ============
create table if not exists public.meetings (
  id uuid primary key default gen_random_uuid(),
  cell_id uuid not null references public.cells on delete cascade,
  day date not null,
  present int not null check (present between 0 and 500),
  visitors int not null default 0 check (visitors between 0 and 500),
  decisions int not null default 0 check (decisions between 0 and 500),
  notes text check (char_length(notes) <= 1000),
  created_by uuid not null default auth.uid() references public.profiles on delete cascade,
  created_at timestamptz not null default now()
);
create index if not exists meetings_cell_day on public.meetings (cell_id, day);
create or replace function public.owns_cell(c uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select exists(select 1 from public.cells where id = c and leader_id = auth.uid())
$$;
alter table public.meetings enable row level security;
-- Observações e detalhes completos: só o líder da célula e o admin.
drop policy if exists meetings_read on public.meetings;
create policy meetings_read on public.meetings for select to authenticated
  using (public.is_admin() or public.owns_cell(cell_id));
drop policy if exists meetings_insert on public.meetings;
create policy meetings_insert on public.meetings for insert to authenticated
  with check (public.is_member() and public.owns_cell(cell_id) and created_by = auth.uid());
drop policy if exists meetings_delete on public.meetings;
create policy meetings_delete on public.meetings for delete to authenticated
  using (public.is_admin() or public.owns_cell(cell_id));

-- (A visão meeting_stats, com os números de todas as células, fica na seção da versão 2.)

-- ============ FOTOS (privadas: líder da célula + admin) ============
create table if not exists public.photos (
  id uuid primary key default gen_random_uuid(),
  meeting_id uuid not null references public.meetings on delete cascade,
  path text not null,
  created_at timestamptz not null default now()
);
alter table public.photos enable row level security;
drop policy if exists photos_read on public.photos;
create policy photos_read on public.photos for select to authenticated
  using (public.is_admin() or exists(select 1 from public.meetings m where m.id = meeting_id and public.owns_cell(m.cell_id)));
drop policy if exists photos_insert on public.photos;
create policy photos_insert on public.photos for insert to authenticated
  with check (exists(select 1 from public.meetings m where m.id = meeting_id and public.owns_cell(m.cell_id))
              and split_part(path, '/', 1) = auth.uid()::text);
drop policy if exists photos_delete on public.photos;
create policy photos_delete on public.photos for delete to authenticated
  using (public.is_admin() or split_part(path, '/', 1) = auth.uid()::text);

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('fotos', 'fotos', false, 3145728, array['image/jpeg','image/png','image/webp'])
on conflict (id) do update set public = false;

drop policy if exists fotos_upload on storage.objects;
create policy fotos_upload on storage.objects for insert to authenticated
  with check (bucket_id = 'fotos' and (storage.foldername(name))[1] = auth.uid()::text and public.is_member());
drop policy if exists fotos_read on storage.objects;
create policy fotos_read on storage.objects for select to authenticated
  using (bucket_id = 'fotos' and ((storage.foldername(name))[1] = auth.uid()::text or public.is_admin()));
drop policy if exists fotos_delete on storage.objects;
create policy fotos_delete on storage.objects for delete to authenticated
  using (bucket_id = 'fotos' and ((storage.foldername(name))[1] = auth.uid()::text or public.is_admin()));

-- =====================================================================
-- VERSÃO 2 · Parceiro de Deus, Dia perfeito, itens e relatório de visitantes
-- (seguro rodar de novo; acrescenta colunas e tabelas que faltarem)
-- =====================================================================
alter table public.meetings add column if not exists offering numeric(10,2) not null default 0 check (offering >= 0 and offering <= 100000);
alter table public.profiles add column if not exists gear text not null default '' check (char_length(gear) <= 400);
grant update (name, skin, hair, coat, gear) on public.profiles to authenticated;

-- "Dia perfeito": 1+ aceitou Jesus, 7+ presentes, 1+ visitante e R$ 10+ de Parceiro de Deus.
-- Os outros líderes veem só se o dia foi perfeito, nunca o valor da oferta.
create or replace view public.meeting_stats as
  select id, cell_id, day, present, visitors, decisions,
         (decisions >= 1 and present >= 7 and visitors >= 1 and offering >= 10) as perfect
  from public.meetings where public.is_member();
revoke all on public.meeting_stats from anon;
grant select on public.meeting_stats to authenticated;

-- Relatório de contato dos visitantes: só o líder da célula e o admin.
create table if not exists public.visitors (
  id uuid primary key default gen_random_uuid(),
  meeting_id uuid not null references public.meetings on delete cascade,
  cell_id uuid not null references public.cells on delete cascade,
  name text not null check (char_length(name) between 2 and 80),
  phone text check (char_length(phone) <= 30),
  bairro text check (char_length(bairro) <= 60),
  accepted boolean not null default false,
  prayer text check (char_length(prayer) <= 500),
  consent boolean not null default false,
  status text not null default 'novo' check (status in ('novo','contato','voltou','integrado')),
  created_by uuid not null default auth.uid() references public.profiles on delete cascade,
  created_at timestamptz not null default now()
);
create index if not exists visitors_cell on public.visitors (cell_id, created_at desc);
alter table public.visitors enable row level security;
drop policy if exists visitors_read on public.visitors;
create policy visitors_read on public.visitors for select to authenticated
  using (public.is_admin() or public.owns_cell(cell_id));
drop policy if exists visitors_insert on public.visitors;
create policy visitors_insert on public.visitors for insert to authenticated
  with check (public.is_member() and public.owns_cell(cell_id) and created_by = auth.uid()
              and exists(select 1 from public.meetings m where m.id = meeting_id and m.cell_id = cell_id));
drop policy if exists visitors_update on public.visitors;
create policy visitors_update on public.visitors for update to authenticated
  using (public.is_admin() or public.owns_cell(cell_id)) with check (public.is_admin() or public.owns_cell(cell_id));
revoke update on public.visitors from authenticated;
grant update (status, phone, prayer) on public.visitors to authenticated;
drop policy if exists visitors_delete on public.visitors;
create policy visitors_delete on public.visitors for delete to authenticated
  using (public.is_admin() or public.owns_cell(cell_id));

-- =====================================================================
-- VERSÃO 3 · Igreja no mapa (cultos e avisos), presença nos cultos, recados entre líderes
-- =====================================================================
-- Agenda fixa da igreja (o admin edita). weekday: 0=domingo … 6=sábado. Horários "HH:MM" ou vazio.
create table if not exists public.services (
  id uuid primary key default gen_random_uuid(),
  name text not null check (char_length(name) between 2 and 80),
  weekday smallint not null check (weekday between 0 and 6),
  starts text not null default '' check (starts = '' or starts ~ '^[0-2][0-9]:[0-5][0-9]$'),
  ends text not null default '' check (ends = '' or ends ~ '^[0-2][0-9]:[0-5][0-9]$'),
  created_at timestamptz not null default now()
);
-- Avisos extras que aparecem quando o avatar chega na igreja.
create table if not exists public.notices (
  id uuid primary key default gen_random_uuid(),
  title text not null check (char_length(title) between 2 and 90),
  body text not null default '' check (char_length(body) <= 600),
  until date,
  created_by uuid not null default auth.uid() references public.profiles on delete cascade,
  created_at timestamptz not null default now()
);
alter table public.services enable row level security;
alter table public.notices enable row level security;
drop policy if exists services_read on public.services;
create policy services_read on public.services for select to authenticated using (true);
drop policy if exists services_admin on public.services;
create policy services_admin on public.services for all to authenticated using (public.is_admin()) with check (public.is_admin());
drop policy if exists notices_read on public.notices;
create policy notices_read on public.notices for select to authenticated using (true);
drop policy if exists notices_admin on public.notices;
create policy notices_admin on public.notices for all to authenticated using (public.is_admin()) with check (public.is_admin());
grant select, insert, update, delete on public.services, public.notices to authenticated;

-- Agenda inicial (só entra se a tabela estiver vazia). Ajuste os horários no Painel do administrador.
insert into public.services (name, weekday, starts, ends)
select * from (values ('Culto de Campanha', 2, '', ''), ('Arena Jovem', 6, '', '19:00'),
                      ('Culto da Presença de Deus', 0, '', '12:00'), ('Culto da Família', 0, '18:00', '')) v
where not exists (select 1 from public.services);

-- Presença das pessoas da célula nos cultos: líder da célula e admin.
create table if not exists public.attendance (
  id uuid primary key default gen_random_uuid(),
  cell_id uuid not null references public.cells on delete cascade,
  day date not null,
  service text not null check (char_length(service) between 2 and 80),
  names text[] not null default '{}' check (array_length(names, 1) is null or array_length(names, 1) <= 300),
  total int not null check (total between 0 and 1000),
  created_by uuid not null default auth.uid() references public.profiles on delete cascade,
  created_at timestamptz not null default now()
);
create index if not exists attendance_cell_day on public.attendance (cell_id, day desc);
alter table public.attendance enable row level security;
drop policy if exists attendance_read on public.attendance;
create policy attendance_read on public.attendance for select to authenticated using (public.is_admin() or public.owns_cell(cell_id));
drop policy if exists attendance_insert on public.attendance;
create policy attendance_insert on public.attendance for insert to authenticated
  with check (public.is_member() and public.owns_cell(cell_id) and created_by = auth.uid());
drop policy if exists attendance_delete on public.attendance;
create policy attendance_delete on public.attendance for delete to authenticated using (public.is_admin() or public.owns_cell(cell_id));
grant select, insert, delete on public.attendance to authenticated;

-- Recados e visitas entre líderes (body vazio = só "passou por aqui").
create table if not exists public.messages (
  id uuid primary key default gen_random_uuid(),
  cell_id uuid not null references public.cells on delete cascade,
  from_id uuid not null default auth.uid() references public.profiles on delete cascade,
  body text check (char_length(body) <= 500),
  read_at timestamptz,
  created_at timestamptz not null default now()
);
create index if not exists messages_cell on public.messages (cell_id, created_at desc);
alter table public.messages enable row level security;
drop policy if exists messages_read on public.messages;
create policy messages_read on public.messages for select to authenticated
  using (public.is_admin() or public.owns_cell(cell_id) or from_id = auth.uid());
drop policy if exists messages_insert on public.messages;
create policy messages_insert on public.messages for insert to authenticated
  with check (public.is_member() and from_id = auth.uid() and not public.owns_cell(cell_id) and read_at is null);
drop policy if exists messages_update on public.messages;
create policy messages_update on public.messages for update to authenticated
  using (public.owns_cell(cell_id)) with check (public.owns_cell(cell_id));
revoke update on public.messages from authenticated;
grant select, insert on public.messages to authenticated;
grant update (read_at) on public.messages to authenticated;
drop policy if exists messages_delete on public.messages;
create policy messages_delete on public.messages for delete to authenticated
  using (public.is_admin() or public.owns_cell(cell_id) or from_id = auth.uid());
grant delete on public.messages to authenticated;

-- =====================================================================
-- VERSÃO 4 · Progresso do jogo salvo no servidor (XP, baús, quiz, missões) — cada um só vê o seu
-- =====================================================================
create table if not exists public.progress (
  user_id uuid primary key default auth.uid() references public.profiles on delete cascade,
  data jsonb not null default '{}'::jsonb check (pg_column_size(data) < 200000),
  updated_at timestamptz not null default now()
);
alter table public.progress enable row level security;
drop policy if exists progress_own on public.progress;
create policy progress_own on public.progress for all to authenticated
  using (user_id = auth.uid()) with check (user_id = auth.uid());
grant select, insert, update on public.progress to authenticated;

-- =====================================================================
-- VERSÃO 5 · Endurecimento (recomendações do relatório de segurança do Supabase)
-- =====================================================================
revoke all on all tables in schema public from anon;
revoke execute on function public.is_member(), public.is_admin(), public.owns_cell(uuid) from public, anon;
grant execute on function public.is_member(), public.is_admin(), public.owns_cell(uuid) to authenticated;
revoke execute on function public.handle_new_user() from public, anon, authenticated;
revoke execute on function public.set_role(uuid, text) from public, anon;
create or replace function public.meeting_stats_rows()
returns table (id uuid, cell_id uuid, day date, present int, visitors int, decisions int, perfect boolean)
language sql stable security definer set search_path = public as $$
  select m.id, m.cell_id, m.day, m.present, m.visitors, m.decisions,
         (m.decisions >= 1 and m.present >= 7 and m.visitors >= 1 and m.offering >= 10)
  from public.meetings m where public.is_member()
$$;
revoke execute on function public.meeting_stats_rows() from public, anon;
grant execute on function public.meeting_stats_rows() to authenticated;
drop view if exists public.meeting_stats;
create view public.meeting_stats with (security_invoker = true) as select * from public.meeting_stats_rows();
revoke all on public.meeting_stats from anon;
grant select on public.meeting_stats to authenticated;

-- =====================================================================
-- VERSÃO 6 · Meta coletiva da rede (o admin define; todos os líderes veem o progresso)
-- =====================================================================
create table if not exists public.network_goals (
  month text primary key check (month ~ '^[0-9]{4}-[0-9]{2}$'),
  metric text not null check (metric in ('visitantes','decisoes','reunioes','presenca_cultos')),
  target int not null check (target between 1 and 100000),
  created_by uuid not null default auth.uid() references public.profiles on delete cascade,
  created_at timestamptz not null default now()
);
alter table public.network_goals enable row level security;
drop policy if exists goals_read on public.network_goals;
create policy goals_read on public.network_goals for select to authenticated using (public.is_member());
drop policy if exists goals_admin on public.network_goals;
create policy goals_admin on public.network_goals for all to authenticated using (public.is_admin()) with check (public.is_admin());
grant select, insert, update, delete on public.network_goals to authenticated;
revoke all on public.network_goals from anon;

-- Totais da rede por mês (só números agregados; nada de nomes nem ofertas).
create or replace function public.network_totals(since date)
returns table (month text, visitantes bigint, decisoes bigint, reunioes bigint, presenca_cultos bigint)
language sql stable security definer set search_path = public as $$
  with m as (select to_char(day,'YYYY-MM') as month, sum(visitors) v, sum(decisions) d, count(*) r from public.meetings where day >= since group by 1),
       a as (select to_char(day,'YYYY-MM') as month, sum(total) t from public.attendance where day >= since group by 1)
  select coalesce(m.month,a.month), coalesce(m.v,0), coalesce(m.d,0), coalesce(m.r,0), coalesce(a.t,0)
  from m full join a on a.month = m.month
  where public.is_member()
$$;
revoke execute on function public.network_totals(date) from public, anon;
grant execute on function public.network_totals(date) to authenticated;

-- v7: mais opções de avatar (5 tons de pele, 6 cabelos, 8 roupas)
alter table public.profiles drop constraint if exists profiles_skin_check, add constraint profiles_skin_check check (skin between 0 and 4);
alter table public.profiles drop constraint if exists profiles_hair_check, add constraint profiles_hair_check check (hair between 0 and 5);
alter table public.profiles drop constraint if exists profiles_coat_check, add constraint profiles_coat_check check (coat between 0 and 7);

-- v8: um líder pode ter até 4 células (ex.: quarta e quinta), cada uma com seu dia
alter table public.cells drop constraint if exists cells_leader_id_key;
create index if not exists cells_leader_idx on public.cells(leader_id);
create or replace function public.cells_limit() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if (select count(*) from public.cells where leader_id = new.leader_id) >= 4 then
    raise exception 'Cada líder pode ter no máximo 4 células.';
  end if;
  return new;
end $$;
revoke execute on function public.cells_limit() from public, anon, authenticated;
drop trigger if exists cells_limit on public.cells;
create trigger cells_limit before insert on public.cells for each row execute function public.cells_limit();

-- v9: mapa ao vivo (posição dos líderes, mensagens entre líderes e canal privado em tempo real)
create table if not exists public.positions (
  user_id uuid primary key references public.profiles on delete cascade,
  x real not null, y real not null,
  updated_at timestamptz not null default now()
);
alter table public.positions enable row level security;
drop policy if exists positions_read on public.positions;
create policy positions_read on public.positions for select to authenticated using (public.is_member());
drop policy if exists positions_write on public.positions;
create policy positions_write on public.positions for insert to authenticated with check (user_id = auth.uid() and public.is_member());
drop policy if exists positions_update on public.positions;
create policy positions_update on public.positions for update to authenticated using (user_id = auth.uid()) with check (user_id = auth.uid());
revoke all on public.positions from anon;
grant select, insert, update on public.positions to authenticated;

create table if not exists public.dms (
  id uuid primary key default gen_random_uuid(),
  from_id uuid not null default auth.uid() references public.profiles on delete cascade,
  to_id uuid not null references public.profiles on delete cascade,
  body text not null check (char_length(body) between 1 and 300),
  created_at timestamptz not null default now(),
  read_at timestamptz
);
create index if not exists dms_to_idx on public.dms(to_id, created_at desc);
create index if not exists dms_from_idx on public.dms(from_id, created_at desc);
alter table public.dms enable row level security;
drop policy if exists dms_read on public.dms;
create policy dms_read on public.dms for select to authenticated using (from_id = auth.uid() or to_id = auth.uid());
drop policy if exists dms_send on public.dms;
create policy dms_send on public.dms for insert to authenticated with check (
  from_id = auth.uid() and public.is_member() and to_id <> auth.uid()
  and exists (select 1 from public.profiles t where t.id = to_id and t.role in ('leader','admin')));
drop policy if exists dms_mark on public.dms;
create policy dms_mark on public.dms for update to authenticated using (to_id = auth.uid()) with check (to_id = auth.uid());
revoke all on public.dms from anon;
grant select, insert on public.dms to authenticated;
grant update (read_at) on public.dms to authenticated;

drop policy if exists vila_live_read on realtime.messages;
create policy vila_live_read on realtime.messages for select to authenticated
  using (realtime.topic() = 'vila-mapa' and public.is_member());
drop policy if exists vila_live_send on realtime.messages;
create policy vila_live_send on realtime.messages for insert to authenticated
  with check (realtime.topic() = 'vila-mapa' and public.is_member());

-- v10: sexo do avatar (m = masculino, f = feminino)
alter table public.profiles add column if not exists sex text check (sex in ('m','f'));
grant update (name, skin, hair, coat, gear, sex) on public.profiles to authenticated;

-- v11: nível público, desafios criados por líderes e mentoria (desbloqueios por nível)
alter table public.profiles add column if not exists level smallint not null default 1 check (level between 1 and 999);
grant update (name, skin, hair, coat, gear, sex, level) on public.profiles to authenticated;
create table if not exists public.challenges (
  id uuid primary key default gen_random_uuid(),
  author_id uuid not null default auth.uid() references public.profiles on delete cascade,
  question text not null check (char_length(question) between 8 and 200),
  options text[] not null check (array_length(options,1) between 2 and 4),
  answer smallint not null check (answer between 0 and 3),
  ref text check (char_length(ref) <= 60),
  x real not null, y real not null,
  created_at timestamptz not null default now()
);
alter table public.challenges enable row level security;
drop policy if exists challenges_read on public.challenges;
create policy challenges_read on public.challenges for select to authenticated using (public.is_member());
drop policy if exists challenges_add on public.challenges;
create policy challenges_add on public.challenges for insert to authenticated with check (author_id = auth.uid() and public.is_member());
drop policy if exists challenges_del on public.challenges;
create policy challenges_del on public.challenges for delete to authenticated using (author_id = auth.uid() or public.is_admin());
revoke all on public.challenges from anon;
grant select, insert, delete on public.challenges to authenticated;
create table if not exists public.challenge_answers (
  challenge_id uuid not null references public.challenges on delete cascade,
  user_id uuid not null default auth.uid() references public.profiles on delete cascade,
  correct boolean not null,
  created_at timestamptz not null default now(),
  primary key (challenge_id, user_id)
);
alter table public.challenge_answers enable row level security;
drop policy if exists canswers_read on public.challenge_answers;
create policy canswers_read on public.challenge_answers for select to authenticated using (public.is_member());
drop policy if exists canswers_add on public.challenge_answers;
create policy canswers_add on public.challenge_answers for insert to authenticated with check (
  user_id = auth.uid() and public.is_member()
  and not exists (select 1 from public.challenges c where c.id = challenge_id and c.author_id = auth.uid()));
revoke all on public.challenge_answers from anon;
grant select, insert on public.challenge_answers to authenticated;
create table if not exists public.mentorships (
  mentee_id uuid primary key references public.profiles on delete cascade,
  mentor_id uuid not null default auth.uid() references public.profiles on delete cascade,
  base_level smallint not null default 1 check (base_level between 1 and 999),
  created_at timestamptz not null default now(),
  check (mentee_id <> mentor_id)
);
alter table public.mentorships enable row level security;
drop policy if exists mentor_read on public.mentorships;
create policy mentor_read on public.mentorships for select to authenticated using (public.is_member());
drop policy if exists mentor_add on public.mentorships;
create policy mentor_add on public.mentorships for insert to authenticated with check (
  mentor_id = auth.uid() and public.is_member()
  and (select level from public.profiles where id = auth.uid()) >= 110
  and (select count(*) from public.mentorships m where m.mentor_id = auth.uid()) < 3);
drop policy if exists mentor_del on public.mentorships;
create policy mentor_del on public.mentorships for delete to authenticated using (mentor_id = auth.uid() or public.is_admin());
revoke all on public.mentorships from anon;
grant select, insert, delete on public.mentorships to authenticated;

-- =====================================================================
-- VERSÃO 12 · Pessoas acompanhadas (membros e visitantes com telefone), presenças em células e cultos, contatos de acompanhamento
-- =====================================================================
create table if not exists public.pessoas (
  id uuid primary key default gen_random_uuid(),
  cell_id uuid references public.cells on delete set null,
  name text not null check (char_length(name) between 2 and 80),
  phone text check (char_length(phone) <= 30),
  phone_digits text generated always as (regexp_replace(coalesce(phone,''), '\D', '', 'g')) stored,
  bairro text check (char_length(bairro) <= 60),
  kind text not null default 'visitante' check (kind in ('visitante','frequentador','membro','lider_treinamento','lider')),
  accepted boolean not null default false,
  consent boolean not null default false,
  birthday date,
  source text not null default 'celula' check (source in ('celula','culto','evento','outro')),
  first_day date not null default current_date,
  notes text check (char_length(notes) <= 500),
  active boolean not null default true,
  created_by uuid not null default auth.uid() references public.profiles on delete cascade,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  check (phone is null or consent)
);
create index if not exists pessoas_cell on public.pessoas (cell_id);
create index if not exists pessoas_phone on public.pessoas (right(phone_digits, 8));

create table if not exists public.presences (
  id uuid primary key default gen_random_uuid(),
  pessoa_id uuid not null references public.pessoas on delete cascade,
  day date not null,
  kind text not null check (kind in ('celula','culto')),
  where_cell uuid references public.cells on delete set null,
  service text check (char_length(service) <= 80),
  created_by uuid not null default auth.uid() references public.profiles on delete cascade,
  created_at timestamptz not null default now(),
  check ((kind = 'celula' and where_cell is not null) or (kind = 'culto' and service is not null))
);
create unique index if not exists presences_once on public.presences (pessoa_id, day, kind, coalesce(where_cell::text, service));
create index if not exists presences_day on public.presences (day desc);

create table if not exists public.followups (
  id uuid primary key default gen_random_uuid(),
  pessoa_id uuid not null references public.pessoas on delete cascade,
  day date not null default current_date,
  kind text not null check (kind in ('whatsapp','ligacao','visita','oracao','convite')),
  note text check (char_length(note) <= 300),
  created_by uuid not null default auth.uid() references public.profiles on delete cascade,
  created_at timestamptz not null default now()
);
create index if not exists followups_pessoa on public.followups (pessoa_id, day desc);

-- Quem enxerga uma pessoa: admin, líder da célula dela, quem cadastrou e o líder de qualquer célula onde ela já esteve.
create or replace function public.can_see_pessoa(pid uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select public.is_admin() or exists(
    select 1 from public.pessoas p where p.id = pid and (p.created_by = auth.uid() or public.owns_cell(p.cell_id)))
  or exists(select 1 from public.presences pr join public.cells c on c.id = pr.where_cell
            where pr.pessoa_id = pid and c.leader_id = auth.uid())
$$;

alter table public.pessoas enable row level security;
alter table public.presences enable row level security;
alter table public.followups enable row level security;
drop policy if exists pessoas_read on public.pessoas;
create policy pessoas_read on public.pessoas for select to authenticated using (public.is_member() and public.can_see_pessoa(id));
drop policy if exists pessoas_insert on public.pessoas;
create policy pessoas_insert on public.pessoas for insert to authenticated
  with check (public.is_member() and created_by = auth.uid() and (cell_id is null or public.owns_cell(cell_id) or public.is_admin()));
drop policy if exists pessoas_update on public.pessoas;
create policy pessoas_update on public.pessoas for update to authenticated
  using (public.is_admin() or public.owns_cell(cell_id) or created_by = auth.uid())
  with check (public.is_admin() or cell_id is null or public.owns_cell(cell_id));
drop policy if exists pessoas_delete on public.pessoas;
create policy pessoas_delete on public.pessoas for delete to authenticated using (public.is_admin() or public.owns_cell(cell_id));
grant select, insert, update, delete on public.pessoas to authenticated;

drop policy if exists presences_read on public.presences;
create policy presences_read on public.presences for select to authenticated using (public.is_member() and public.can_see_pessoa(pessoa_id));
drop policy if exists presences_insert on public.presences;
create policy presences_insert on public.presences for insert to authenticated
  with check (public.is_member() and created_by = auth.uid() and (
    public.is_admin()
    or (kind = 'celula' and public.owns_cell(where_cell))
    or (kind = 'culto' and public.can_see_pessoa(pessoa_id))));
drop policy if exists presences_delete on public.presences;
create policy presences_delete on public.presences for delete to authenticated using (public.is_admin() or created_by = auth.uid());
grant select, insert, delete on public.presences to authenticated;

drop policy if exists followups_read on public.followups;
create policy followups_read on public.followups for select to authenticated using (public.is_member() and public.can_see_pessoa(pessoa_id));
drop policy if exists followups_insert on public.followups;
create policy followups_insert on public.followups for insert to authenticated
  with check (public.is_member() and created_by = auth.uid() and public.can_see_pessoa(pessoa_id));
drop policy if exists followups_delete on public.followups;
create policy followups_delete on public.followups for delete to authenticated using (public.is_admin() or created_by = auth.uid());
grant select, insert, delete on public.followups to authenticated;

-- Busca pelo telefone (para marcar presença de alguém que já frequenta outra célula, sem expor a lista inteira).
create or replace function public.find_pessoa_by_phone(q text)
returns table (id uuid, name text, bairro text, cell_name text)
language sql stable security definer set search_path = public as $$
  select p.id, split_part(p.name, ' ', 1) || case when position(' ' in p.name) > 0 then ' ' || left(split_part(p.name, ' ', 2), 1) || '.' else '' end,
         p.bairro, c.name
  from public.pessoas p left join public.cells c on c.id = p.cell_id
  where public.is_member() and char_length(regexp_replace(q, '\D', '', 'g')) >= 8
    and right(p.phone_digits, 8) = right(regexp_replace(q, '\D', '', 'g'), 8)
  limit 3
$$;
revoke all on function public.find_pessoa_by_phone(text) from public, anon;
grant execute on function public.find_pessoa_by_phone(text) to authenticated;

create or replace function public.touch_pessoa() returns trigger language plpgsql set search_path = public as $$
begin new.updated_at = now(); return new; end $$;
drop trigger if exists pessoas_touch on public.pessoas;
create trigger pessoas_touch before update on public.pessoas for each row execute function public.touch_pessoa();

-- Traz os visitantes já registrados nas reuniões para o novo cadastro (roda uma vez; não duplica).
insert into public.pessoas (id, cell_id, name, phone, bairro, kind, accepted, consent, source, first_day, notes, created_by, created_at)
select v.id, v.cell_id, v.name, case when v.consent then v.phone end, v.bairro,
       case when v.status = 'integrado' then 'frequentador' else 'visitante' end,
       v.accepted, v.consent, 'celula', m.day, v.prayer, v.created_by, v.created_at
from public.visitors v join public.meetings m on m.id = v.meeting_id
where not exists (select 1 from public.pessoas p where p.id = v.id);
insert into public.presences (pessoa_id, day, kind, where_cell, created_by)
select v.id, m.day, 'celula', v.cell_id, v.created_by
from public.visitors v join public.meetings m on m.id = v.meeting_id
where exists (select 1 from public.pessoas p where p.id = v.id)
on conflict do nothing;
revoke all on function public.can_see_pessoa(uuid) from public, anon;
grant execute on function public.can_see_pessoa(uuid) to authenticated;


-- v13: patentes (Revisão de Vidas), realocar e semear célula, temas e dinâmicas por reunião
alter table public.pessoas add column if not exists revisao date;
create table if not exists public.cell_private (
  cell_id uuid primary key references public.cells on delete cascade,
  endereco text check (char_length(endereco) <= 160),
  updated_at timestamptz not null default now()
);
alter table public.cell_private enable row level security;
drop policy if exists cell_private_rw on public.cell_private;
create policy cell_private_rw on public.cell_private for all to authenticated
  using (public.is_admin() or public.owns_cell(cell_id)) with check (public.is_admin() or public.owns_cell(cell_id));
create table if not exists public.cell_themes (
  id uuid primary key default gen_random_uuid(),
  cell_id uuid not null references public.cells on delete cascade,
  day date not null default current_date,
  tema text not null check (char_length(tema) between 2 and 120),
  dinamica text check (char_length(dinamica) <= 2000),
  created_by uuid not null default auth.uid() references public.profiles on delete cascade,
  created_at timestamptz not null default now(),
  unique (cell_id, day)
);
alter table public.cell_themes enable row level security;
drop policy if exists cell_themes_read on public.cell_themes;
create policy cell_themes_read on public.cell_themes for select to authenticated using (public.is_admin() or public.owns_cell(cell_id));
drop policy if exists cell_themes_write on public.cell_themes;
create policy cell_themes_write on public.cell_themes for insert to authenticated with check (public.is_admin() or public.owns_cell(cell_id));
drop policy if exists cell_themes_update on public.cell_themes;
create policy cell_themes_update on public.cell_themes for update to authenticated using (public.is_admin() or public.owns_cell(cell_id)) with check (public.is_admin() or public.owns_cell(cell_id));
drop policy if exists cell_themes_delete on public.cell_themes;
create policy cell_themes_delete on public.cell_themes for delete to authenticated using (public.is_admin() or public.owns_cell(cell_id));
create or replace function public.semear_celula(c uuid, novo uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not (public.is_admin() or public.owns_cell(c)) then raise exception 'Somente o líder da célula ou o administrador'; end if;
  if not exists (select 1 from public.profiles where id = novo and role in ('leader','admin')) then raise exception 'O novo líder precisa ter acesso de líder aprovado'; end if;
  if (select count(*) from public.cells where leader_id = novo) >= 4 then raise exception 'Esse líder já tem 4 células'; end if;
  update public.cells set leader_id = novo where id = c;
end $$;
revoke execute on function public.semear_celula(uuid, uuid) from public, anon;
grant execute on function public.semear_celula(uuid, uuid) to authenticated;

-- v14: cargo na célula (co-líder / LT), vínculo da pessoa com a conta do jogo e patente pública de cada jogador
alter table public.pessoas add column if not exists cargo text check (cargo in ('colider','lt'));
alter table public.pessoas add column if not exists profile_id uuid references public.profiles on delete set null;
create index if not exists pessoas_profile on public.pessoas (profile_id) where profile_id is not null;
create or replace function public.patentes() returns table(user_id uuid, patente text, cell_name text)
language sql stable security definer set search_path = public as $$
  with lk as (
    select x.profile_id uid, c.name cname,
      case when x.kind = 'lider' then 5
           when x.cargo = 'colider' then 4
           when (x.revisao is not null or x.kind = 'lider_treinamento' or x.cargo = 'lt')
                and (select count(distinct floor((current_date - pr.day) / 7)) from public.presences pr
                     where pr.pessoa_id = x.id and pr.kind = 'culto' and pr.day >= current_date - 56) >= 6 then 4
           when x.revisao is not null or x.kind = 'lider_treinamento' or x.cargo = 'lt' then 3
           when x.accepted or x.kind = 'membro' then 2 else 1 end r
    from public.pessoas x left join public.cells c on c.id = x.cell_id
    where x.profile_id is not null and x.active
  )
  select p.id,
    case when exists (select 1 from public.cells c where c.leader_id = p.id) then 'lider'
         else case coalesce((select max(r) from lk where lk.uid = p.id), 1)
              when 5 then 'lider' when 4 then 'colider' when 3 then 'lt' when 2 then 'membro' else 'visitante' end end,
    coalesce((select string_agg(c.name, ', ') from public.cells c where c.leader_id = p.id),
             (select cname from lk where lk.uid = p.id order by r desc limit 1))
  from public.profiles p
  where public.is_member() and p.role in ('leader','admin');
$$;
revoke execute on function public.patentes() from public, anon;
grant execute on function public.patentes() to authenticated;

-- v15: o campo gear também guarda dados públicos leves (casa da célula, recordes, telão da igreja); limite de 400 para 4000 caracteres
alter table public.profiles drop constraint if exists profiles_gear_check;
alter table public.profiles add constraint profiles_gear_check check (char_length(gear) <= 4000);

-- v16: discípulos (jogadores sem célula) entram no jogo, aparecem no mapa e pedem para abrir célula; o admin aprova
alter table public.profiles drop constraint if exists profiles_role_check;
alter table public.profiles add constraint profiles_role_check check (role in ('pending','disciple','leader','admin','blocked'));
create or replace function public.is_player() returns boolean
language sql stable security definer set search_path = public as $$
  select exists(select 1 from public.profiles where id = auth.uid() and role in ('disciple','leader','admin'))
$$;
revoke execute on function public.is_player() from public, anon;
grant execute on function public.is_player() to authenticated;
create or replace function public.set_role(target uuid, new_role text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not public.is_admin() then raise exception 'Somente administradores'; end if;
  if new_role not in ('pending','disciple','leader','admin','blocked') then raise exception 'Papel inválido'; end if;
  if target = auth.uid() and new_role <> 'admin' then raise exception 'Você não pode remover o próprio acesso de administrador'; end if;
  update public.profiles set role = new_role where id = target;
end $$;
revoke all on function public.set_role(uuid, text) from public, anon;
grant execute on function public.set_role(uuid, text) to authenticated;

drop policy if exists profiles_read on public.profiles;
create policy profiles_read on public.profiles for select to authenticated using (id = auth.uid() or public.is_player());
drop policy if exists cells_read on public.cells;
create policy cells_read on public.cells for select to authenticated using (public.is_player());
drop policy if exists positions_read on public.positions;
create policy positions_read on public.positions for select to authenticated using (public.is_player());
drop policy if exists positions_write on public.positions;
create policy positions_write on public.positions for insert to authenticated with check (user_id = auth.uid() and public.is_player());
drop policy if exists messages_insert on public.messages;
create policy messages_insert on public.messages for insert to authenticated
  with check (public.is_player() and from_id = auth.uid() and not public.owns_cell(cell_id) and read_at is null);
drop policy if exists dms_send on public.dms;
create policy dms_send on public.dms for insert to authenticated with check (
  from_id = auth.uid() and public.is_player() and to_id <> auth.uid()
  and exists (select 1 from public.profiles t where t.id = to_id and t.role in ('disciple','leader','admin')));
drop policy if exists vila_live_read on realtime.messages;
create policy vila_live_read on realtime.messages for select to authenticated
  using (realtime.topic() = 'vila-mapa' and public.is_player());
drop policy if exists vila_live_send on realtime.messages;
create policy vila_live_send on realtime.messages for insert to authenticated
  with check (realtime.topic() = 'vila-mapa' and public.is_player());
drop policy if exists challenges_read on public.challenges;
create policy challenges_read on public.challenges for select to authenticated using (public.is_player());
drop policy if exists challenges_add on public.challenges;
create policy challenges_add on public.challenges for insert to authenticated with check (author_id = auth.uid() and public.is_player());
drop policy if exists canswers_read on public.challenge_answers;
create policy canswers_read on public.challenge_answers for select to authenticated using (public.is_player());
drop policy if exists canswers_add on public.challenge_answers;
create policy canswers_add on public.challenge_answers for insert to authenticated with check (
  user_id = auth.uid() and public.is_player()
  and not exists (select 1 from public.challenges c where c.id = challenge_id and c.author_id = auth.uid()));
drop policy if exists mentor_read on public.mentorships;
create policy mentor_read on public.mentorships for select to authenticated using (public.is_player());
drop policy if exists goals_read on public.network_goals;
create policy goals_read on public.network_goals for select to authenticated using (public.is_player());
create or replace function public.meeting_stats_rows()
returns table (id uuid, cell_id uuid, day date, present int, visitors int, decisions int, perfect boolean)
language sql stable security definer set search_path = public as $$
  select m.id, m.cell_id, m.day, m.present, m.visitors, m.decisions,
         (m.decisions >= 1 and m.present >= 7 and m.visitors >= 1 and m.offering >= 10)
  from public.meetings m where public.is_player()
$$;
create or replace function public.network_totals(since date)
returns table (month text, visitantes bigint, decisoes bigint, reunioes bigint, presenca_cultos bigint)
language sql stable security definer set search_path = public as $$
  with m as (select to_char(day,'YYYY-MM') as month, sum(visitors) v, sum(decisions) d, count(*) r from public.meetings where day >= since group by 1),
       a as (select to_char(day,'YYYY-MM') as month, sum(total) t from public.attendance where day >= since group by 1)
  select coalesce(m.month,a.month), coalesce(m.v,0), coalesce(m.d,0), coalesce(m.r,0), coalesce(a.t,0)
  from m full join a on a.month = m.month
  where public.is_player()
$$;
create or replace function public.patentes() returns table(user_id uuid, patente text, cell_name text)
language sql stable security definer set search_path = public as $$
  with lk as (
    select x.profile_id uid, c.name cname,
      case when x.kind = 'lider' then 5
           when x.cargo = 'colider' then 4
           when (x.revisao is not null or x.kind = 'lider_treinamento' or x.cargo = 'lt')
                and (select count(distinct floor((current_date - pr.day) / 7)) from public.presences pr
                     where pr.pessoa_id = x.id and pr.kind = 'culto' and pr.day >= current_date - 56) >= 6 then 4
           when x.revisao is not null or x.kind = 'lider_treinamento' or x.cargo = 'lt' then 3
           when x.accepted or x.kind = 'membro' then 2 else 1 end r
    from public.pessoas x left join public.cells c on c.id = x.cell_id
    where x.profile_id is not null and x.active
  )
  select p.id,
    case when exists (select 1 from public.cells c where c.leader_id = p.id) then 'lider'
         else case coalesce((select max(r) from lk where lk.uid = p.id), 1)
              when 5 then 'lider' when 4 then 'colider' when 3 then 'lt' when 2 then 'membro' else 'visitante' end end,
    coalesce((select string_agg(c.name, ', ') from public.cells c where c.leader_id = p.id),
             (select cname from lk where lk.uid = p.id order by r desc limit 1))
  from public.profiles p
  where public.is_player() and p.role in ('disciple','leader','admin');
$$;

create table if not exists public.cell_requests (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references public.profiles on delete cascade,
  name text not null check (char_length(name) between 2 and 80),
  bairro text not null check (char_length(bairro) between 2 and 80),
  weekday smallint not null check (weekday between 0 and 6),
  hour text not null check (hour ~ '^[0-2][0-9]:[0-5][0-9]$'),
  note text check (char_length(note) <= 300),
  status text not null default 'pendente' check (status in ('pendente','aprovado','recusado')),
  created_at timestamptz not null default now(),
  decided_at timestamptz
);
create unique index if not exists cell_requests_one_open on public.cell_requests (user_id) where status = 'pendente';
alter table public.cell_requests enable row level security;
drop policy if exists creq_read on public.cell_requests;
create policy creq_read on public.cell_requests for select to authenticated using (user_id = auth.uid() or public.is_admin());
drop policy if exists creq_add on public.cell_requests;
create policy creq_add on public.cell_requests for insert to authenticated with check (user_id = auth.uid() and status = 'pendente' and public.is_player());
drop policy if exists creq_del on public.cell_requests;
create policy creq_del on public.cell_requests for delete to authenticated using ((user_id = auth.uid() and status = 'pendente') or public.is_admin());
revoke all on public.cell_requests from anon;
grant select, insert, delete on public.cell_requests to authenticated;
create or replace function public.decide_cell_request(req uuid, ok boolean) returns void
language plpgsql security definer set search_path = public as $$
declare r public.cell_requests;
begin
  if not public.is_admin() then raise exception 'Somente administradores'; end if;
  select * into r from public.cell_requests where id = req and status = 'pendente' for update;
  if not found then raise exception 'Pedido não encontrado ou já decidido'; end if;
  if ok then
    update public.profiles set role = 'leader' where id = r.user_id and role in ('disciple','pending');
    insert into public.cells (leader_id, name, bairro, weekday, hour) values (r.user_id, r.name, r.bairro, r.weekday, r.hour);
  end if;
  update public.cell_requests set status = case when ok then 'aprovado' else 'recusado' end, decided_at = now() where id = req;
end $$;
revoke execute on function public.decide_cell_request(uuid, boolean) from public, anon;
grant execute on function public.decide_cell_request(uuid, boolean) to authenticated;

-- v17: relatório semanal de cada célula visível para quem também é líder de célula (e admin)
create or replace function public.cell_report(c uuid)
returns table(day date, present int, visitors int, decisions int, offering numeric)
language sql stable security definer set search_path = public as $$
  select m.day, m.present, m.visitors, m.decisions, coalesce(m.offering,0)::numeric
  from public.meetings m
  where m.cell_id = c
    and (public.is_admin() or exists (select 1 from public.cells x where x.leader_id = auth.uid()))
  order by m.day desc
  limit 12
$$;
revoke execute on function public.cell_report(uuid) from public, anon;
grant execute on function public.cell_report(uuid) to authenticated;

-- v18: reativação pelo admin (fome/inatividade)
alter table public.profiles add column if not exists revive_at timestamptz;
create or replace function public.admin_revive(target uuid)
returns void language plpgsql security definer set search_path = public as $$
begin
  if not public.is_admin() then raise exception 'Somente administradores'; end if;
  update public.profiles set revive_at = now() where id = target;
end $$;
revoke execute on function public.admin_revive(uuid) from public, anon;
grant execute on function public.admin_revive(uuid) to authenticated;

-- v19: avisos no celular (Web Push) do Zap da Vila. A função de borda "push" gera o par VAPID na primeira chamada
-- e guarda em push_vapid (sem acesso para anon/authenticated); cada aparelho registra sua inscrição em push_subs.
create table if not exists public.push_subs (
  endpoint text primary key,
  user_id uuid not null default auth.uid() references public.profiles on delete cascade,
  p256dh text not null,
  auth text not null,
  created_at timestamptz not null default now()
);
create index if not exists push_subs_user_idx on public.push_subs(user_id);
alter table public.push_subs enable row level security;
drop policy if exists push_subs_own_select on public.push_subs;
create policy push_subs_own_select on public.push_subs for select to authenticated using (user_id = auth.uid());
drop policy if exists push_subs_own_insert on public.push_subs;
create policy push_subs_own_insert on public.push_subs for insert to authenticated with check (user_id = auth.uid() and public.is_player());
drop policy if exists push_subs_own_update on public.push_subs;
create policy push_subs_own_update on public.push_subs for update to authenticated using (user_id = auth.uid()) with check (user_id = auth.uid());
drop policy if exists push_subs_own_delete on public.push_subs;
create policy push_subs_own_delete on public.push_subs for delete to authenticated using (user_id = auth.uid());
create table if not exists public.push_vapid (
  id int primary key default 1 check (id = 1),
  public_key text not null,
  private_key text not null,
  created_at timestamptz not null default now()
);
alter table public.push_vapid enable row level security;
revoke all on public.push_vapid from anon, authenticated;

-- v20: lembretes agendados no celular (dia da célula às 8h; relatório pendente às 22h do dia e depois 9h, 14h e 20h até preencher).
-- pg_cron chama a função de borda "push" de hora em hora com uma chave interna (push_cron.secret, sem acesso público).
create extension if not exists pg_net;
create extension if not exists pg_cron;
create table if not exists public.push_cron (
  id int primary key default 1 check (id = 1),
  secret text not null default encode(extensions.gen_random_bytes(24), 'hex')
);
alter table public.push_cron enable row level security;
revoke all on public.push_cron from anon, authenticated;
insert into public.push_cron (id) values (1) on conflict do nothing;
create table if not exists public.push_log (k text primary key, sent_at timestamptz not null default now());
alter table public.push_log enable row level security;
revoke all on public.push_log from anon, authenticated;
create or replace function public.push_cron_tick() returns bigint
language sql security definer set search_path = public as $$
  select net.http_post(
    url := 'https://tyxunpswfzolqypfbggs.supabase.co/functions/v1/push',
    headers := jsonb_build_object('Content-Type', 'application/json',
      'Authorization', 'Bearer ' || '<CHAVE ANON PÚBLICA DO config.js>',
      'x-cron-secret', (select secret from public.push_cron where id = 1)),
    body := '{"action":"cron"}'::jsonb, timeout_milliseconds := 20000);
$$;
revoke execute on function public.push_cron_tick() from public, anon, authenticated;
-- select cron.schedule('vila-push-lembretes', '2 * * * *', 'select public.push_cron_tick()');

-- v21: jogos de CRB e CSA (Estádio Rei Pelé). A função de borda "jogos" grava aqui; o agendador chama de 2 em 2 minutos
-- (fora de jogo ela só sincroniza a cada 3 horas). Leitura para jogadores.
create table if not exists public.matches (
  id text primary key, team text not null, home text not null, away text not null,
  home_score int, away_score int, kickoff timestamptz not null, league text, venue text,
  state text not null default 'pre' check (state in ('pre','in','post')), detail text, src text,
  updated_at timestamptz not null default now()
);
create index if not exists matches_kickoff_idx on public.matches(kickoff);
alter table public.matches enable row level security;
drop policy if exists matches_read on public.matches;
create policy matches_read on public.matches for select to authenticated using (public.is_player());
create table if not exists public.jogos_sync (id int primary key default 1 check (id = 1), last_full timestamptz);
alter table public.jogos_sync enable row level security;
revoke all on public.jogos_sync from anon, authenticated;
insert into public.jogos_sync (id) values (1) on conflict do nothing;
-- public.jogos_tick() igual a push_cron_tick(), apontando para /functions/v1/jogos;
-- select cron.schedule('vila-jogos', '*/2 * * * *', 'select public.jogos_tick()');

-- v22: lojas parceiras dos shoppings (editadas só pelo administrador no jogo; geram 2 outdoors cada).
create table if not exists public.stores (
  id uuid primary key default gen_random_uuid(),
  name text not null check (char_length(name) between 2 and 60),
  segment text check (char_length(segment) <= 40),
  ig text not null check (ig ~ '^[A-Za-z0-9._]{1,30}$'),
  logo text check (char_length(logo) <= 200000),
  col text not null default '#2f6fb0',
  bg text not null default '#ffffff',
  mall_id text,
  slot int check (slot between 0 and 9),
  created_by uuid default auth.uid() references public.profiles on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
alter table public.stores enable row level security;
drop policy if exists stores_read on public.stores;
create policy stores_read on public.stores for select to authenticated using (public.is_player());
drop policy if exists stores_admin_ins on public.stores;
create policy stores_admin_ins on public.stores for insert to authenticated with check (public.is_admin());
drop policy if exists stores_admin_upd on public.stores;
create policy stores_admin_upd on public.stores for update to authenticated using (public.is_admin()) with check (public.is_admin());
drop policy if exists stores_admin_del on public.stores;
create policy stores_admin_del on public.stores for delete to authenticated using (public.is_admin());

-- =====================================================================
-- VERSÃO 23 · Itens escondidos nos estabelecimentos (quem pegar primeiro leva)
-- =====================================================================
create table if not exists public.hidden_claims (
  key text primary key check (length(key) between 3 and 40),
  user_id uuid not null default auth.uid() references public.profiles on delete cascade,
  name text check (length(name) <= 80),
  claimed_at timestamptz not null default now()
);
alter table public.hidden_claims enable row level security;
drop policy if exists hidden_read on public.hidden_claims;
create policy hidden_read on public.hidden_claims for select to authenticated using (true);
drop policy if exists hidden_take on public.hidden_claims;
create policy hidden_take on public.hidden_claims for insert to authenticated with check (user_id = (select auth.uid()));
grant select, insert on public.hidden_claims to authenticated;

-- =====================================================================
-- VERSÃO 24 · Mercado de armaduras entre jogadores (vender, trocar, semear)
-- =====================================================================
create table if not exists public.gear_offers (
  id uuid primary key default gen_random_uuid(),
  kind text not null check (kind in ('sale','gift','swap')),
  seller uuid not null default auth.uid() references public.profiles on delete cascade,
  seller_name text check (length(seller_name) <= 80),
  to_id uuid references public.profiles on delete cascade,
  item_id text not null check (length(item_id) <= 40),
  price int not null default 0 check (price between 0 and 1000000),
  want_id text check (length(want_id) <= 40),
  status text not null default 'open' check (status in ('open','done','cancel')),
  buyer uuid references public.profiles on delete set null,
  buyer_name text check (length(buyer_name) <= 80),
  collected boolean not null default false,
  created_at timestamptz not null default now(),
  done_at timestamptz
);
create index if not exists gear_offers_open on public.gear_offers (status, created_at desc);
alter table public.gear_offers enable row level security;
drop policy if exists go_read on public.gear_offers;
create policy go_read on public.gear_offers for select to authenticated
  using (status = 'open' and to_id is null or seller = (select auth.uid()) or to_id = (select auth.uid()) or buyer = (select auth.uid()));
drop policy if exists go_insert on public.gear_offers;
create policy go_insert on public.gear_offers for insert to authenticated
  with check (seller = (select auth.uid()) and status = 'open' and buyer is null and collected = false);
grant select, insert on public.gear_offers to authenticated;
-- gear_take / gear_cancel / gear_collect: funções security definer (ver migração v24_gear_offers)

-- =====================================================================
-- VERSÃO 25 · App Equipe Evolução Gestão: papéis membro e visitante cadastram visitantes
-- =====================================================================
alter table public.profiles drop constraint if exists profiles_role_check;
alter table public.profiles add constraint profiles_role_check check (role in ('pending','visitor','member','disciple','leader','admin','blocked'));
-- is_player(), set_role(), pessoas_read/pessoas_insert, dms_send e find_pessoa_by_phone passam a aceitar 'visitor' e 'member' (ver migrações v25 e v25b)

-- =====================================================================
-- VERSÃO 26 · Discipulado (Missionário Luiz e Missionária Maiara › 12 › 144 › 1.728), identificado pelo e-mail
-- =====================================================================
-- tabelas disc_principals e discipulado, funções my_email, is_principal, my_disc, disc_visible, disc_who e políticas: ver migração v26_discipulado

-- VERSÃO 27 · e-mail na ficha da pessoa (identifica a mesma pessoa no jogo e na Gestão)
alter table public.pessoas add column if not exists email text check (email is null or (email = lower(trim(email)) and length(email) between 5 and 120));
create index if not exists pessoas_email on public.pessoas (email) where email is not null;

-- v28_disc_auto_approve_and_move (autorizado pelo administrador em 2026-12-10)
-- * Conta pendente cujo e-mail de LOGIN (auth.users) está na árvore de discipulado vira 'disciple'
--   (no cadastro da conta, ao entrar na árvore, e uma vez para quem já estava pendente).
-- * trg_disc_no_cycle: realocação não pode pôr alguém abaixo dele mesmo ou de um descendente.
--   Funções: disc_profile_autoapprove, disc_entry_autoapprove, disc_no_cycle.

-- v29_pessoas_care_next: ficha da pessoa ganha "Quem acompanha" e "Próximo passo combinado"
-- alter table public.pessoas add column care_by text (<=80), add column next_step text (<=160)

-- v30_seen_tracking: profiles.seen_gest / seen_game + rpc touch_seen(app) (o próprio usuário marca o último acesso)
-- Edge function "push" v3 (código em supabase/functions/push/index.ts): relatório de supervisão
-- segunda e sexta às 8h (Maceió) para admin e líderes principais; mensagens enviadas pela Gestão abrem a Gestão.

-- v31_cell_close_requests: cells.closed_at/closed_reason/closed_by (fechamento sem apagar histórico);
-- cell_requests.kind ('abrir'|'fechar') + cell_id; só admin fecha/reabre/apaga (trigger cells_guard_close,
-- policy cells_delete, rpc reopen_cell); decide_cell_request trata 'fechar'. Push "creq" avisa os admins.

-- v32_disc_official_name: ao criar conta com e-mail da árvore, o perfil recebe o nome oficial cadastrado
-- pelo líder e já entra aprovado como discípulo (disc_profile_autoapprove). Gestão: botão "Primeiro acesso".

-- v33_profile_private_phone: tabela profile_private (id, phone) — leitura só da própria pessoa e do admin;
-- handle_new_user grava o telefone opcional do cadastro (raw_user_meta_data.phone).

-- v34_leader_requests: leader_requests (pedido de liderança na Gestão), rpc leader_options() e
-- decide_leader_request(req, ok, leader, principals); e-mail em disc_principals entra como admin
-- (disc_profile_autoapprove + trigger principal_make_admin). Push "lreq" avisa admin e líderes principais.

-- v35_desafios: desafios (disc_id, tipo domingo|terca|arena|evento|parceiro|celulas|revisao, period YYYY-MM ou YYYY-Tn,
-- label = nome do evento, target) — lança só o líder direto (can_set_desafio) ou o líder principal; e desafio_resultados
-- (disc_id, tipo, month, label, value) — cada um lança o próprio. Leitura: disc_visible (eu e a rede abaixo de mim).
-- O resultado de um desafio = soma dos resultados da pessoa e de toda a rede abaixo dela no período.

-- v36_desafios_por_culto: desafios sem período (unique disc_id,tipo,label): cultos valem para cada culto, Parceiro por mês,
-- eventos/Revisão quando acontecem, células = total acumulado de células abertas (contado das células, sem lançamento).
-- desafio_resultados.month virou occasion: data do culto/Revisão (YYYY-MM-DD), mês do Parceiro (YYYY-MM) ou '' (evento).
-- Relatórios (Gestão): apresentação mensal gerada no aparelho — PowerPoint (pptxgenjs) e Excel (xlsx) carregados do jsDelivr só na hora de baixar; sem tabela nova.

-- v37_casais: discipulado.spouse (ligação nos dois sentidos via rpc set_spouse(a,b)); disc_can_edit(d);
--   can_set_desafio aceita o líder de qualquer um dos cônjuges.
-- v38_casal_compartilhado: my_spouse(); disc_visible inclui a equipe do cônjuge; desafio_resultados pode ser
--   gravado no registro do cônjuge. O app grava desafio e resultado do casal num registro só (o menor id dos dois).

-- v39_coiguais: disc_groups (nome que os coiguais veem como líderes, slug do link gestao/?coiguais=slug);
--   discipulado.grp marca o topo de um coigual; leader_requests.to_group; leader_options devolve grp (do topo);
--   decide_leader_request(req, ok, leader, principals, grp); disc_who mostra o nome do grupo no lugar dos líderes principais.

-- v40_church_config: telão da igreja (live, louvor, eventos) numa tabela própria, só o admin grava, todos leem.
--   Antes ficava no gear do perfil do admin e era apagado quando outro aparelho salvava o perfil com cópia antiga.
-- v41_live_fixa: transmissão fixa no canal Sara Sede Alagoas (código e banco); ninguém grava a chave 'live'.

-- v42_admin_progress: rpc admin_progress() (só admin) devolve o progresso de cada jogador para o módulo
--   "🧪 Experiência do jogador". Modo teste do jogo (?teste=1) roda 100% local, sem Supabase.

-- v43_disc_birthday: discipulado.birthday (aniversário opcional na ficha do discípulo) para o bloco Aniversariantes da Gestão.

-- v44_import_pessoas (2026-12-25): membros já cadastrados (discipulado + contas aprovadas)
-- entram na lista de Pessoas da Gestão, sem duplicar (e-mail / conta). Novo discípulo
-- cadastrado na árvore entra sozinho em Pessoas (trigger disc_to_pessoa).
-- Funções: public.pessoa_from_member(...) [sem acesso para anon/authenticated], public.trg_disc_to_pessoa()

-- v45_birthday_signup (2026-12-25): data de nascimento pedida no cadastro (metadata 'birthday'),
-- guardada em profile_private.birthday (protegida: só o dono e o admin leem). Trigger pp_birthday_sync
-- copia a data para pessoas.birthday e discipulado.birthday (aniversariantes do Painel).

-- v46_discipulado_individual (2026-12-25): DI no Gestão. di_slots (horários semanais do líder: dia, hora,
-- duração, para todos/homens/mulheres, local) e di_bookings (DI marcado, respostas do questionário em
-- answers jsonb, anotação do líder). RLS: discípulo vê/cancela só o seu; líder (host) e admin veem tudo.
-- rpc di_busy(de, até) devolve só horários ocupados (sem nomes nem respostas). Trigger di_guard.

-- v47_di_privacy_and_d360 (2026-12-25)
-- DI: anotação do líder saiu de di_bookings.host_note para di_notes (RLS: só quem escreveu lê).
-- Discípulo 360°: d360_settings (aba liberada para a equipe? padrão: não), d360_consent (aceite + data),
-- d360_checkins (1 por semana, editável), d360_daily (encontro diário), d360_tasks, d360_replies.
-- Leitura: d360_can_read(p) = o próprio, o líder direto pela árvore e os líderes principais (fora dos coiguais).
-- Escrita só com aceite e com a aba liberada (d360_open(); o admin sempre pode).

-- v48_disc_root_principal (2026-12-25): discipulado.root = registro próprio do líder principal (admin),
-- só para lançar os próprios resultados de desafio; o app não mostra esse registro como discípulo.
-- Também restaurou is_principal() ao texto original da v26.

-- v49/v50 Parceiro de Deus com comprovante (2026-12-26): pdd_gifts (um lançamento por oferta: valor,
-- forma pix/cartao/dinheiro, comprovante obrigatório no Pix e no cartão, valor informado e conferência
-- pela leitura do comprovante). Arquivos no bucket privado 'pdd' (pasta = id de quem enviou); leem o dono
-- e os líderes principais. O total do mês vira o resultado 'parceiro' em desafio_resultados.

-- v51_d360_jornada_28_dias (2026-12-26): teste "O que está me travando?" e jornada de 28 dias na aba 360°.
-- d360_tests (respostas, atividades feitas, alerta r=risco de vida / i=não está seguro), d360_chat (conversa com
-- a IA, gravada só pela Edge Function d360ia), d360_ai_key (chave do Gemini, sem acesso pelo app) e d360_settings.ai.
-- Leitura pela mesma regra d360_can_read. O discípulo não apaga o próprio alerta (trigger d360_keep_flag);
-- quem libera é o líder, por d360_clear_flag(p). d360_set_ai_key(p) é só do administrador.

-- Edge Function d360aviso (2026-12-26): sinal vermelho do 360° avisa o celular do líder direto e dos principais,
-- com texto sem nome nem motivo. Usa push_vapid/push_subs/push_log; não altera a função push do jogo.

-- 2026-12-26: assistente de IA do 360° retirado do app. Decisão do Luiz: o que o discípulo escreve fica só no aplicativo;
-- não ligar IA externa ao 360°. d360_chat, d360_ai_key e d360_settings.ai ficaram sem uso.

-- v52_d360_perguntas_ao_lider (2026-12-26): d360_asks, perguntas da jornada ao líder, com resposta no app.
-- Leitura por d360_can_read. O trigger d360_ask_guard só deixa o discípulo perguntar (10 por dia) e marcar como lida,
-- e só deixa quem cuida responder. d360aviso também avisa pergunta (líder direto) e resposta (discípulo).

-- v51_livro_dos_sonhos (2026-12-27, aplicada): dream_books (um registro por pessoa, ano e área; RLS só o dono)
-- e bucket privado 'sonhos' para as imagens (pasta = id do dono; só o dono lê).
