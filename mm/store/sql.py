"""Schéma SQL (Postgres / Supabase) généré depuis config/datasets.toml : le modèle logique reste la seule source.

    python -m mm.store sql            écrit supabase/schema.sql (à exécuter dans Supabase → SQL Editor ; relançable)

Règles (prod safe) :
  - une table par jeu ; types : date → date, timestamp → timestamptz, int → bigint, float → double precision, text → text,
    bool → boolean ; colonne obligatoire ou de clé = not null ; clé primaire du modèle ;
  - Row Level Security activée partout et droits retirés aux rôles du navigateur (anon, authenticated) : par défaut, rien
    n'est lisible ni modifiable depuis le site ; le robot écrit avec la clé secrète (jamais dans le navigateur) ;
  - jeux privés (private = true) : colonne user_id (= utilisateur connecté), clé (user_id, clé du modèle), lecture, ajout et
    modification de SES lignes seulement, jamais de suppression (un retrait est une ligne deleted = true) ;
  - jeux avec updated_at : une modification plus ancienne que la ligne en base est ignorée (la version la plus récente gagne,
    même si deux appareils écrivent en même temps) ;
  - idempotent : create … if not exists, add column if not exists, policies et triggers recréés.
"""
from . import HERE, datasets

OUT = HERE / "supabase" / "schema.sql"
PG = {"date": "date", "timestamp": "timestamptz", "int": "bigint", "float": "double precision", "text": "text", "bool": "boolean"}


def _q(s):
    return "'" + s.replace("'", "''") + "'"


def _table(d):
    t = f"public.{d.name}"
    cols = [(c, PG[typ], not nullable or c in d.primary_key) for c, (typ, nullable) in d.columns.items()]
    pk = list(d.primary_key)
    defs = []
    if d.private:
        defs.append("user_id uuid not null default auth.uid() references auth.users (id) on delete cascade")
        pk = ["user_id"] + pk
    defs += [f"{c} {typ}{' not null' if req else ''}" for c, typ, req in cols]
    out = [f"-- {d.name}{' (PRIVÉ)' if d.private else ''} : {d.description}",
           f"create table if not exists {t} (\n  " + ",\n  ".join(defs + [f"primary key ({', '.join(pk)})"]) + "\n);"]
    out += [f"alter table {t} add column if not exists {c} {typ};" for c, typ, _ in cols]   # colonnes ajoutées au modèle plus tard
    out += [f"comment on table {t} is {_q(d.description)};",
            f"alter table {t} enable row level security;",
            f"revoke all on {t} from anon, authenticated;"]
    if d.private:
        own = "user_id = (select auth.uid())"
        out += [f"grant select, insert, update on {t} to authenticated;"]
        for op, clause in (("select", f"using ({own})"), ("insert", f"with check ({own})"),
                           ("update", f"using ({own}) with check ({own})")):
            out += [f"drop policy if exists {d.name}_{op} on {t};",
                    f"create policy {d.name}_{op} on {t} for {op} to authenticated {clause};"]
    if "updated_at" in d.columns:
        out += [f"drop trigger if exists {d.name}_keep_latest on {t};",
                f"create trigger {d.name}_keep_latest before update on {t} for each row execute function public.mm_keep_latest();"]
    return "\n".join(out)


def schema_sql():
    ds = list(datasets(False).values()) + list(datasets(True).values())
    head = ["-- GÉNÉRÉ par « python -m mm.store sql » depuis config/datasets.toml : ne pas modifier à la main.",
            "-- À exécuter dans Supabase → SQL Editor. Relançable sans dégât (aucune donnée supprimée).", "",
            "-- La version la plus récente gagne : une mise à jour plus ancienne que la ligne en base est ignorée.",
            "create or replace function public.mm_keep_latest() returns trigger language plpgsql set search_path = '' as $$",
            "begin",
            "  if new.updated_at < old.updated_at then return old; end if;",
            "  return new;",
            "end $$;", ""]
    return "\n".join(head) + "\n" + "\n\n".join(_table(d) for d in ds) + "\n"


def write():
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(schema_sql(), encoding="utf-8")
    return OUT
