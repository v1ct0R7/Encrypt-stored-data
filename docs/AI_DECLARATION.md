# Deklarata e përdorimit të AI (kërkohet nga detyra — seksioni Acknowledgements)

Detyra kërkon: *«Declare any AI tool used for writing or code in an Acknowledgements section.»* Fabrikimi ose ndryshimi i të dhënave = **0 pikë për gjithë detyrën**.
Teksti më poshtë është i saktë për atë që u bë **gjatë përgatitjes së këtij paketimi**. **Përshtate** nëse ti/ju bëni më shumë ose më pak (p.sh. nëse e shkruani vetë një pjesë të punimit).

## Çfarë bëri asistenti AI (Claude, Anthropic)

1. Hartoi skriptat e laboratorit (`lab/scripts`, `lab/sql`, `lab/config`), kodin e analizës (`lab/analysis/analyze.py`) dhe testet (`lab/tests`).
2. Hartoi strukturën dhe tekstin fillestar të raportit të Demos dhe të punimit (`02_DEMO_java2`, `03_FINAL_java4`), hartën e kërcënimeve dhe planin.
3. Gjeti burime shkencore përmes kërkimit në internet dhe verifikoi titullin/autorët/vendin/vitin në faqet e botuesit ose të indeksimit (shih komentet në `references.bib`). **Nuk i ka lexuar punimet e plota** — vetëm abstraktet/faqet e rezultateve.
4. **E ekzekutoi vetë një provë të vogël** (`make rehearsal`) në sandbox-in e vet (PostgreSQL 16, pa Docker, pa LUKS) për të testuar skriptat. Ato rezultate janë të shënuara `data_origin=smoke`; analiza i refuzon për punimin dhe **nuk përdoren në asnjë tabelë ose figurë**.

## Çfarë MË SË PAKU duhet të bëni ju (që deklarata të mbetet e vërtetë)

* Ekzekutoni vetë laboratorin në VM-në tuaj; **të gjitha matjet në punim vijnë nga ekzekutimet tuaja** të skriptave të dhëna.
* Lexoni kodin dhe tekstin, i kuptoni dhe i ndryshoni ku nuk pajtoheni; mbroni çdo fjali në mbrojtje.
* Lexoni të paktën abstraktet e çdo burimi që citoni; gjeni vetë ≥ 2 burime shtesë të recensuara 2019+.

## Tekst i gatshëm për Acknowledgements (anglisht, ngjite në `main.tex`)

> We used Claude (Anthropic) as an AI assistant to draft the lab scripts, the analysis code, the threat map and the first structure and text of this manuscript, and to explain concepts to us. The assistant also ran a small rehearsal of the scripts in its own sandbox; those runs are tagged `smoke` and are not used in any table or figure. All measurements reported in this paper were produced by running the released scripts on our own virtual machine. We reviewed, executed and take full responsibility for all code, data and text; references were checked against the publishers' pages.
