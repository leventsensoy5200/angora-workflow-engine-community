# Angora Workflow Engine — Community preview

An independent, local command-line planning engine for skill-and-recipe based AI work. It turns a structured brief into an ordered plan with concrete deliverables and acceptance checks. It does not run agents, execute commands, call AI services, or access the internet.

This preview is a separate, newly authored implementation inspired by the Angora Master Skill Selector's workflow concept. It contains **4 original synthetic example skills and 2 example recipes**, not the private 1,158-skill / 62-recipe / 19-project-type catalog. No frontend is required. Compatibility with the private catalog has not been established. No existing AngoraStudioSkill project is replaced.

## Upstream source index (link-only)

[Browse the 1,157-entry upstream source index](SOURCE_CATALOG.md): 1,291 distinct pinned source-file links in 78 repositories. This is an independent reference list, not the private catalog, a collection of redistributed skill bodies, or an engine-ready catalog. No third-party source text or assets are bundled. Root-license observations are not redistribution clearance. Review each upstream work and its dependencies before use. The engine and its sample recipes are unchanged.

**Türkçe:** [1.157 kaynak kaydını inceleyin](SOURCE_CATALOG.md). Bu yalnızca kaynak bağlantıları listesidir; beceri metinlerini içermez, otomatik kurulum veya çalıştırma yapmaz. Kaynakların kendi lisansları geçerlidir.

## Quick start

Python 3.10 or newer; no third-party dependencies. From this directory:

```sh
python engine.py examples/catalog.json examples/brief.json
python -m unittest discover -s tests -v
```

The example resolves the selected recipe to three ordered stages: define-goal, map-process, write-checks. Output is JSON. It reports `execution: not-executed`.

## How planning works

1. Supply your own authorized catalog and structured brief.
2. Match project type and all recipe tags. Ambiguous or absent matches fail explicitly.
3. Expand dependencies, reject missing references, cycles, and selected conflicts.
4. Produce deterministic ordered stages with their deliverables, acceptance checks and caller-supplied provenance.

IDs are 1–80 characters: lowercase ASCII letters, digits and hyphens, starting with a letter or digit. Recipe tags must all be present in the brief; ties require the caller to refine the catalog/brief. A conflict in either direction prevents the selected plan. A dependency cycle anywhere in the catalog is rejected. Inputs exceeding 16 MiB per file are rejected; catalog limits are 5,000 entries per section. Unknown fields and duplicate JSON keys are rejected. Errors return exit status 2 and no plan.

The catalog has `schema_version: 1`, a list of `skills`, and a list of `recipes`. The brief has `schema_version: 1`, `project_type`, and `tags`. Use the examples as the schema reference. Each skill lists an ID, title, dependencies (`requires`), conflicts, deliverable, acceptance checks and provenance. Rights metadata is an assertion, not a legal check. Use only content you are authorized to use or distribute. No catalog text or private metadata from the full system is shipped.

This is a planning prototype, not an AI model, execution engine, hosted service or production guarantee. It does not verify the correctness of instructions supplied as data. Treat generated plans as proposals requiring independent review. Do not put credentials or personal data into a catalog or brief.

## Türkçe

Angora Workflow Engine, beceri ve reçetelerden bağımlılık sırasına göre çalışma planı çıkaran yerel bir komut satırı aracıdır. Yapay zekâ çağrısı, komut yürütme, internet bağlantısı veya ön yüz içermez. Özel 1.158 beceri arşivini değil, bağımsız yazılmış 4 örnek beceri ve 2 reçeteyi içerir. Kendi yetkili kataloglarınızı örnek JSON biçiminde hazırlayabilirsiniz. Üretilen plan yürütülmüş iş değildir.

## Release status

The original code, documentation and synthetic examples in this Community preview are released under the Apache License, Version 2.0. See LICENSE and NOTICE.md. The private catalog is excluded and is not licensed by this release. Do not redistribute it or imply that its redistribution rights have been verified.
