# Changelog

Alla nämnvärda ändringar i CuriousPaths dokumenteras i denna fil.

Formatet följer löst [Keep a Changelog](https://keepachangelog.com/sv/1.0.0/).
Datumen nedan är när ändringen driftsattes på curiouspaths.se, inte när koden skrevs.
 
## [2026-09-01]
 
### Added
- Nya publika sidor: `/kategorier` (alla kategorier) och `/taggar` (alla taggar), med antal synliga (publicerade) inlägg per kategori/tagg
### Fixed
- Statistik-korten på startsidan (Blogginlägg/Kategorier/Taggar) var inte klickbara alls — länkar nu till bloggens lista respektive de nya kategori-/taggöversikterna


## [2026-08-31]

### Fixed

**Publiceringsdatum & schemaläggning**
- Publiceringsdatum sparades inte alls när "Publicera direkt" var avmarkerad — inlägg hamnade i fel lista oavsett angivet datum
- Tidszonskonvertering mellan svensk lokal tid och UTC för publiceringsdatum
- Datum som visades på inläggssidan och i listvyer visade fel klockslag (UTC istället för svensk tid) för `published_at`
- `is_live`-egenskapen kraschade vid jämförelse av tidszonslös och tidszons-medveten datetime (MySQL-specifikt)
- "Publicera direkt"-kryssrutan visades ikryssad vid redigering även för inlägg med ett redan satt (förflutet eller framtida) publiceringsdatum, vilket felaktigt gav intrycket att sparning skulle sätta nuvarande tid

**Bilder**
- Bilder försvann/raderades felaktigt vid redigering, särskilt när samma bild användes i flera inlägg

**Kategorier & taggar**
- Kategori valdes automatiskt (första i listan) om admin glömde välja aktivt
- Vald kategori försvann vid redigering av inlägg — `form.category.data` fylldes felaktigt med ett `Category`-objekt istället för dess id, så inget alternativ visades som valt i dropdownen
- `manage_categories.html` kraschade (500) om en kategori saknade beskrivning
- Saknad CSRF-token i radera-formulär för kategorier och taggar
- Dubblerade radera-knappar i kategori- och tagg-listorna

### Added

**Publiceringsdatum & schemaläggning**
- Riktig automatisk schemaläggning av inlägg — ett inlägg med framtida publiceringsdatum blir synligt av sig självt när datumet passeras, inget manuellt klick krävs längre

**Kategorier & taggar**
- Möjlighet att skapa ny kategori/tagg direkt i blogginläggsformuläret (modal + AJAX), utan att lämna sidan

**Listvy**
- Nytt sorteringsalternativ i bloggens listvy: "Senast ändrade" (baserat på `updated_at`), utöver äldst/nyast skapade

**Kommentarer & statistik**
- Kommentarer kräver nu godkännande innan de visas publikt (var tidigare auto-godkända)
- Skydd mot att visningsräknaren räknas upp av admin som förhandsgranskar sina egna inlägg, samt mot upprepade räkningar från samma besökare inom en session

### Changed

**Publiceringsdatum & schemaläggning**
- Bulk-"Publicera" i adminpanelen omdöpt till "Publicera nu (åsidosätter schemalagt datum)" för att förtydliga att den går live omedelbart, till skillnad från schemaläggning via redigeringsformuläret

**Kategorier & taggar**
- Taggval i formuläret bytt från flerval-lista (krävde Ctrl/Cmd-klick) till kryssrutor, för tydlighet

**Listvy**
- Standardsortering i bloggens listvy är nu "Nyast skapade" (`created_at`), tidigare `desc` var tvetydigt kopplat mot fel fält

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