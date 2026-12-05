# Hap pas hapi: çfarë ekzekuton ti që të dhënat të jenë 100 % të vërteta

Ndiqi fazat **sipas radhës**. Pas çdo hapi ke një rresht **«Duhet të shohësh»**: nëse nuk e sheh, ndalo dhe mos vazhdo (dërgoma daljen e gabimit dhe e rregulloj).
Të gjitha komandat ekzekutohen në **VM-në Ubuntu 26.04.1 LTS**, brenda folderit `T4A_project/lab`, përveç kur thuhet ndryshe.

> Shënim: përdor `sudo env VAR=… make …` (jo `sudo VAR=… make …`): funksionon kudo, edhe kur `sudo` bllokon variablat e mjedisit.

## Rregullat e arta (6)

1. **Asnjë numër nuk shkruhet me dorë.** Çdo numër te raporti/punimi vjen nga `make analyze` / `make analyze-demo`.
2. **Mos prek `results/*.csv` me dorë** (as me Excel/LibreOffice «Save»). Nëse një run dështon: rinise komandën — vazhdon ku ka mbetur.
3. **Mos ndrysho `config/baseline.env` pasi të nisin matjet reale** (përjashtim: `ROWS_LARGE` para matricës së plotë, §5, dhe vetëm një herë).
4. **Commit hipotezat para matjes së parë reale** (§3). Git e provon që pragjet u fiksuan para të dhënave.
5. **Provat `smoke` dhe `make test`/`rehearsal` nuk janë rezultate.** Ato shkojnë te `results/smoke/` dhe analiza i refuzon për punimin.
6. **Çdo ekzekutim real nisë në `tmux`** (ose `screen`), që mbyllja e SSH të mos e vrasë.

---

## Faza 1 — Përgatitja e VM-së (një herë, ~30 min)

**VM:** Ubuntu 26.04.1 LTS, **2 vCPU, 2 GB RAM**, AES-NI i ekspozuar (në VirtualBox/VMware/KVM zgjidh «host CPU / passthrough»), disk sistemi + **një disk të ri të zbrazët 30 GB** (p.sh. `/dev/sdb`).

```bash
sudo apt update
sudo apt install -y docker.io cryptsetup git make tmux \
     python3-numpy python3-pandas python3-scipy python3-matplotlib \
     texlive-latex-extra texlive-publishers texlive-science latexmk   # LaTeX: ose përdor Overleaf
sudo docker run --rm hello-world           # Docker punon?
grep -m1 -o -w aes /proc/cpuinfo           # AES-NI: duhet të printojë "aes"
free -m | head -2                          # RAM ~2 GB
lsblk -o NAME,SIZE,TYPE,MOUNTPOINT         # gjej diskun e ri; DUHET të jetë bosh, pa MOUNTPOINT
```
**Duhet të shohësh:** «Hello from Docker!», fjala `aes`, dhe disku i ri (`sdb`) pa pikë montimi.
Nëse `aes` nuk del → ndalo: LUKS do të dalë i ngadaltë për arsye të VM-së, jo të LUKS. Ndrysho cilësimin e CPU-së të VM-së.
*Pa disk të dytë?* Mund të punosh pa `T4A_DEVICE`: laboratori përdor një imazh 24 GB (`/var/lib/t4a/disk.img`). Atëherë ka një shtresë «loop» shtesë nën plain dhe LUKS — **shkruaje te Threats to validity**.

Merr projektin: `git clone <repo-yt-privat>` ose çzipo `T4A_project.zip`; pastaj `cd T4A_project/lab`.

---

## Faza 2 — Teste para çdo matjeje (~20 min) — këtu zbulohen problemet

Nuk e kam testuar **Docker, LUKS real dhe MariaDB** (s'ka në mjedisin tim). Këto teste janë të detyrueshme.

**2.1 Kodi i analizës (30 sekonda, pa Docker):**
```bash
make test
```
Duhet të shohësh: `parser tests OK`, tabelën e hipotezave, dhe **një rresht `MISMATCH: maria/native/physical_backup/pii`** — ai është **i qëllimshëm** (fixture sintetik me një mospërputhje të futur me dashje).
Nëse del `Traceback`/`ImportError` → dërgoma, janë versionet e pandas/scipy në VM-në tënde.

**2.2 Ngrirja e versioneve (Java 0, kërkon internet):**
```bash
sudo make pin
cat config/pinned_versions.env
```
Duhet të shohësh: 3 rreshta `…_REF="…@sha256:…"` dhe versionet (`postgres (PostgreSQL) 17.x`, `mariadbd … 11.4.x`). **Commit-o këtë skedar.**

**2.3 Prova e shpejtë PostgreSQL (~5 min; `smoke` = jo rezultat):**
```bash
sudo env T4A_DEVICE=/dev/sdb T4A_CONFIRM_WIPE=yes make smoke
```
(`/dev/sdb` **FSHIHET** — verifiko emrin me `lsblk`.) Pastaj:
```bash
wc -l results/smoke/runs.csv               # 13 (header + 12 runs)
cat results/smoke/luks_status.txt          # cipher: aes-xts-plain64, keysize: 512 bits
wc -l results/smoke/threat_canary.csv      # 31 (header + 30)
python3 analysis/analyze.py --allow-synthetic --runs results/smoke/runs.csv --storage results/smoke/storage.csv \
   --canary results/smoke/threat_canary.csv --expected threat/expected.csv --paper-dir results/smoke/out | tail -15
```
Duhet të shohësh: `H3.1 … 30/30 SUPPORTED` (parashikimet përputhen) dhe asnjë `MISMATCH`.
Nëse një `MISMATCH` te `pg/luks/stolen_disk`: **mos e shpjego vetë** — dërgoma daljen; mund të jetë gabim im ose gjetje reale.

**2.4 Prova e shpejtë MariaDB (~6 min; kjo rrugë s'është testuar nga unë):**
```bash
sudo env T4A_DEVICE=/dev/sdb T4A_CONFIRM_WIPE=yes SMOKE=1 DBMS=maria scripts/run_matrix.sh
sudo env SMOKE=1 DBMS=maria scripts/run_threats.sh
```
Duhet të shohësh: `grep -c '^maria_' results/smoke/runs.csv` = 12; `cat results/smoke/maria_encryption_status_native.txt` **ka rreshta** (tablespace të enkriptuara) dhe `…_none.txt`, `…_luks.txt` **janë bosh**; te `threat_canary.csv` rreshtat `maria` nuk kanë `NA`.
Nëse del `NA` te `physical_backup` ose `die … encryption is NOT active` → dërgoma 30 rreshtat e fundit.
Pastaj pastro: `sudo rm -rf results/smoke`.

---

## Faza 3 — Java 0: baseline dhe pre-regjistrimi

```bash
sudo make env                  # → results/env.txt
head -40 results/env.txt       # kontrollo: AES-NI flag: aes ; RAM ; disku ; cryptsetup benchmark
```
Plotëso `01_JAVA0_baseline/TEAM_BASELINE.md` me T4-B dhe T4-C (versionet, digest-et nga `pinned_versions.env`).
Pastaj, **para çdo matjeje reale**:
```bash
git add -A && git commit -m "Week 0: pinned versions, team baseline, pre-registered hypotheses"
git push
```
`docs/HYPOTHESES.md`: shkruaj datën dhe hash-in e commit-it në tabelën sipër.

---

## Faza 4 — Java 1: kalibrimi i madhësive (para Demos)

«Large» duhet të jetë **≥ 2× RAM** e VM-së. Në provat e mia PostgreSQL ishte ~414 bajt/rresht ⇒ **12 M rreshta ≈ 4.6 GiB** ⇒ 2.3× një RAM 2 GB ✓.
(MariaDB zakonisht del me madhësi të ngjashme — verifiko me `storage.csv`.) Nëse VM-ja ka më shumë RAM: `ROWS_LARGE ≥ 5 200 000 × RAM_në_GB` (4 GB → 24 000 000; ngrite edhe `T4A_IMG_GB` nëse përdor imazh). Ndryshoje **vetëm tani**, te `config/baseline.env`, dhe commit.
Pas ngarkimit të parë real, kontrollo `results/storage.csv`: `db_bytes` për `large` duhet të jetë ≥ 2× RAM (2 GiB → ≥ 4 294 967 296).

Pilot (opsionale, zbulon variancën): `sudo env T4A_DEVICE=/dev/sdb T4A_CONFIRM_WIPE=yes ONLY_SIZES=small MAX_REP=1 DBMS=pg scripts/run_matrix.sh` dhe shiko a janë të qëndrueshme TPS (CV < 5 %). **Pas pilotit fiksoni `CLIENTS`, `DURATION_S`, `WARMUP_S` dhe mos i ndryshoni më.** Pastaj `sudo rm -rf results` para Demos.

---

## Faza 5 — Java 2: Demo (të dhëna REALE; ~1–2 orë)

```bash
tmux new -s t4a
sudo env T4A_DEVICE=/dev/sdb T4A_CONFIRM_WIPE=yes make demo 2>&1 | tee demo.log
```
(`make demo` = PostgreSQL, vetëm «small», 2 përsëritje, të 3 konfigurimet, + testet e kërcënimeve.) Mbylle tmux me `Ctrl-b d`; rikthehu me `tmux attach -t t4a`.
Kontrollo:
```bash
wc -l results/runs.csv                    # 13 (12 runs: 3 config × 2 mix × 2 rep)
cut -d, -f21 results/runs.csv | sort | uniq -c   # vetëm "real" (+ "data_origin" i header-it)
```
Pastaj raporti:
```bash
make analyze-demo                          # → ../02_DEMO_java2/progress_report/{generated,figures}
cd ../02_DEMO_java2/progress_report && latexmk -pdf report.tex
```
(Overleaf: ngarko `report.tex`, `generated/`, `figures/` dhe `references.bib`; ndrysho rrugën `\bibliography{…}` te `references`.)
Plotëso çdo `[TBD]` **vetëm** me atë që tregojnë tabelat. Raporti duhet të ketë **2 faqe**.
Dërgo te T4-B dhe T4-C: `results/runs.csv`, `storage.csv`, `threat_canary.csv`, `env.txt`.
**Pas demos:** `mv results results_demo_week2 && git add -A && git commit -m "Demo data (week 2)"`. Të dhënat e demos **nuk përzihen** me matricën finale.

---

## Faza 6 — Java 3: matrica e plotë (orë të shumta, rinisje e sigurt)

Nise menjëherë pas demos. Çdo komandë brenda `tmux`; ndaji PG dhe MariaDB:
```bash
sudo env T4A_DEVICE=/dev/sdb T4A_CONFIRM_WIPE=yes DBMS=pg    make perf 2>&1 | tee perf_pg.log
sudo env T4A_DEVICE=/dev/sdb T4A_CONFIRM_WIPE=yes DBMS=maria make perf 2>&1 | tee perf_maria.log
sudo env make threats 2>&1 | tee threats.log        # të dyja DBMS; përdor imazh të vogël 6 GB, jo /dev/sdb
sudo make env                                       # rifresko env.txt (tani sysbench është ndërtuar)
```
Gjatë ekzekutimit: mos e përdor VM-në për gjë tjetër; mos e lër kompjuterin të bjerë në gjumë. Kohë të përafërta: disa orë për çdo DBMS (ngarkimi i 12 M rreshtave në çdo konfigurim + 20 runs ≈ 3 min secili). Progresi: `wc -l results/runs.csv` (pas 120 runs = 121 rreshta).
Nëse ndërpritet: **ekzekuto të njëjtën komandë** — kalon runs e kryera.
Në fund: `cut -d, -f3,4,5,6 results/runs.csv | sort | uniq -c` → çdo qelizë (dbms, config, size, read_pct) duhet të ketë **5**.

```bash
make analyze                    # → ../03_FINAL_java4/paper/generated + figures + results/tables/*.csv
```
Lexo **paralajmërimet**: `high variance (CV > 5 %)` dhe `MISMATCH`. **Mos fshi runs të «keqe».** Raportoji te Threats to validity. Rirun lejohet vetëm për defekt infrastrukturor (disk plot, container u rrëzua) dhe e dokumenton.
Shiko `results/tables/hypotheses.csv`: nëse një hipotezë del `NOT SUPPORTED`, **kjo është rezultat i vlefshëm** — shkruaje ashtu; mos ndrysho pragun.

---

## Faza 7 — Java 3–4: punimi dhe kontrolli i të vërtetës

1. Plotëso çdo `[TBD]` te `03_FINAL_java4/paper/main.tex` (përgjigjet RQ1–RQ3, përfundimi, VM-ja, digest-et, orët). Shifrat **kopjoji nga** `results/tables/*.csv`.
2. `make paper` (ose Overleaf: ngarko folderin `paper/` me `generated/` dhe `figures/`).
3. Kontrollo rubrikën: 6–8 faqe; ≥ 10 burime, ≥ 5 të recensuara 2019+ (ke 6; shto 2–3 të tuat); abstrakti 150–200 fjalë; ethics; **deklarata e AI** (`docs/AI_DECLARATION.md`); ngjashmëria < 15 %.
4. Seksioni i përbashkët me T4-B/T4-C (bonus).
5. **Test replikimi:** në një VM të pastër `git clone` → `cd lab && sudo make smoke` (dhe `make test`). README duhet t'i mjaftojë një të huaji.

---

## Si e di që të dhënat janë të vërteta (kontroll final)

```bash
cut -d, -f21 results/runs.csv | sort | uniq -c        # vetëm real
wc -l results/runs.csv results/storage.csv results/threat_canary.csv
grep -c ',NA,' results/threat_canary.csv             # 0 (ose shpjegoje çdo NA)
git log --oneline -- docs/HYPOTHESES.md results/runs.csv   # hipotezat janë më të hershme se të dhënat
head -40 results/env.txt; cat results/luks_status.txt
ls results/raw | wc -l                                # 120
```
Çdo tabelë/figurë te punimi duhet të ketë të njëjtin timestamp me `make analyze` dhe të përputhet me `results/tables/*.csv`. Nëse dikush pyet «nga vjen ky numër?», përgjigja është: **`runs.csv` → `analyze.py` → tabela**, dhe skedarët raw janë te Git.

---

## Gabime të zakonshme

| Simptoma | Çfarë të bësh |
|---|---|
| `run as root (use sudo)` | përdor `sudo env … make …` |
| `T4A_DEVICE … will be WIPED` | shto `T4A_CONFIRM_WIPE=yes` (pasi të kesh verifikuar `lsblk`!) |
| `target is busy` / volum i mbetur | `sudo docker rm -f t4a-pg t4a-maria; sudo umount /mnt/t4a; sudo cryptsetup close t4a_crypt` |
| `config=native but no encrypted tablespace found` | enkriptimi nuk është aktiv — mos vazhdo; `sudo docker logs t4a-maria` dhe dërgoma |
| Docker pull dështon / rate limit | provo përsëri më vonë; ose `docker login` |
| Dalje e prerë e `ssh` | s'ka problem nëse ishe në `tmux`: `tmux attach -t t4a` |
| Disku plot | `df -h`; pastro `results/raw/*/txlogs` nëse janë ngjitur; rrit `T4A_IMG_GB` |
| `make paper` s'gjen `IEEEtran.cls` | instalo `texlive-publishers` ose përdor Overleaf (shablloni IEEE) |

**Çfarë më dërgon kur ngecësh:** 30 rreshtat e fundit të daljes + `results/env.txt` (ose `results/smoke/env.txt`).
