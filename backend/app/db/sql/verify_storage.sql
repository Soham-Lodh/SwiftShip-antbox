-- Read-only. Run in the project's SQL Editor. No raw payloads or workspace tokens.
select current_database() as database_name,
       (select count(*) from swiftship.workspace) as workspaces,
       (select count(*) from swiftship.raw) as original_rows,
       (select count(*) from swiftship.canonical) as accepted_rows,
       (select count(*) from swiftship.quarantine) as rejected_rows,
       (select count(*) from swiftship.reports where octet_length(pdf)>0) as stored_pdfs,
       (select count(*) from swiftship.knowledge where embedding is not null) as embedded_chunks,
       (select count(*) from swiftship.cases) as cases,
       (select count(*) from swiftship.audit) as workflow_actions,
       (select max(created) from swiftship.batches) as most_recent_batch;

select source, count(*) as accepted from swiftship.canonical group by source order by source;

select mode, revision, created from swiftship.batches order by id desc limit 10;
