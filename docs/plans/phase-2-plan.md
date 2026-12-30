# Phase 2 Plan: Data Engineering & Knowledge Base

- **Target release:** `v0.2.0`
- **Estimated effort:** 12 hours
- **Phase branch:** `phase/2-knowledge-base`

## Objective

Build a realistic enterprise knowledge base that combines synthetic historical incidents with official technical documentation. It is the data foundation for semantic search, RAG and AI-powered incident investigation in later phases.

## Scope

| Enterprise system | Historical incidents | Technical documents |
| ----------------- | -------------------- | ------------------- |
| Salesforce CRM    | 50                   | 2                   |
| PostgreSQL        | 50                   | 2                   |
| **Total**         | **100**              | **4**               |

All incidents are synthetic, technically realistic, and diverse in symptoms, root causes, investigation steps and resolutions.

### Source documents

Documents are downloaded or exported as PDFs by hand and uploaded through the Knowledge Base interface. The PDFs are not committed to the repository.

| System     | Document                                            | Source |
| ---------- | --------------------------------------------------- | ------ |
| Salesforce | Developer Limits and Allocations Quick Reference    | [PDF](https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/salesforce_app_limits_cheatsheet.pdf) |
| Salesforce | REST API Developer Guide                            | [PDF](https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/api_rest.pdf) |
| PostgreSQL | Monitoring: 27.2, The Cumulative Statistics System  | [Web page](https://www.postgresql.org/docs/18/monitoring-stats.html) |
| PostgreSQL | Explicit Locking                                    | [Web page](https://www.postgresql.org/docs/18/explicit-locking.html) |

The original [Monitoring Database Activity](https://www.postgresql.org/docs/18/monitoring.html) page is only a chapter index, so section 27.2 is used in its place.

### Out of scope

Embeddings, chunking, tokenization, Pinecone, semantic search, RAG, LLM integration, MCP and deployment history datasets.

## Decisions


| # | Decision | Reason | Trade-off |
| - | -------- | ------ | --------- |
| 1 | Replace the PostgreSQL monitoring index page with section 27.2 | The index page has almost no content | Other sections of chapter 27 are not covered |
| 2 | A short script loads the incidents from a JSON file in the repository | The only incidents needed are the 100 written for this phase | External incident files cannot be imported |
| 3 | Store extracted text, file hash and source URL, not the original PDF | Simpler storage; the originals are available from the official source | Changing the extraction later means uploading the files again |
| 4 | Process PDFs during the upload request, with no job queue | The largest known document (410 pages) took about 3 seconds to extract in a local test | Much larger files would need a different approach |
| 5 | Claude writes the incidents and the load script; the developer reviews them and writes the rest of the code | Keeps the effort on the application itself | The review needs time in stage 3 |
| 6 | Enterprise systems are an enum, not a table | There are two fixed systems, and `severity` and `status` already use this pattern | Adding a system needs a code change and a migration |

## Stages

| # | Stage                               | Hours  | Depends on |
| - | ----------------------------------- | ------ | ---------- |
| 1 | Phase setup                         | 0.5    | –          |
| 2 | Data model and enterprise systems   | 1      | 1          |
| 3 | Dataset of 100 incidents            | 2.5    | 2          |
| 4 | Incident browsing by system         | 1.25   | 2          |
| 5 | PDF processing API                  | 2      | 2          |
| 6 | Knowledge Base interface            | 2      | 5          |
| 7 | Metrics, validation and release     | 0.75   | 1–6        |
|   | **Total**                           | **10** |          |

This leaves 2 hours of slack in the 12-hour budget. Stages 3 and 6 are the most likely to overrun.

Stages are worked on one at a time. Each one is a GitHub Issue with its own branch, and needs confirmation before the next one starts. Tests are written within each stage.

### Stage 1: Phase setup

- Create the GitHub Project and one issue per stage.
**Acceptance criteria**

- [ ] CI runs on the phase branch.
- [ ] No document points to a missing file.

### Stage 2: Data model and enterprise systems

- Add an `EnterpriseSystem` enum with `salesforce_crm` and `postgresql`, stored as `VARCHAR` with a `CHECK` constraint like `severity` and `status`. Documents reuse it in stage 5.
- Add incident fields: system, external reference (unique), investigation steps, root cause and resolution. `description` continues to hold the symptoms.
- Keep the new fields nullable, so existing incidents and the create form still work.

**Acceptance criteria**

- [ ] The migration upgrades and downgrades cleanly.
- [ ] The API returns the system of each incident, and the database rejects unknown values.
- [ ] Existing tests still pass.

### Stage 3: Dataset of 100 incidents

- Define about 12–15 root-cause families per system before writing the incidents. Near-identical incidents would weaken semantic search in later phases.
- Write the incidents in `backend/app/data/incidents.json`, each with its reference, system, symptoms, severity, status, affected service, historical dates, investigation steps, root cause and resolution.
- Add a short load script, `backend/app/seed.py`, run with `python -m app.seed`. It lives in `app/` because that folder is already in the Docker image.
- Validate every incident before saving, save all of them in one transaction, and skip references that already exist.
- Mark the loaded incidents as protected from deletion.
- Document the command in the READMEs and `CLAUDE.md`.

**Acceptance criteria**

- [ ] One command on an empty database creates 50 Salesforce CRM and 50 PostgreSQL incidents.
- [ ] Running it again adds no incidents.
- [ ] An automated test checks the counts, unique references, distinct titles and root causes, and consistent dates.
- [ ] The incidents have been reviewed for technical realism.

### Stage 4: Incident browsing by system

- Add a system filter to the incidents API and to the list page URL.
- Show the system in the incident list table. The data already exists from stages 2 and 3.
- Show investigation steps, root cause and resolution on the detail page.

**Acceptance criteria**

- [ ] The system filter combines correctly with status and severity.
- [ ] Filters survive a page refresh.
- [ ] Incidents without the new fields still display correctly.

### Stage 5: PDF processing API

- Add `documents` and `document_pages` tables. Text is stored per page to preserve page references for later citations.
- Add endpoints to upload, list, inspect and delete documents.
- Store the title, system, source URL, page count and file hash.
- Normalize the extracted text, including removing NUL characters. PostgreSQL text columns reject them, and five pages of the REST API guide contain them.
- Validate file type and size, and use the hash to reject duplicates.
- Reject encrypted, corrupt or text-free PDFs with clear errors in the standard envelope.

New dependencies:

| Package            | Purpose                                  | Why it is needed                       |
| ------------------ | ---------------------------------------- | -------------------------------------- |
| `pypdf`            | Extract text and metadata from PDFs      | The current stack cannot read PDFs     |
| `python-multipart` | Parse multipart form data                | FastAPI requires it for file uploads   |

**Acceptance criteria**

- [ ] Both Salesforce PDFs are processed correctly, with page references.
- [ ] Invalid and duplicate files are rejected without leaving partial data.
- [ ] Tests use small generated PDFs, not the official documents.

### Stage 6: Knowledge Base interface

- Add a "Knowledge Base" page to the navigation.
- Add an upload form with file, title, system and source URL.
- Add a document list that can be filtered by system.
- Add a detail page with metadata, a source link and a page-by-page text viewer.
- Extend the API client, which currently sends only JSON and times out after 10 seconds.

**Acceptance criteria**

- [ ] All four documents have been uploaded through the interface.
- [ ] Upload progress, success and errors are clear to the user.
- [ ] Documents can be browsed, filtered, inspected and deleted.

### Stage 7: Metrics, validation and release

- Add a metrics endpoint: incidents and documents per system, total pages and last update.
- Show the metrics on the Knowledge Base page.
- Test the full setup from an empty database.
- Update the version, changelog, README, `CLAUDE.md` and architecture document.

**Acceptance criteria**

- [ ] Metrics match the database contents.
- [ ] The documented setup works from an empty database.
- [ ] Every item in the definition of done is checked.

## Definition of done

- [ ] The application contains two enterprise systems.
- [ ] 100 validated historical incidents are loaded, 50 per system.
- [ ] Four official technical documents are processed successfully.
- [ ] The Knowledge Base supports upload, browsing, filtering, inspection and metrics.
- [ ] Dataset initialization is reproducible and documented.
- [ ] All automated tests pass in CI.
- [ ] `v0.2.0` is ready to tag.
