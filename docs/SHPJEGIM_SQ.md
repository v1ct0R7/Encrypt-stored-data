# Shpjegim i thjeshtë: çfarë është projekti dhe çfarë kemi bërë

*Shkruar për ty që thua «shumicën nuk e kuptoj». Lexoje nga lart-poshtë; çdo pjesë mbështetet te e para.*

---

## 0. Në 6 rreshta

1. Projekti është një **eksperiment i vogël shkencor**: sa e ngadalëson një databazë enkriptimi i të dhënave të ruajtura (*encryption at rest*) dhe **nga çfarë të mbron realisht**?
2. Krahasojmë **3 mënyra** të enkriptimit: të gjithë diskun (**LUKS**), vetë databazën (**MariaDB native**), vetëm kolonën e ndjeshme (**pgcrypto** te PostgreSQL) — gjithmonë me një krahasim bazë **pa enkriptim**.
3. Ndërtuam **laboratorin automatik** (skriptat që ngrenë databazat, ngarkojnë të dhëna të rreme, matin shpejtësinë), **analizën statistikore** (që prodhon tabelat dhe figurat), **testin e kërcënimeve** (a e gjen një «vjedhës» të dhënën sekrete?) dhe **dokumentet** (plan me data, raporti i Demos, punimi IEEE, skenari i demos, slajdet).
4. E provuam zinxhirin **me matje reale të vogla** këtu (PostgreSQL pa Docker, pa LUKS) dhe gjetëm e rregulluam **4 gabime** (shih §5).
5. **Çfarë NUK u bë, dhe me qëllim:** nuk kemi **asnjë numër përfundimtar**. Matjet e vërteta i bën ti në VM-në tënde. Nuk mund t'i shpikim numrat: detyra thotë që të dhënat e fabrikuara japin **0 pikë për gjithë projektin**.
6. Ç'është e kuqe (`[TBD: …]`) te `main.tex` dhe `report.tex` plotësohet **pasi** ke matjet e tua.

---

## 1. Historia me një analogji

Imagjino që databaza është një **fletore me sekrete** (p.sh. numra kartash).

| Mënyra | Analogjia | Emri në projekt |
|---|---|---|
| Mbyll **gjithë dhomën** ku është fletorja | nëse vjedhin dhomën (diskun), s'lexojnë dot gjë. Por kur dhoma është e hapur për punë, **kushdo brenda** e lexon fletoren. | **LUKS** (enkriptim i diskut) |
| Fletorja ka **kapak të mbyllur**; bibliotekari e hap për çdo lexues të autorizuar | të mbron nga vjedhja e skedarëve, jo nga një bibliotekar kurioz (DBA) | **TDE / MariaDB native** |
| **Shkruan me kod** vetëm fjalët sekrete brenda fletores | bibliotekari sheh vetëm kodin — **por** nëse çelësi i kodit është i ngjitur në kapak, e zgjidh vetë | **Column-level / pgcrypto** |

Pyetja jonë: *sa e ngadalëson punën secila mënyrë?* dhe *nga cili vjedhës të mbron secila?* Të dyja i **masim**, nuk i supozojmë.

---

## 2. Fjalori (çdo term që hasim)

| Term | Në fjalë të thjeshta |
|---|---|
| **Encryption at rest** | të dhënat të shifruara kur ruhen në disk (jo kur udhëtojnë në rrjet — ajo është tema B). |
| **LUKS / dm-crypt** | mekanizëm i Linux-it që shifron një disk të tërë (me AES). Databaza nuk e di që ekziston. |
| **TDE (Transparent Data Encryption)** | databaza vetë shifron skedarët e saj; aplikacioni nuk ndryshon. |
| **pgcrypto** | modul i PostgreSQL me funksione shifrimi (`pgp_sym_encrypt`). Duhet ta thërresë aplikacioni/SQL për kolonën. |
| **Column-level** | shifron vetëm kolona të zgjedhura (p.sh. `pii`). |
| **AES / AES-NI** | algoritmi i shifrimit / instruksione të procesorit që e bëjnë të shpejtë. Pa AES-NI, LUKS është shumë më i ngadaltë — ndaj e kontrollojmë (`make env`). |
| **VM / Docker / container** | VM = kompjuter i simuluar; Docker = paketim i programit me gjithçka brenda, që sillet njësoj kudo. |
| **Pinned version / digest** | ngrijmë versionin e saktë (jo «postgres:17» që ndryshon, por shenjën e tij unike `sha256:…`) që eksperimenti të përsëritet. |
| **pgbench / sysbench** | programe standarde që gjenerojnë ngarkesë: shumë klientë që lexojnë/shkruajnë njëkohësisht. |
| **Workload / mix 90/50** | lloji i ngarkesës: 90 % lexime + 10 % ndryshime, ose 50 % + 50 %. |
| **TPS (throughput)** | transaksione në sekondë: sa punë bën sistemi. |
| **Latencë, p95, p99** | koha e një kërkese; p95 = 95 % e kërkesave janë më të shpejta se kjo vlerë (rastet e rënda). |
| **Overhead** | sa humb sistemi me enkriptim kundrejt pa enkriptim: `(1 − TPS_me/TPS_pa)·100 %`. |
| **Baseline (`none`)** | i njëjti DBMS pa enkriptim; çdo overhead matet vetëm kundrejt kësaj. |
| **In RAM / > RAM («small»/«large»)** | nëse të dhënat hyjnë në memorie (cache), disku preket pak; nëse janë më të mëdha se RAM, shumica e punës shkon te disku — aty dallon LUKS. |
| **Page cache, `drop_caches`** | OS mban të dhëna të lexuara në RAM; para çdo runi e zbrazim që çdo matje të nisë njësoj. |
| **fsync, WAL, redo log** | sigurimi që ndryshimi shkruhet vërtet në disk para se të konfirmohet; është pjesa e shkrimit që preket nga enkriptimi. |
| **Repetim (repetition)** | e njëjta matje 5 herë, sepse çdo ekzekutim jep numër paksa ndryshe. |
| **Variancë, SD, CV** | sa ndryshojnë numrat mes përsëritjeve: devijimi standard (SD) dhe SD/mesatare (CV). CV > 5 % = zhurmë, e raportojmë. |
| **Interval besimi 95 % (bootstrap)** | përafërsisht «overhead-i i vërtetë është kësaj zone»; e llogarisim duke rimostruar 10 000 herë 5 numrat. |
| **Welch t-test, Mann–Whitney** | dy teste që pyesin «a është ndryshimi mes dy grupeve më i madh se zhurma?». |
| **Hedges' g** | madhësia e efektit: sa i madh është ndryshimi në njësi të zhurmës. |
| **Holm** | korrigjim kur bëjmë shumë krahasime njëherësh, që të mos gjejmë «ndryshime» të rreme. |
| **Hipotezë, RQ** | RQ = pyetja kërkimore; hipoteza = përgjigje e testueshme me prag të shkruar **para** të dhënave. |
| **Pre-regjistrim** | commit në Git i hipotezave para matjeve — provon që nuk i përshtatëm pragjet pas rezultateve. |
| **Canary** | varg i rremë (`CANARY-PII-…`) që e fshehim te një rresht; pastaj kërkojmë a «rrjedh» te disku/backup-i. Provë e drejtpërdrejtë e mbrojtjes. |
| **Threat model: disk i vjedhur · backup logjik · backup fizik · DBA i privilegjuar** | katër «vjedhësit»: kush merr diskun fizik · kush merr dump-in SQL · kush merr kopjen e skedarëve · kush ka akses superuser. |
| **Replication package** | gjithçka (skripta, konfigurim, të dhëna) që dikush tjetër t'i rikrijojë çdo tabelë me `make all`. |
| **`data_origin`** | etiketë në çdo rresht: `real` (matje e vërtetë), `smoke` (provë e shpejtë), `synthetic` (fixture testimi). Analiza **refuzon** gjithçka që nuk është `real` për punimin. |
| **Peer-reviewed** | punim i recensuar nga ekspertë para botimit (jo blog/dokument i kompanisë). |

---

## 3. Si funksionon zinxhiri (harta e plotë)

```
config/baseline.env      → një vend për çdo parametër (versione, madhësi, kohë, seed)
        │
scripts/volume.sh        → përgatit diskun: «plain» ose «LUKS» (i njëjti ext4 mbi të njëjtin disk)
scripts/db.sh            → ndez PostgreSQL / MariaDB (Docker; ose lokal për provë)
scripts/load_pg.sh,
        load_maria.sh    → ngarkon të dhëna SINTETIKE; vendos 2 «canary» te rreshti 1
scripts/run_matrix.sh    → për çdo (DBMS × konfigurim × madhësi × mix × 5 rep), në rend të rastësishëm me seed:
   └ run_pg.sh / run_maria.sh:   zbraz cache → rinis DBMS → ngroh 30 s → mat 120 s (pgbench/sysbench + vmstat)
   └ record_run.py               → një rresht te results/runs.csv (TPS, latencë, CPU…)
scripts/run_threats.sh   → për çdo konfigurim: disk i pastruar → ngarko → dump, backup, SELECT → ndal DBMS → skano diskun
   └ canary_test.sh              → results/threat_canary.csv (gjetur / jo)
analysis/analyze.py      → tabela (CSV + LaTeX), figura, vlerësimi i H1.1…H3.1 → 03_FINAL_java4/paper/generated + figures
03_FINAL_java4/paper/main.tex → \input e tabelave të gjeneruara: asnjë numër nuk shkruhet me dorë
```

Matrica e plotë = 6 konfigurime × 2 madhësi × 2 mix × 5 përsëritje = **120 ekzekutime** (PostgreSQL: none, LUKS, pgcrypto; MariaDB: none, LUKS, native).

---

## 4. Çfarë ka në secilin folder

| Rruga | Çfarë është | Kush e prek |
|---|---|---|
| `00_PLANI/PLAN.md` | plani me data, ndarja A/B, rreziqet | ti: lexo e ndiq |
| `01_JAVA0_baseline/TEAM_BASELINE.md` | draft i baseline-it për të bashkërenduar me T4-B, T4-C | ti: dërgoje në Java 0 |
| `02_DEMO_java2/progress_report/report.tex` | raporti 2-faqësh i Demos | ti: plotëson `[TBD]` |
| `02_DEMO_java2/DEMO_SCRIPT.md` | skenari i demos 10 min | ti: provoje |
| `03_FINAL_java4/paper/main.tex`, `references.bib` | punimi IEEE (6–8 faqe), 18 burime (6 të recensuara 2019+ + 12 të tjera), të verifikuara | ti: plotëson rezultatet |
| `03_FINAL_java4/defence/SLIDES_OUTLINE.md` | skeleti i slajdeve + pyetje të mundshme | ti: bën slajdet në Java 4 |
| `docs/HYPOTHESES.md` | pre-regjistrimi (commit para të dhënave!) | ti: commit i parë real |
| `docs/THREAT_MAP.md` | harta e kërcënimeve: e matur dhe e arsyetuar | ti: e mëson |
| `docs/HAP_PAS_HAPI.md` | udhëzuesi hap pas hapi për t'i ekzekutuar vetë të gjitha (me kontrolle pas çdo hapi) | ti: ndiqe me radhë |
| `docs/AI_DECLARATION.md` | deklarata e AI për Acknowledgements | ti: përshtate me të vërtetën |
| `lab/` | gjithë laboratori + analiza + testet | A e ekzekuton |

---

## 5. Çfarë gjetëm gabim gjatë provës (dhe pse testimi ka rëndësi)

Provuam skriptat me matje reale (`make rehearsal`). Kjo zbuloi gabime që do t'ju kishin kushtuar orë (ose rezultate të rreme) në VM-në tuaj:

1. **Testi i kërcënimeve ndalonte** sa herë «nuk gjente» canary (`xargs` kthen kod 123 për `grep` pa përputhje) — pikërisht në rastet e enkriptuara që na interesojnë.
2. **Skedari CSV i kërcënimeve prishej**: një përshkrim kishte presje brenda.
3. **Rrezik rezultati të rremë:** `luksFormat`/`mkfs` **nuk fshijnë** të dhënat e vjetra; teksti i qartë i konfigurimit të mëparshëm mund të mbetej në imazh dhe të bënte që LUKS të duket «rrjedhës». Tani disku **zero-fillohet** para çdo konfigurimi te testi i kërcënimeve.
4. **Variablat e mjedisit injoroheshin:** skriptat e fëmijëve rilexonin `baseline.env` dhe mbishkruanin p.sh. `T4A_DEVICE=/dev/sdb`; tani `baseline.env` pranon mbishkrime nga mjedisi dhe `make env` i regjistron.

Gjithashtu: një skedar mungues skanimi mund të raportonte «nuk u gjet» (false negative) — tani ndalon me gabim.
**Çfarë NUK u testua këtu:** Docker, LUKS real, MariaDB/sysbench (s'ka në këtë mjedis). Ato rrugë i kam rrëzuar vetëm me lexim kodi dhe test njësie të parser-it të sysbench me një mostër të shkruar me dorë. **Prandaj Java 0 ka një «prova e parë» në VM-në tënde: `make smoke`** — mos e kalo.

---

## 6. Çfarë ekzekuton ti (hapat konkretë)

```bash
# Java 0 (në VM Ubuntu 26.04.1 LTS, me disk të ri /dev/sdb)
cd lab
sudo make pin                  # ngrin versionet → commit config/pinned_versions.env
sudo make env                  # regjistron hardware-in; kontrollo "AES-NI flag"
sudo make smoke                # provë e shpejtë (1–2 min) me Docker; mos e përdor si rezultat
git add -A && git commit -m "docs: pre-register hypotheses"   # para çdo matjeje reale (docs/HYPOTHESES.md)

# Java 2 — Demo (të dhëna REALE, ~1–2 orë)
sudo T4A_DEVICE=/dev/sdb T4A_CONFIRM_WIPE=yes make demo
make analyze-demo              # tabela/figura për raportin 2-faqësh
cd ../02_DEMO_java2/progress_report && latexmk -pdf report.tex

# Pas demos: arkivo dhe nise matricën e plotë
mv results results_demo_week2
sudo T4A_DEVICE=/dev/sdb T4A_CONFIRM_WIPE=yes make perf      # orë të shumta; rinisja vazhdon ku ka mbetur
sudo T4A_DEVICE=/dev/sdb T4A_CONFIRM_WIPE=yes make threats
make analyze && make paper
```
Nëse nuk ke Docker/LUKS për të provuar diçka të vogël: `sudo make rehearsal` (PostgreSQL lokal).

---

## 7. Si lexohet një rezultat (SHEMBULL — nuk është rezultat!)

Provat e mia këtu (`make rehearsal`: PostgreSQL 16, pa Docker, pa LUKS, runs 10 s, 3 rep, të dhëna të vogla) dhanë një **tabelë të këtij formati** (etiketuar `smoke`, NUK përdoret në punim):

| Configuration | Data | Reads | n | TPS plain | TPS pgcrypto | TPS loss % | 95 % CI |
|---|---|---|---|---|---|---|---|
| PG + pgcrypto vs PG plain | small | 90 % | 3 | 24089 | 6950 | 71.1 | [70.5, 71.8] |
| PG + pgcrypto vs PG plain | small | 50 % | 3 | 12879 | 5193 | 59.7 | [58.5, 61.1] |
| PG + pgcrypto vs PG plain | large | 90 % | 3 | 22881 | 6982 | 69.5 | [68.2, 71.1] |
| PG + pgcrypto vs PG plain | large | 50 % | 3 | 12194 | 5061 | 58.5 | [55.8, 60.3] |

Si lexohet: «TPS loss» = sa % shpejtësi humb pgcrypto kundrejt PostgreSQL pa enkriptim; në kllapa [ ] = intervali i besimit. Yll (*) = ndryshim statistikisht i fortë pas Holm. **Mos i citoni këto shifra:** janë prova 10-sekondëshe në një mjedis tjetër. Mësimi i vetëm që mund të nxirret: formati është i qartë dhe analiza funksionon.
Një arsye pse pgcrypto del aq i shtrenjtë: `pgp_sym_encrypt` bën derivim çelësi nga fjalëkalimi për **çdo thirrje**. Kjo është arsyetim — nuk është e provuar; e diskutojmë te «Threats to validity» dhe, nëse ke kohë, mund ta provosh me një variant me çelës të papërpunuar.

---

## 8. Çfarë duhet të dish për mbrojtje (të dy!)

1. **Pyetjet dhe hipotezat**: të gjitha H-të, pse pragjet 10 % dhe ±5 pp, pse janë të commit-uara para të dhënave.
2. **Pse e zbrazim cache-in, pse random me seed, pse 5 përsëritje** — kontroll i zhurmës dhe i ndikimit të kohës.
3. **Pse overhead matet vetëm brenda të njëjtit DBMS** (mjete të ndryshme ngarkese).
4. **Çfarë mbron secila shtresë** (tabela e kërcënimeve) dhe pse «çelësi pranë të dhënave» e zhvlerëson pgcrypto kundër DBA-së.
5. **Kufizimet tona**: një VM, n = 5, vetëm operacione pikësore, pa TLS, `pgp_sym` me S2K.
6. Çdo shifër te punimi vjen nga `analyze.py` — **mos shkruaj asnjë numër me dorë**.

---

## 9. Çfarë mbetet vetëm për ju (lista)

☐ Konfirmo datat me profesorin (supozova Java 0 = 16.11) ☐ Regjistro grupin/opsionin T4-A ☐ Bashkërendo baseline-in me T4-B/T4-C ☐ Ngre VM-në dhe ekzekuto `make smoke` ☐ Commit i hipotezave **para** matjeve
☐ Ekzekuto vetë demon dhe matricën; mos ndrysho pragjet pas shikimit të të dhënave ☐ Lexo **abstraktet e çdo burimi** që citon (po i përmend në fjali; duhet t'i mbrosh) ☐ Gjej ≥ 2–3 punime të tuat të recensuara 2019+ (kërkesa: ≥ 5 të tilla në finale; i kam ≥ 6 të verifikuara, por mbi to ti duhet të shtosh punime të tua)
☐ Plotëso çdo `[TBD]` i kuq ☐ Përshtat deklaratën e AI me atë që bëtë vërtet ☐ Kontrollo ngjashmërinë < 15 % ☐ Kontrollo të përputhet formati me shabllonin IEEE të universitetit (`IEEEtran` në Overleaf)

**Përgjegjësi:** (1) burimet janë të verifikuara për titull/autorë/vend/vit, por **unë nuk i kam lexuar tekstet e plota**; (2) mund të ndodhë që një hipotezë dështojë — kjo është rezultat i vlefshëm; (3) rruga MariaDB/Docker/LUKS nuk u testua këtu.
