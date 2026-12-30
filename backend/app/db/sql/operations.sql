create table if not exists swiftship.failed_files (
 id bigint generated always as identity primary key,
 w uuid not null references swiftship.workspace on delete cascade,
 source text not null, filename text not null, reason text not null,
 digest text not null, body bytea not null, created timestamptz default now(),
 unique(w,source,digest,reason)
);
create table if not exists swiftship.settlements (
 id bigint generated always as identity primary key,
 w uuid not null references swiftship.workspace on delete cascade,
 dataset text,
 entity text not null, revision int not null, original numeric(20,2) not null,
 kind text not null check(kind in ('Recovered','Prevented','Carrier response','Evidence reviewed','Payment verified','Unpaid verified')),
 amount numeric(20,2) not null check(amount>=0), proof text not null,
 verification text not null default 'Operator recorded' check(verification in ('Operator recorded','Source confirmed')),
 source_id text,
 created timestamptz not null default now()
);
create unique index if not exists settlements_proof_scope on swiftship.settlements(w,dataset,proof);
create index if not exists by_case_recovery on swiftship.settlements(w,entity);
create table if not exists swiftship.changes (
 w uuid references swiftship.workspace on delete cascade, revision int, mode text not null,
 before_usd numeric(20,2) not null, after_usd numeric(20,2) not null, policy jsonb not null,
 created timestamptz default now(), primary key(w,revision)
);
alter table if exists swiftship.audit add column if not exists dataset text;
create table if not exists swiftship.source_batches (
 w uuid references swiftship.workspace on delete cascade, source text, digest text,
 revision int, primary key(w,source,digest)
);
