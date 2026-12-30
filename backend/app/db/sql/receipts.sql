create table if not exists swiftship.write_receipts (
 w uuid not null references swiftship.workspace(id) on delete cascade,
 token uuid not null,
 fingerprint text not null,
 result jsonb not null,
 primary key(w, token)
);
create unique index if not exists one_creation_per_token on swiftship.write_receipts(token) where fingerprint='create';
create index if not exists recent_actions on swiftship.audit(w, entity, seq desc);
create index if not exists recent_imports on swiftship.batches(w, mode, revision desc);
