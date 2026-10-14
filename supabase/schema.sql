-- GÉNÉRÉ par « python -m mm.store sql » depuis config/datasets.toml : ne pas modifier à la main.
-- À exécuter dans Supabase → SQL Editor. Relançable sans dégât (aucune donnée supprimée).

-- La version la plus récente gagne : une mise à jour plus ancienne que la ligne en base est ignorée.
create or replace function public.mm_keep_latest() returns trigger language plpgsql set search_path = '' as $$
begin
  if new.updated_at < old.updated_at then return old; end if;
  return new;
end $$;

-- stockbee_daily : Breadth Stockbee (Market Monitor), une ligne par séance
create table if not exists public.stockbee_daily (
  session_date date not null,
  up4 bigint,
  down4 bigint,
  ratio5 double precision,
  ratio10 double precision,
  up25q bigint,
  down25q bigint,
  up25m bigint,
  down25m bigint,
  up50m bigint,
  down50m bigint,
  up13_34d bigint,
  down13_34d bigint,
  universe bigint,
  t2108 double precision,
  sp500 double precision,
  primary key (session_date)
);
alter table public.stockbee_daily add column if not exists session_date date;
alter table public.stockbee_daily add column if not exists up4 bigint;
alter table public.stockbee_daily add column if not exists down4 bigint;
alter table public.stockbee_daily add column if not exists ratio5 double precision;
alter table public.stockbee_daily add column if not exists ratio10 double precision;
alter table public.stockbee_daily add column if not exists up25q bigint;
alter table public.stockbee_daily add column if not exists down25q bigint;
alter table public.stockbee_daily add column if not exists up25m bigint;
alter table public.stockbee_daily add column if not exists down25m bigint;
alter table public.stockbee_daily add column if not exists up50m bigint;
alter table public.stockbee_daily add column if not exists down50m bigint;
alter table public.stockbee_daily add column if not exists up13_34d bigint;
alter table public.stockbee_daily add column if not exists down13_34d bigint;
alter table public.stockbee_daily add column if not exists universe bigint;
alter table public.stockbee_daily add column if not exists t2108 double precision;
alter table public.stockbee_daily add column if not exists sp500 double precision;
comment on table public.stockbee_daily is 'Breadth Stockbee (Market Monitor), une ligne par séance';
alter table public.stockbee_daily enable row level security;
revoke all on public.stockbee_daily from anon, authenticated;

-- breadth_own_daily : Calcul maison du breadth (clôtures Polygon / Massive)
create table if not exists public.breadth_own_daily (
  session_date date not null,
  up4 bigint not null,
  down4 bigint not null,
  ratio5 double precision,
  ratio10 double precision,
  up25m bigint,
  down25m bigint,
  up25q bigint,
  down25q bigint,
  t2108 double precision,
  primary key (session_date)
);
alter table public.breadth_own_daily add column if not exists session_date date;
alter table public.breadth_own_daily add column if not exists up4 bigint;
alter table public.breadth_own_daily add column if not exists down4 bigint;
alter table public.breadth_own_daily add column if not exists ratio5 double precision;
alter table public.breadth_own_daily add column if not exists ratio10 double precision;
alter table public.breadth_own_daily add column if not exists up25m bigint;
alter table public.breadth_own_daily add column if not exists down25m bigint;
alter table public.breadth_own_daily add column if not exists up25q bigint;
alter table public.breadth_own_daily add column if not exists down25q bigint;
alter table public.breadth_own_daily add column if not exists t2108 double precision;
comment on table public.breadth_own_daily is 'Calcul maison du breadth (clôtures Polygon / Massive)';
alter table public.breadth_own_daily enable row level security;
revoke all on public.breadth_own_daily from anon, authenticated;

-- prices_daily : Bougies journalières QQQ, IWM (Yahoo) et BTC (Coinbase)
create table if not exists public.prices_daily (
  symbol text not null,
  session_date date not null,
  open double precision not null,
  high double precision not null,
  low double precision not null,
  close double precision not null,
  volume double precision not null,
  primary key (symbol, session_date)
);
alter table public.prices_daily add column if not exists symbol text;
alter table public.prices_daily add column if not exists session_date date;
alter table public.prices_daily add column if not exists open double precision;
alter table public.prices_daily add column if not exists high double precision;
alter table public.prices_daily add column if not exists low double precision;
alter table public.prices_daily add column if not exists close double precision;
alter table public.prices_daily add column if not exists volume double precision;
comment on table public.prices_daily is 'Bougies journalières QQQ, IWM (Yahoo) et BTC (Coinbase)';
alter table public.prices_daily enable row level security;
revoke all on public.prices_daily from anon, authenticated;

-- sectors_daily : Bougies journalières des ETF de config/sectors.toml (Yahoo)
create table if not exists public.sectors_daily (
  symbol text not null,
  session_date date not null,
  open double precision,
  high double precision,
  low double precision,
  close double precision,
  volume bigint,
  primary key (symbol, session_date)
);
alter table public.sectors_daily add column if not exists symbol text;
alter table public.sectors_daily add column if not exists session_date date;
alter table public.sectors_daily add column if not exists open double precision;
alter table public.sectors_daily add column if not exists high double precision;
alter table public.sectors_daily add column if not exists low double precision;
alter table public.sectors_daily add column if not exists close double precision;
alter table public.sectors_daily add column if not exists volume bigint;
comment on table public.sectors_daily is 'Bougies journalières des ETF de config/sectors.toml (Yahoo)';
alter table public.sectors_daily enable row level security;
revoke all on public.sectors_daily from anon, authenticated;

-- vix_daily : VIX (CBOE)
create table if not exists public.vix_daily (
  session_date date not null,
  open double precision not null,
  high double precision not null,
  low double precision not null,
  close double precision not null,
  primary key (session_date)
);
alter table public.vix_daily add column if not exists session_date date;
alter table public.vix_daily add column if not exists open double precision;
alter table public.vix_daily add column if not exists high double precision;
alter table public.vix_daily add column if not exists low double precision;
alter table public.vix_daily add column if not exists close double precision;
comment on table public.vix_daily is 'VIX (CBOE)';
alter table public.vix_daily enable row level security;
revoke all on public.vix_daily from anon, authenticated;

-- postmarket_scan : Chaque relevé du scan post-market (toutes les 15 min) : ce que montrait le scan à l'heure du relevé ; la liste finale d'une séance = son dernier relevé
create table if not exists public.postmarket_scan (
  session_date date not null,
  taken_at timestamptz not null,
  closed boolean not null,
  ticker text not null,
  symbol text not null,
  name text not null,
  sector text,
  industry text,
  close double precision,
  change_pct double precision,
  pm_price double precision,
  pm_change_pct double precision,
  pm_volume bigint not null,
  rvol double precision,
  market_cap bigint,
  float_shares bigint,
  earnings text,
  primary key (session_date, taken_at, ticker)
);
alter table public.postmarket_scan add column if not exists session_date date;
alter table public.postmarket_scan add column if not exists taken_at timestamptz;
alter table public.postmarket_scan add column if not exists closed boolean;
alter table public.postmarket_scan add column if not exists ticker text;
alter table public.postmarket_scan add column if not exists symbol text;
alter table public.postmarket_scan add column if not exists name text;
alter table public.postmarket_scan add column if not exists sector text;
alter table public.postmarket_scan add column if not exists industry text;
alter table public.postmarket_scan add column if not exists close double precision;
alter table public.postmarket_scan add column if not exists change_pct double precision;
alter table public.postmarket_scan add column if not exists pm_price double precision;
alter table public.postmarket_scan add column if not exists pm_change_pct double precision;
alter table public.postmarket_scan add column if not exists pm_volume bigint;
alter table public.postmarket_scan add column if not exists rvol double precision;
alter table public.postmarket_scan add column if not exists market_cap bigint;
alter table public.postmarket_scan add column if not exists float_shares bigint;
alter table public.postmarket_scan add column if not exists earnings text;
comment on table public.postmarket_scan is 'Chaque relevé du scan post-market (toutes les 15 min) : ce que montrait le scan à l''heure du relevé ; la liste finale d''une séance = son dernier relevé';
alter table public.postmarket_scan enable row level security;
revoke all on public.postmarket_scan from anon, authenticated;

-- postmarket_next : Séance suivante des titres de la liste finale (variation clôture à clôture, gap). Liste finale = dernier relevé (max taken_at) de postmarket_scan
create table if not exists public.postmarket_next (
  session_date date not null,
  ticker text not null,
  next_session date not null,
  next_change_pct double precision,
  next_gap_pct double precision,
  primary key (session_date, ticker)
);
alter table public.postmarket_next add column if not exists session_date date;
alter table public.postmarket_next add column if not exists ticker text;
alter table public.postmarket_next add column if not exists next_session date;
alter table public.postmarket_next add column if not exists next_change_pct double precision;
alter table public.postmarket_next add column if not exists next_gap_pct double precision;
comment on table public.postmarket_next is 'Séance suivante des titres de la liste finale (variation clôture à clôture, gap). Liste finale = dernier relevé (max taken_at) de postmarket_scan';
alter table public.postmarket_next enable row level security;
revoke all on public.postmarket_next from anon, authenticated;

-- runs : Journal des passages de la mise à jour complète : statut par source, durée, dernière séance obtenue (heure de 1re disponibilité = 1er passage où last_session atteint la séance)
create table if not exists public.runs (
  run_id text not null,
  source text not null,
  started_at timestamptz not null,
  duration_s double precision,
  ok boolean not null,
  attempts bigint not null,
  last_session date,
  note text,
  primary key (run_id, source)
);
alter table public.runs add column if not exists run_id text;
alter table public.runs add column if not exists source text;
alter table public.runs add column if not exists started_at timestamptz;
alter table public.runs add column if not exists duration_s double precision;
alter table public.runs add column if not exists ok boolean;
alter table public.runs add column if not exists attempts bigint;
alter table public.runs add column if not exists last_session date;
alter table public.runs add column if not exists note text;
comment on table public.runs is 'Journal des passages de la mise à jour complète : statut par source, durée, dernière séance obtenue (heure de 1re disponibilité = 1er passage où last_session atteint la séance)';
alter table public.runs enable row level security;
revoke all on public.runs from anon, authenticated;

-- postmarket_watch (PRIVÉ) : Titres suivis de l'onglet Post-market (étoile, étiquette, note), un par titre et par séance ; un retrait est gardé (deleted = true) pour la fusion entre appareils ; la version la plus récente (updated_at) gagne
create table if not exists public.postmarket_watch (
  user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  symbol text not null,
  session_date date not null,
  tag text,
  note text,
  deleted boolean not null,
  created_at timestamptz,
  updated_at timestamptz not null,
  name text,
  close double precision,
  pm_price double precision,
  pm_change_pct double precision,
  primary key (user_id, symbol, session_date)
);
alter table public.postmarket_watch add column if not exists symbol text;
alter table public.postmarket_watch add column if not exists session_date date;
alter table public.postmarket_watch add column if not exists tag text;
alter table public.postmarket_watch add column if not exists note text;
alter table public.postmarket_watch add column if not exists deleted boolean;
alter table public.postmarket_watch add column if not exists created_at timestamptz;
alter table public.postmarket_watch add column if not exists updated_at timestamptz;
alter table public.postmarket_watch add column if not exists name text;
alter table public.postmarket_watch add column if not exists close double precision;
alter table public.postmarket_watch add column if not exists pm_price double precision;
alter table public.postmarket_watch add column if not exists pm_change_pct double precision;
comment on table public.postmarket_watch is 'Titres suivis de l''onglet Post-market (étoile, étiquette, note), un par titre et par séance ; un retrait est gardé (deleted = true) pour la fusion entre appareils ; la version la plus récente (updated_at) gagne';
alter table public.postmarket_watch enable row level security;
revoke all on public.postmarket_watch from anon, authenticated;
grant select, insert, update on public.postmarket_watch to authenticated;
drop policy if exists postmarket_watch_select on public.postmarket_watch;
create policy postmarket_watch_select on public.postmarket_watch for select to authenticated using (user_id = (select auth.uid()));
drop policy if exists postmarket_watch_insert on public.postmarket_watch;
create policy postmarket_watch_insert on public.postmarket_watch for insert to authenticated with check (user_id = (select auth.uid()));
drop policy if exists postmarket_watch_update on public.postmarket_watch;
create policy postmarket_watch_update on public.postmarket_watch for update to authenticated using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));
drop trigger if exists postmarket_watch_keep_latest on public.postmarket_watch;
create trigger postmarket_watch_keep_latest before update on public.postmarket_watch for each row execute function public.mm_keep_latest();
