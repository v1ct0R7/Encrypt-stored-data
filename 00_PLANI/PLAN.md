# T4-A — Plani i punës me data

**Tema:** *What Does Encryption at Rest Really Cost?* (opsioni **T4-A**, grupi «Measure»)
**Pikët:** 20 (Demo 6 + Punimi 14) + deri në 10 bonus. **Vonesa:** −1 pikë/ditë, deri 3 ditë; pas kësaj milestone-i vlen 0.

> ## ⚠️ Supozim për datat — konfirmoji!
> Detyra thotë vetëm «Java 0 / fundi i Javës 2 / fundi i Javës 4», pa data kalendarike. Sot është **e diel 15.11.2026**, ndaj supozova:
> **Java 0 = 16–22 nëntor**, Java 1 = 23–29 nëntor, **Java 2 = 30 nëntor–6 dhjetor**, Java 3 = 7–13 dhjetor, **Java 4 = 14–20 dhjetor**,
> dhe «fundi i javës» = **e premte** (Demo: **4 dhjetor**, Dorëzimi final + mbrojtja: **18 dhjetor**).
> Pyet profesorin për datat e sakta. Nëse ndryshojnë, zhvendos gjithçka me të njëjtin numër ditësh. **Synoje të dorëzosh 1 ditë para afatit.**

## Ndarja e punës (2 studentë — Git kontrollon kontributin e secilit!)

| | **Student A — «Laboratori»** | **Student B — «Analiza dhe punimi»** |
|---|---|---|
| Kryesisht | VM, Docker, LUKS, MariaDB, `make pin/env/demo/perf/threats`, replication package | hipotezat, statistika (`analyze.py`), literatura, shkrimi i raportit dhe punimit |
| Duhet ta dijë edhe | pse janë zgjedhur këto statistika dhe si lexohen tabelat | si funksionon laboratori dhe çfarë bën secili skript |

Të dy bëni **commit** çdo ditë me mesazhe të qarta. Në mbrojtje **të dy** përgjigjeni për metodën dhe rezultatet — ndërroni rolet gjatë provës.

---

## Java 0 — 16–22 nëntor · **milestone: grupi i regjistruar, baseline-i i ekipit, repo e ndarë me profesorin**

| Data | Çfarë bëhet | Kush | Gati kur… |
|---|---|---|---|
| **E diel 15.11 (sot)** | Lexo `docs/SHPJEGIM_SQ.md`. Shiko listën e përbashkët: opsioni T4-A të jetë i lirë. | të dy | e kupton skemën e projektit |
| **E hënë 16.11** | Regjistro grupin dhe opsionin **T4-A** në listën e përbashkët. Krijo repo **private** në Git, shto profesorin. Kopjo projektin brenda. **Commit i parë nga secili student.** | A krijon, B shton profesorin | profesori sheh repon |
| **E martë 17.11** | Takim me grupet **T4-B** dhe **T4-C**. Dërgoju `01_JAVA0_baseline/TEAM_BASELINE.md`. Bini dakord: versionet, dataset-in, workload-in, driver-at. | të dy | `TEAM_BASELINE.md` ka firmën/konfirmimin e të tre grupeve |
| **E mërkurë 18.11** | Ngre VM-në (Ubuntu 24.04, **2 vCPU, 2 GB RAM**, disk i ri i zbrazët 30 GB si `/dev/vdb`), instalo Docker dhe `cryptsetup`. `sudo make pin` → commit `config/pinned_versions.env`. `sudo make env`. | A | `results/env.txt` ekziston; shënon nëse VM-ja ka AES-NI |
| **E enjte 19.11** | `make rehearsal` ose `sudo make smoke`: provë e shpejtë e gjithë zinxhirit. **Para çdo matjeje reale: commit `docs/HYPOTHESES.md`** (pre-regjistrimi i hipotezave — historia e Git provon që i fiksuat para të dhënave). | A + B | commit-i i hipotezave ka datë më të hershme se çdo `results/runs.csv` |
| **E premte 20.11** | Rezervë për probleme (Docker, LUKS, versione). Nëse nuk të përshtatet T4-A, ndryshimi lejohet **deri në fund të Javës 0** me miratimin e profesorit. | të dy | — |
| E diel 22.11 | Kontroll i Javës 0 (lista më poshtë) | të dy | ✔ |

**Lista Java 0:** ☐ grupi i regjistruar ☐ repo private + profesori ☐ baseline i ekipit (versione, dataset, workload) ☐ `pinned_versions.env` i commit-uar ☐ `HYPOTHESES.md` i commit-uar

---

## Java 1 — 23–29 nëntor · ndërtimi i bazës për Demon

| Data | Çfarë bëhet | Kush |
|---|---|---|
| E hënë 23.11 | Ngarko një herë të dhënat (`make demo` do ta bëjë vetë; ose ekzekuto `scripts/load_pg.sh none`). Kontrollo `results/storage.csv`: **«large» të jetë ≥ 2× RAM** e VM-së; nëse jo, rrit `ROWS_LARGE` në `baseline.env` (dhe njofto ekipin). Kontrollo AES-NI. | A |
| E martë 24.11 | Pilot: 1 përsëritje, të gjitha konfigurimet, vetëm «small». Shiko a janë të qëndrueshme numrat (variancë). **Kjo është hera e fundit që ndryshohen `CLIENTS`, `DURATION_S`, `WARMUP_S`** — pastaj fiksohen dhe commit-ohen. | A |
| E mërkurë–e enjte 25–26.11 | Literatura: lexo abstraktet dhe seksionet e rezultateve të **6 burimeve të verifikuara** te `references.bib`. Gjej **të paktën 2–3 punime të tua** (IEEE Xplore, ACM DL, Springer, USENIX), 2019+. Shkruaj paragrafin «Related work». | B |
| E premte 27.11 | Shkruaj tekstin e raportit 2-faqësh (`02_DEMO_java2/progress_report/report.tex`): pyetjet kërkimore, hipotezat, metoda. | B |
| 28–29.11 | Rezervë | — |

## Java 2 — 30 nëntor–4 dhjetor · **DEMO (6 pikë)**

| Data | Çfarë bëhet | Kush |
|---|---|---|
| **E hënë 30.11** | **`sudo make demo`** — PostgreSQL, të dhëna «small», 2 përsëritje, të gjitha konfigurimet + testet e kërcënimeve (~1–2 orë; të dhëna REALE). | A |
| E martë 1.12 | `make analyze-demo` → tabelat/figurat shkojnë te raporti. Plotëso seksionin «First measurements» (vetëm numra nga tabelat e gjeneruara!). Kompilo raportin. | B |
| E mërkurë 2.12 | Provë e demos 10-minutëshe (`DEMO_SCRIPT.md`) **me kohëmatës**. Regjistro një video rezervë të një ekzekutimi të plotë. Dërgo të dhënat e papërpunuara te **grupet B dhe C**: `results/runs.csv`, `storage.csv`, `threat_canary.csv`, `env.txt`. | të dy |
| **E enjte 3.12** | **Dorëzo raportin 2-faqësh** (≥ 6 burime, ≥ 3 të recensuara) — 1 ditë para afatit. | B |
| **E premte 4.12** | **DEMO:** laboratori ekzekutohet live + rezultatet e para. **Pas demos:** `mv results results_demo_week2`, commit; **nise matricën e plotë në mbrëmje** (`sudo make perf`). | të dy |

**Lista e Demos (rubrika):** ☐ RQ + hipoteza me metrika (2 pikë) ☐ lab i pinned që ekzekutohet live, skriptat funksionojnë (2) ☐ matje reale + ≥ 6 burime, ≥ 3 të recensuara (2)

---

## Java 3 — 5–13 dhjetor · matricat e plota dhe analiza

| Data | Çfarë bëhet | Kush |
|---|---|---|
| E shtunë–e diel 5–6.12 | `sudo make perf` për PostgreSQL (orë të shumta, rinisja është e sigurt — **vazhdon ku ka mbetur**). | A |
| E hënë 7.12 | MariaDB: `sudo DBMS=maria make perf`. | A |
| E martë 8.12 | `sudo make threats` (të dyja DBMS). Pastaj `make analyze`. Shiko paralajmërimet: qelizat me **CV > 5 %** — rishiko pse (zhurmë?) dhe raportoji ndershmërisht në «Threats to validity». | A + B |
| E mërkurë 9.12 | Lexo `results/tables/*.csv` dhe `hypotheses.csv`. **Mos ndrysho pragjet pas shikimit të të dhënave.** Nëse një hipotezë dështon, kjo është rezultat — shkruaje ashtu. | B |
| E enjte–e premte 10–11.12 | Shkruaj Results + Discussion (zëvendëso çdo `\TBD{}` të kuq në `main.tex`). Merr numrat e T4-B dhe T4-C; shkruaj seksionin e përbashkët (bonus). | B (A kontrollon çdo numër) |
| 12–13.12 | Rezervë për rirun të qelizave të këqija (dokumento arsyen në paper). | A |

## Java 4 — 14–18 dhjetor · **FINALE (14 pikë + mbrojtja 4 pikë)**

| Data | Çfarë bëhet | Kush |
|---|---|---|
| E hënë 14.12 | Drafti i plotë; të dy e lexoni. Kontrolli: 6–8 faqe IEEE, **≥ 10 burime, ≥ 5 të recensuara 2019+**, abstrakt 150–200 fjalë, ethics statement, **Acknowledgements me deklaratën e AI**, ngjashmëria < 15 %. | të dy |
| E martë 15.12 | **Test replikimi:** VM e re (ose e pastruar) → `git clone` → `make rehearsal`; README të lejojë një të huaj të prodhojë çdo tabelë. | A |
| E mërkurë 16.12 | Slajdet 10 min (`SLIDES_OUTLINE.md`), provë me kohëmatës; përgatitja për pyetje (të dy përgjigjeni). | të dy |
| **E enjte 17.12** | **Dorëzo:** PDF + repo me replication package (1 ditë para afatit). | të dy |
| **E premte 18.12** | **Mbrojtja:** 10 min prezantim + 5 min pyetje. | të dy |

**Lista finale (rubrika):** ☐ Intro + related work (2) ☐ Metodologji e përsëritshme (3) ☐ Rezultate, përgjigje për çdo RQ, threats, mapim OWASP/CWE/CIS/NIST (3) ☐ Format IEEE (2) ☐ Prezantim (2) ☐ Pyetje (2)

**Bonus (deri 10, vetëm nëse punimi merr ≥ 8/10):** ☐ kontribut i ri i treguar kundrejt punimeve më të afërta (3) ☐ shkalla minimale: ≥ 3 opsione, ≥ 2 madhësi, ≥ 2 mix, 5 rep, variancë (2) ☐ `make all` me një komandë + README (2) ☐ seksion i përbashkët me T4-B/T4-C (1) ☐ manuskript i plotë, i lëmuar (2)

---

## Rreziqet kryesore dhe çfarë të bësh

| Rrezik | Pasojë | Zgjidhje |
|---|---|---|
| VM-ja nuk ekspozon AES-NI | LUKS shumë më i ngadaltë, krahasim i çuditshëm | `make env` e shënon; përdor host-passthrough/KVM; raportoje te Threats |
| «Large» nuk është ≥ 2× RAM | H2.* nuk testohen siç duhet | kontrollo `storage.csv` në Javën 1; rrit `ROWS_LARGE` |
| Matrica e plotë zgjat shumë | humbje kohe | nise menjëherë pas demos; është e rinisshme; PG dhe MariaDB mund të ndahen |
| Zhurmë (CV > 5 %) | intervale të gjera | mos fshi runs; raportoje; opsionalisht më shumë përsëritje |
| Fabrikim/ndryshim i të dhënave | **0 pikë për gjithë projektin** | numrat vijnë vetëm nga `analyze.py`; asnjë shifër e shkruar me dorë |
| Harrimi i deklaratës së AI | shkelje e integritetit | seksioni Acknowledgements është gati në `main.tex` — përshtate me të vërtetën |
