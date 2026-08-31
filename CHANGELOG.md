# Changelog

Alla nämnvärda ändringar i CuriousPaths dokumenteras i denna fil.

Formatet följer löst [Keep a Changelog](https://keepachangelog.com/sv/1.0.0/).
Datumen nedan är när ändringen driftsattes på curiouspaths.se, inte när koden skrevs.

## [2026-08-31]

### Fixed
- Publiceringsdatum sparades inte alls när "Publicera direkt" var avmarkerad — inlägg hamnade i fel lista oavsett angivet datum
- Bilder försvann/raderades felaktigt vid redigering, särskilt när samma bild användes i flera inlägg
- Tidszonskonvertering mellan svensk lokal tid och UTC för publiceringsdatum
- Datum som visades på inläggssidan och i listvyer visade fel klockslag (UTC istället för svensk tid) för `published_at`
- Kategori valdes automatiskt (första i listan) om admin glömde välja aktivt
- `manage_categories.html` kraschade (500) om en kategori saknade beskrivning
- Saknad CSRF-token i radera-formulär för kategorier och taggar
- Dubblerade radera-knappar i kategori- och tagg-listorna
- `is_live`-egenskapen kraschade vid jämförelse av tidszonslös och tidszons-medveten datetime (MySQL-specifikt)

### Added
- Möjlighet att skapa ny kategori/tagg direkt i blogginläggsformuläret (modal + AJAX), utan att lämna sidan
- Riktig automatisk schemaläggning av inlägg — ett inlägg med framtida publiceringsdatum blir synligt av sig självt när datumet passeras, inget manuellt klick krävs längre
- Kommentarer kräver nu godkännande innan de visas publikt (var tidigare auto-godkända)
- Skydd mot att visningsräknaren räknas upp av admin som förhandsgranskar sina egna inlägg, samt mot upprepade räkningar från samma besökare inom en session

### Changed
- Taggval i formuläret bytt från flerval-lista (krävde Ctrl/Cmd-klick) till kryssrutor, för tydlighet
- Bulk-"Publicera" i adminpanelen omdöpt till "Publicera nu (åsidosätter schemalagt datum)" för att förtydliga att den går live omedelbart, till skillnad från schemaläggning via redigeringsformuläret

---

## Mall för nästa post

Kopiera och fyll i vid nästa driftsättning:

```markdown
## [ÅÅÅÅ-MM-DD]

### Added
-

### Changed
-

### Fixed
-
```