-- Yalnızca yeni YNKP projesinde çalıştırın.
create table if not exists public.ynkp_meetings (
 id uuid primary key, day date not null unique, status text not null default 'running',
 created_at timestamptz not null default now(), brief jsonb, error text
);
create table if not exists public.ynkp_messages (
 id bigint generated always as identity primary key,
 meeting_id uuid not null references public.ynkp_meetings(id), agent text not null,
 body text not null, sources jsonb not null default '[]', created_at timestamptz not null default now()
);
create table if not exists public.ynkp_tasks (
 id bigint generated always as identity primary key,
 meeting_id uuid not null references public.ynkp_meetings(id), owner text not null,
 title text not null, due_date text not null, status text not null default 'proposed',
 requires_approval boolean not null default true
);
create table if not exists public.ynkp_usage (
 id uuid primary key, day date not null, agent text not null,
 reserved numeric not null check(reserved>=0), charged numeric check(charged>=0),
 created_at timestamptz not null default now()
);
create table if not exists public.ynkp_notes (
 id bigint generated always as identity primary key,
 body text not null, created_at timestamptz not null default now()
);
-- Muhafazakâr rezervasyon: bir çağrı belirsiz sonuçlanırsa rezervasyon harcanmış sayılır.
create or replace function public.ynkp_reserve(p_id uuid,p_day date,p_agent text,p_amount numeric,p_month_limit numeric,p_day_limit numeric)
returns boolean language plpgsql set search_path=public as $$
declare m numeric; d numeric;
begin
 perform pg_advisory_xact_lock(731826);
 if p_amount<=0 or p_month_limit<=0 or p_day_limit<=0 then return false; end if;
 select coalesce(sum(coalesce(charged,reserved)),0) into m from ynkp_usage
 where day>=date_trunc('month',p_day)::date and day<(date_trunc('month',p_day)+interval '1 month')::date;
 select coalesce(sum(coalesce(charged,reserved)),0) into d from ynkp_usage where day=p_day;
 if m+p_amount>p_month_limit or d+p_amount>p_day_limit then return false; end if;
 insert into ynkp_usage(id,day,agent,reserved) values(p_id,p_day,p_agent,p_amount);
 return true;
end; $$;
revoke all on function public.ynkp_reserve(uuid,date,text,numeric,numeric,numeric) from public, anon, authenticated;
grant execute on function public.ynkp_reserve(uuid,date,text,numeric,numeric,numeric) to service_role;
alter table public.ynkp_meetings enable row level security;
revoke all on public.ynkp_meetings from anon, authenticated;
grant select,insert,update,delete on public.ynkp_meetings to service_role;
alter table public.ynkp_messages enable row level security;
revoke all on public.ynkp_messages from anon, authenticated;
grant select,insert,update,delete on public.ynkp_messages to service_role;
alter table public.ynkp_tasks enable row level security;
revoke all on public.ynkp_tasks from anon, authenticated;
grant select,insert,update,delete on public.ynkp_tasks to service_role;
alter table public.ynkp_usage enable row level security;
revoke all on public.ynkp_usage from anon, authenticated;
grant select,insert,update,delete on public.ynkp_usage to service_role;
alter table public.ynkp_notes enable row level security;
revoke all on public.ynkp_notes from anon, authenticated;
grant select,insert,update,delete on public.ynkp_notes to service_role;
grant usage, select on sequence public.ynkp_messages_id_seq, public.ynkp_tasks_id_seq, public.ynkp_notes_id_seq to service_role;
