# DEMO (fundi i Javës 2) — nga instalimi i VM-së deri te numrat dhe prezantimi

Vetëm ajo që të duhet për Demon: **PostgreSQL · të dhëna «small» · 2 përsëritje · 12 matje + testet e kërcënimeve**.
Çdo hap ka një rresht **«Duhet të shohësh»**. Nëse nuk e sheh, ndalo dhe mos vazhdo.

**4 rregulla që nuk prishen kurrë** (një shkelje = 0 pikë për gjithë detyrën):
1. Asnjë numër nuk shkruhet me dorë. Çdo numër në raport vjen nga `make analyze-demo` / `make summary`.
2. Mos hap/ruaj `results/*.csv` me Excel ose me dorë. Nëse një ekzekutim ndërpritet, ekzekuto **të njëjtën komandë**: vazhdon ku mbeti.
3. Provat (`make test`, `make smoke`, `rehearsal`) **nuk janë rezultate**. Ato shkojnë te `results/smoke` ose te të dhëna sintetike dhe analiza i refuzon.
4. Hipotezat commit-ohen në Git **para** matjes së parë reale (hapi 5).

---

## HAPI 1 — Krijo VM-në (~30 min)

**Pse VM dhe jo vetëm Docker në laptop:** LUKS është shtresë e kernelit (dm-crypt), dhe duhet një disk i dytë i zbrazët për ta matur drejt. Docker Desktop/WSL2 nuk e japin këtë. Pa VM nuk ke LUKS të vërtetë.

| Parametër | Vlera |
|---|---|
| Sistemi | **Ubuntu Server 24.04 LTS** (ISO nga ubuntu.com) |
| CPU / RAM | **2 vCPU, 2 GB RAM** (mos i ndrysho më; madhësitë e të dhënave janë llogaritur për 2 GB) |
| Disku 1 (sistemi) | 25 GB |
| **Disku 2 (për matjet)** | **30 GB, i zbrazët, i padhënë nga asnjë sistem. Do të FSHIHET plotësisht.** Në VirtualBox zgjidh «Pre-allocate Full Size» (jo dynamic) |
| Rrjeti | NAT (default) |
| CPU feature | **AES-NI i ekspozuar** (shih më poshtë) |

**VirtualBox (më e zakonshmja):**
1. *New* → Name `t4a`, ISO i Ubuntu Server, Type Linux/Ubuntu 64-bit → RAM 2048 MB, 2 CPU → disk 25 GB.
2. *Settings → Storage*: te kontrolleri **SATA** shto një **disk të dytë** 30 GB (Create → VDI → Fixed size).
3. Në të njëjtin kontroller, **çaktivizo «Use Host I/O Cache»**. Përndryshe matën cache-in e RAM-it të laptopit, jo diskun.
4. *Settings → Network → Advanced → Port Forwarding*: Host Port **2222** → Guest Port **22** (për të kopjuar skedarë).
5. *Settings → System → Processor*: 2 CPU. Në **Windows**: nëse VirtualBox del me ikonën e breshkës (Hyper-V i aktivizuar), AES-NI mund të mos ekspozohet; shih kontrollin më poshtë.
6. Instalo Ubuntu (default për gjithçka; në «SSH setup» zgjidh **Install OpenSSH server**; **mos** instalo snaps shtesë). Instalo vetëm në **diskun 25 GB**.
7. Pas instalimit hiq ISO-n, rinise, hyr, dhe bëj **Snapshot** («pas-instalimit») nga menuja e VM-së: nëse prish gjë, kthehesh.

**VMware / UTM (Mac) / Hyper-V:** i njëjti parim: 2 vCPU, 2 GB, disk 25 GB + disk i dytë 30 GB i zbrazët, cache host i çaktivizuar nëse ekziston opsioni, CPU «host»/«passthrough».
Mac me çip Apple (M1–M4): UTM me Ubuntu ARM64 funksionon, por rezultatet janë për ARM, jo x86; shkruaje te «Threats to validity».

**Kontrolli i detyrueshëm brenda VM-së (pas instalimit):**
```bash
grep -m1 -o -w aes /proc/cpuinfo      # duhet të printojë: aes
nproc                                  # 2
free -m | head -2                      # ~1900-2000 total
lsblk -o NAME,SIZE,TYPE,MOUNTPOINT     # disku i dytë (p.sh. sdb 30G) pa MOUNTPOINT dhe pa pjesë (partitions)
```
**Duhet të shohësh:** `aes`, `2`, ~2 GB, dhe një disk 30 GB bosh.
Nëse **nuk del `aes`**: ndalo. LUKS do të dalë i ngadaltë për shkak të VM-së, jo të LUKS. Zgjidhje: te VirtualBox/Windows hiq Hyper-V («Windows Features» → çaktivizo Hyper-V, Virtual Machine Platform, Windows Hypervisor Platform; dhe «Core isolation → Memory integrity» OFF) dhe rinise laptopin; ose përdor VMware Workstation Player.
**Emri i diskut të dytë** mund të jetë `/dev/sdb` (VirtualBox/VMware) ose `/dev/vdb` (KVM/UTM). Më poshtë e quaj **`$DISK`**.
**Kujdes:** në komanda do të vendosësh emrin e diskut të **zbrazët**. Disku i sistemit (ai me `/` te MOUNTPOINT) NUK duhet të përdoret kurrë, sepse FSHIHET.

---

## HAPI 2 — Instalo programet në VM (~10 min)

```bash
sudo apt update
sudo apt install -y docker.io cryptsetup git make tmux \
     python3-numpy python3-pandas python3-scipy python3-matplotlib
sudo docker run --rm hello-world
```
**Duhet të shohësh:** «Hello from Docker!».
(Raportin e kompilon në **Overleaf**; mos instalo LaTeX në VM.)

---

## HAPI 3 — Futja e projektit në VM

Nga laptopi (Windows PowerShell, Mac/Linux terminal), në folderin ku e ke `T4A_project.zip`:
```bash
scp -P 2222 T4A_project.zip TË_PËRDORUESI@127.0.0.1:~
```
Në VM:
```bash
sudo apt install -y unzip
unzip T4A_project.zip && cd T4A_project
git init && git config user.name "Emri Yt" && git config user.email "email@yt"
git add -A && git commit -m "Initial import of T4-A lab"
# në GitHub krijo repo PRIVAT, pastaj:
# git remote add origin git@github.com:.../....git && git push -u origin HEAD
cd lab
```
**Duhet të shohësh:** `ls` jep `Makefile analysis config docker scripts sql tests threat`.

---

## HAPI 4 — Kontrollet para matjes (~15 min)

**4.1 Kodi i analizës (30 s):**
```bash
make test
```
**Duhet të shohësh:** `parser tests OK` dhe një rresht `MISMATCH: maria/native/physical_backup/pii`. Ai është **i qëllimshëm** (fixture sintetik). Nëse del `Traceback`, kopjoje dhe ma dërgo.

**4.2 Ngrirja e versioneve (kërkon internet):**
```bash
sudo make pin
cat config/pinned_versions.env
```
**Duhet të shohësh:** rreshta `…_REF="…@sha256:…"` dhe versionet (`postgres (PostgreSQL) 17.x`).

**4.3 Prova e shpejtë (≈5–6 min; është «smoke», jo rezultat):**
```bash
lsblk                                   # rikontrollo emrin e diskut të zbrazët
export DISK=/dev/sdb                    # ose /dev/vdb: VENDOS ATË QË DEL TE ti
sudo env T4A_DEVICE=$DISK T4A_CONFIRM_WIPE=yes make smoke
```
Pastaj:
```bash
wc -l results/smoke/runs.csv            # 13  (header + 12)
cat results/smoke/luks_status.txt       # cipher: aes-xts-plain64   keysize: 512 bits
wc -l results/smoke/threat_canary.csv   # 31  (header + 30)
cut -d, -f21 results/smoke/runs.csv | sort | uniq -c    # 12 "smoke" + 1 "data_origin"
```
**Duhet të shohësh:** të 4 numrat e mësipërm. Nëse `smoke` ndalet me gabim, ma dërgo 30 rreshtat e fundit të daljes.
Pastro: `sudo rm -rf results/smoke`

---

## HAPI 5 — Baseline dhe pre-regjistrimi (~10 min) — **para matjes reale**

```bash
sudo make env                    # shkruan results/env.txt
head -40 results/env.txt         # kontrollo: AES-NI flag: aes ; RAM ; kernel ; cryptsetup benchmark
```
1. Hap `../docs/HYPOTHESES.md` dhe plotëso tabelën sipër (data, emri). **Mos prek pragjet** (10 %, ±5 pp).
2. Plotëso `../01_JAVA0_baseline/TEAM_BASELINE.md` (versionet nga `pinned_versions.env`).
3. Commit **para** matjes:
```bash
cd .. && git add -A && git commit -m "Week 0: pinned versions, baseline, pre-registered hypotheses" && git push; git log --oneline | head -3; cd lab
```
4. Hash-in e këtij commit-i shkruaje te `docs/HYPOTHESES.md` (tabela sipër) dhe bëj një commit të dytë. **Ky commit është prova** që pragjet u fiksuan para të dhënave.

---

## HAPI 6 — Matjet reale të Demos (≈1 orë)

**Para se ta nisësh:**
- Laptopi në **karikues**, plani i energjisë «High performance», **gjumi/ekrani i fikur = JO**; mbyll shfletuesin, Teams/Zoom, Spotify, çdo gjë tjetër. Gjatë matjes mos e përdor laptopin (zhurma rrit variancën).
- VM në ekran të plotë ose e minimizuar, por **mos e pezullo**.

```bash
tmux new -s t4a
sudo env T4A_DEVICE=$DISK T4A_CONFIRM_WIPE=yes make demo 2>&1 | tee demo.log
```
Dil nga tmux pa e ndalur: `Ctrl-b` pastaj `d`. Rikthehu: `tmux attach -t t4a`. Mund të mbyllësh SSH.
**Çfarë bën:** për secilin nga 3 konfigurimet (plain, LUKS, pgcrypto; renditja është e rastësishme me seed): formaton diskun → nis PostgreSQL → ngarkon 200 000 rreshta sintetikë → 4 matje (90 % lexime ×2, 50 % lexime ×2); para çdo matjeje: zbraz cache, rinis PostgreSQL, 30 s ngrohje, 120 s matje. Pastaj **testet e kërcënimeve** (canary në disk/backup/DBA).
**Duhet të shohësh në log:** `=== pg / … (volume: plain|luks) ===`, për çdo run rreshtat `warm-up …` e `measuring …`, dhe në fund `matrix finished: 12 runs` dhe `threat results: …threat_canary.csv`.
**Progresi:** në një dritare tjetër `wc -l results/runs.csv` (13 në fund).
**Nëse ndërpritet** (VM u mbyll, gabim): ekzekuto **të njëjtën komandë**; i kalon runs e kryera. Mos fshi `results/` për ta «filluar nga e para», përveç nëse e ke vendosur me vetëdije.

**Kontrolle pas përfundimit:**
```bash
wc -l results/runs.csv                              # 13
cut -d, -f21 results/runs.csv | sort | uniq -c       # 12 "real" + 1 "data_origin" (kokë) — ASNJË "smoke"
cut -d, -f3,4,5,6 results/runs.csv | sort | uniq -c  # 6 rreshta (3 config × 2 mix), secili me numër 2 (+1 kokë)
wc -l results/threat_canary.csv                      # 31
cat results/luks_status.txt                          # aes-xts-plain64, 512 bits
ls results                                           # runs.csv storage.csv threat_canary.csv env.txt raw/ ...
```
Nëse një numër nuk del siç thuhet: ndalo dhe ma dërgo daljen e komandës + `tail -40 demo.log`.

---

## HAPI 7 — Numrat (analiza, 1 minutë)

```bash
make analyze-demo      # → ../02_DEMO_java2/progress_report/{generated,figures} dhe results/tables/*.csv
make summary           # i njëjti informacion si tekst i lexueshëm
```
Nëse del `Permission denied` te `results/tables`: `sudo chown -R $USER: results secrets` dhe përsërite.
**Duhet të shohësh:** tabelë për «PostgreSQL, small data» me 6 rreshta (2 mix × 3 konfigurime), seksionin «database size», tabelën e kërcënimeve dhe vlerësimin e hipotezave.

### Si lexohet dalja e `make summary`

| Kolona | Çfarë do të thotë |
|---|---|
| `reads` | përqindja e leximeve në workload (90 = pothuajse vetëm lexim; 50 = gjysmë shkrim) |
| `TPS mean`, `SD`, `CV%` | transaksione/sekondë (më i lartë = më mirë), mesatarja e 2 përsëritjeve, devijimi, **koeficienti i variacionit** = SD/mesatarja. CV > 5 % = matje e zhurmshme |
| `TPS loss % [CI]` | **overhead-i** = sa % humbi throughput-i kundrejt `plain` të të njëjtit DBMS. Pozitiv = më i ngadaltë. Afër 0 ose negativ = s'ka ndryshim të matshëm |
| `p95 ms` | latenca: 95 % e kërkesave u kryen brenda kësaj kohe |
| `CPU %` | sa CPU harxhoi VM-ja (user+system); këtu duket kostoja e shifrimit |
| «database size» | sa MiB zë baza pas ngarkimit; LUKS nuk e rrit, pgcrypto po (ciphertext më i madh) |
| Tabela e kërcënimeve | **Y** = e mbrojtur, **P** = kolona e ndjeshme mbrohet por tjetra (email) del, **N** = del canary |
| «prediction vs observation» | sa nga 30 vëzhgime përputhen me parashikimin e shkruar para matjes |

**Kujdes për `n = 2`:** me vetëm 2 përsëritje, intervalet e besimit (CI) **nuk janë informative**. Thuaje hapur. Numrat e Demos janë «të parët», jo përfundimtarë.

### Çfarë pret nga Demoja (parashikimi i pre-regjistruar, JO rezultat)

| Hipoteza | Çfarë mund të thotë Demoja |
|---|---|
| H1.1 LUKS < 10 % kur të dhënat hyjnë në RAM | **Pjesërisht e testueshme** (vetëm PostgreSQL, vetëm 2 mixe; MariaDB vjen në matricën e plotë) |
| H1.2 MariaDB native < 10 % | **NO DATA** (nuk e ekzekutuam MariaDB) |
| H1.3 pgcrypto > LUKS | **Testueshme** për PostgreSQL; me n = 2 vetëm tregues |
| H2.1–H2.3 (madhësia, mix i madh) | **NO DATA / jo të testueshme**: kërkojnë të dhënat e mëdha |
| H3.1 canary = parashikim | **Testueshme plotësisht** për PostgreSQL (30 vëzhgime) |

Nëse një rezultat del **ndryshe nga pritja** (p.sh. LUKS më i ngadaltë se pritej), kjo është gjetje legjitime. **Mos e «rregullo»** dhe mos e shpjego me mend; thuaj: «e shënuam, do ta hetojmë me më shumë përsëritje dhe CV».

**Parashikimi i tabelës së kërcënimeve (PostgreSQL), siç është i shkruar te `threat/expected.csv`:**

| | stolen disk | logical backup | physical backup | DBA SELECT | DBA + key in DB |
|---|---|---|---|---|---|
| PG plain | N | N | N | N | N |
| PG LUKS | **Y** | N | N | N | N |
| PG pgcrypto | P | P | P | P | N |

Mesazhi: LUKS mbron vetëm diskun e vjedhur/të fikur; kur volumi është i montuar, cilido proces lexon tekst të qartë. pgcrypto mbron kolonën edhe në backup, por **jo nga DBA-ja kur çelësi ruhet në databazë** (`app.enc_key`).

---

## HAPI 8 — Raporti 2 faqe (Overleaf)

1. Nga VM (në laptop, në folderin e punës): 
   `scp -P 2222 -r TË_PËRDORUESI@127.0.0.1:~/T4A_project/02_DEMO_java2/progress_report .`
   `scp -P 2222 TË_PËRDORUESI@127.0.0.1:~/T4A_project/03_FINAL_java4/paper/references.bib progress_report/`
   Gjithashtu merr `results/runs.csv`, `storage.csv`, `threat_canary.csv`, `env.txt` (për T4-B / T4-C).
2. Overleaf → *New Project → Upload* `report.tex`, `generated/`, `figures/`, `references.bib`.
3. Në `report.tex` ndrysho `\bibliography{../../03_FINAL_java4/paper/references}` në `\bibliography{references}`.
4. Zëvendëso **çdo** `\TBD{…}` vetëm me atë që tregojnë tabelat:

| \TBD | Burimi |
|---|---|
| Student 1, Student 2 | emrat tuaj |
| commit hash, date | `git log` (commit-i i pre-regjistrimit) |
| versionet | `config/pinned_versions.env` |
| vCPU/RAM/disk/AES-NI | `results/env.txt` |
| n | numri i runs (12) / përsëritjet (2) |
| «confirm after your own live run» | shkruaj vetëm pasi ta kesh bërë realisht live |
| sa nga parashikimet e kërcënimeve u riprodhuan | rreshti `prediction vs observation: X/30` te `make summary` |
| 3–4 fjali rezultatesh | **vetëm** ç’tregon tabela: cila opsion kushton më shumë/më pak, a përputhet tabela e kërcënimeve, si është CV; shto: «n = 2 nuk i mbështet ende hipotezat; H2.* kërkojnë të dhënat e mëdha» |
| «adapt to the truth» | rishiko fjalitë dhe fshi ç’nuk është e vërtetë |

5. Raporti duhet të ketë **saktësisht 2 faqe**, **≥ 6 burime, nga të cilat ≥ 3 të recensuara**. Kontrollo që asnjë `\TBD` nuk ka mbetur: kërko tekstin «TBD» në Overleaf.
6. Deklarimi i AI-së (që e kemi te `docs/AI_DECLARATION.md`) duhet të jetë te Acknowledgements.

---

## HAPI 9 — Prezantimi 10 minuta (live)

**Dy folës.** Student B: pyetjet, hipotezat, rezultatet. Student A: laboratori, ekzekutimi live, kërcënimet.

| Min | Kush | Çfarë thuhet / shfaqet |
|---|---|---|
| 0:00–1:00 | B | **Problemi**: disku i vjedhur, backup-i i rrjedhur, DBA kurioz. Tre mënyra për enkriptim (disk=LUKS, DBMS=MariaDB native, kolonë=pgcrypto). **RQ1** sa kushton, **RQ2** si shkallëzohet, **RQ3** çfarë mbron realisht. |
| 1:00–2:00 | B | **Hipotezat e pre-regjistruara**: tregon `docs/HYPOTHESES.md` dhe `git log` (hash-i i commit-it para matjeve); pragjet 10 % dhe ±5 pp. |
| 2:00–3:00 | A | **Laboratori**: VM 2 vCPU/2 GB, Docker me versione të ngrira me digest (`pinned_versions.env`), disk i dytë i dedikuar, LUKS dhe plain me **të njëjtin ext4**, workload identik, **AES-NI aktiv** (`results/env.txt`). Çdo parametër në `config/baseline.env`. |
| 3:00–3:15 | A | **Nise live** (në terminal 2; përgatite para demos me `sudo rm -rf results/smoke`):<br>`cd ~/T4A_project/lab && sudo env T4A_DEVICE=$DISK T4A_CONFIRM_WIPE=yes SMOKE=1 ONLY_SIZES=small ONLY_CONFIGS="none luks" DBMS=pg scripts/run_matrix.sh` (≈3 min) |
| 3:15–5:15 | A | Ndërkohë shpjego një ekzekutim: zbraz cache → rinis DBMS → ngrohje → matje; pse rend i rastësishëm me seed; pse përsëritje. Tregon `scripts/run_pg.sh`. Thuaj që ekzekutimi live është **version i vogël (smoke)** dhe nuk është ai që ka prodhuar numrat. |
| 5:15–7:15 | B | **Rezultatet e para (n = 2)** nga `make summary` / `generated/table_overhead.tex` dhe figura: pgcrypto vs LUKS vs plain, për 90 % dhe 50 % lexime. Thuaj hapur: «n = 2, CI nuk janë ende informative; H2.* kërkojnë të dhënat e mëdha.» |
| 7:15–8:45 | A | **RQ3**: tabela Y/P/N nga `make summary`. Pastaj live (kur matrica live ka mbaruar!): `sudo scripts/demo_dba.sh` (≈30 s) → tregon 3 gjëra: kolona e shifruar (`SELECT pii` jep ciphertext), `SELECT app_read(1)` jep tekst të qartë, çelësi qëndron në databazë. «Çelësi është pranë të dhënave.» |
| 8:45–9:30 | B | **Plani**: matrica e plotë (120 runs, MariaDB, të dhëna të mëdha), analiza e kërcënimeve. Burimet (≥ 6, ≥ 3 të recensuara). Të dhënat e papërpunuara u dërgohen T4-B dhe T4-C. |
| 9:30–10:00 | të dy | Pyetje. |

**Pse `demo_dba.sh` nuk duhet të ekzekutohet njëkohësisht me matricën live:** të dy përdorin Docker-in për PostgreSQL. Prit që terminali 2 të ketë mbaruar.

**Para demos (e mërkurë/e enjte):**
☐ VM-ja ndizet, `docker ps` është bosh ☐ `sudo make env` ekzekutuar këtë javë ☐ `results/` ka 12 runs reale ☐ `make analyze-demo` ka prodhuar tabelat ☐ raporti kompilon, 2 faqe ☐ **video rezervë** (2–3 min regjistrim ekrani i një ekzekutimi të plotë të komandës live) ☐ pamje ekrani të `make summary` ☐ font i madh në terminal ☐ kohëmatës në telefon ☐ provo prezantimin 2 herë me kohë.

**Nëse diçka dështon live:** mos përpiqu ta rregullosh para profesorit. Kalo te **videoja rezervë** ose te pamjet e ekranit dhe thuaj çfarë po shihet. Komanda zgjat: shfaq `results/smoke/runs.csv` që mbushet dhe vazhdo me rezultatet e para të gatshme.

---

## HAPI 10 — Çfarë duhet të dish (pyetje të mundshme)

**Koncepte**
- *Çfarë është enkriptimi në qetësi (at rest)?* Të dhënat janë të shifruara kur janë të ruajtura në disk (jo gjatë transmetimit). Tre vende ku mund të ndodhë: **disk** (LUKS/dm-crypt, nën sistemin e skedarëve), **DBMS** (MariaDB InnoDB encryption: faqet shifrohen kur shkruhen në disk), **kolonë** (pgcrypto: aplikacioni/SQL shifron vlerën para se të ruhet).
- *Çfarë është LUKS?* Standard Linux për shifrim disku; përdor AES-XTS (këtu `aes-xts-plain64`, 512-bit çelës). Transparent për PostgreSQL.
- *Çfarë është pgcrypto, `pgp_sym_encrypt`?* Shtesë e PostgreSQL; shifrim simetrik OpenPGP për një kolonë. Çdo thirrje bën derivim çelësi (S2K), prandaj është i shtrenjtë për rresht.
- *Pse AES-NI ka rëndësi?* Instruksion i CPU që e bën AES shumë më të shpejtë; pa të LUKS do të dukej i ngadaltë për arsye të hardware-it.

**Metoda**
- *Pse overhead-i krahasohet vetëm brenda të njëjtit DBMS?* pgbench dhe sysbench janë mjete të ndryshme; krahasimi PG vs MariaDB do të ishte i padrejtë.
- *Pse zbrazet cache para çdo runi?* Që çdo ekzekutim të nisë nga të njëjtat kushte; përndryshe përsëritja e dytë përfiton nga cache-i i të parës.
- *Pse rend i rastësishëm me seed?* Shmang efektin e kohës (ngrohja e laptopit, procese në sfond); seed-i e bën riprodhueshëm.
- *Pse 30 s ngrohje + 120 s matje?* Ngrohja lë cache-in e DBMS-it të stabilizohet; vetëm pastaj matim.
- *Çfarë është TPS, p95?* TPS = transaksione/sekondë; p95 = latenca që 95 % e kërkesave e respektojnë.
- *Çfarë është CV?* SD/mesatarja; mat sa e qëndrueshme është matja. > 5 % shënohet si e zhurmshme.
- *Pse n = 2 vetëm në Demo?* Demoja tregon që laboratori funksionon dhe jep numrat e parë; matrica e plotë ka n = 5 (minimumi i detyrës) dhe CI me bootstrap.
- *Çfarë është pre-regjistrimi?* Pragjet u commit-uan në Git para të dhënave; kështu nuk i përshtatim pas rezultateve.
- *Pse `plain` dhe `luks` me të njëjtin ext4 dhe të njëjtin disk?* Që e vetmja diferencë të jetë shtresa dm-crypt.
- *Pse të dhëna sintetike?* Detyra e kërkon; asnjë të dhënë personale; canary-t janë vargje të shpikura (`CANARY-…`, `…@example.invalid`).

**RQ3 / kërcënime**
- *Çfarë është canary?* Varg sintetik i vendosur në një rresht; pastaj kërkojmë a gjendet në diskun e skanuar, dump-in, backup-in ose në daljen e DBA-së. Nuk është sulm; skanojmë vetëm diskun/backup-in tonë.
- *Pse LUKS nuk mbron nga DBA-ja?* Pasi volumi është i montuar, çdo proces lexon tekst të qartë; `SELECT` e gjen canary.
- *Pse pgcrypto nuk mbron nga DBA-ja këtu?* Çelësi është cilësim i databazës (`app.enc_key`); DBA-ja e lexon dhe zbërthen. Mbrojtje e vërtetë kërkon çelës jashtë databazës.
- *Pse email del edhe me pgcrypto?* Enkriptuam vetëm kolonën `pii`; kolona `email` nuk është e shifruar. Kjo është P (pjesërisht).

**Kufizimet (thuaji vetë, para se t’i pyesin)**
- Demoja: vetëm PostgreSQL, vetëm të dhëna «small», n = 2, një VM me 2 vCPU, disk virtual (jo fizik).
- H2.* nuk testohen ende (duhen të dhëna më të mëdha se RAM); MariaDB vjen në matricën e plotë.
- Nuk mbulojmë TLS, menaxhimin e çelësave, analitikë me scan të madh, integritetin.

**Çfarë NUK thuhet kurrë:** numra të ardhur nga provat (`smoke`, `make test`, `rehearsal`); «LUKS është X % më i ngadaltë» pa treguar n dhe CV; arsye të shpikura për një anomali; që laboratori jep rezultate të MariaDB (ende s’është matur).

---

## HAPI 11 — Pas demos

1. Dërgo te T4-B dhe T4-C (Group A ndan të dhënat e papërpunuara në Demo): `results/runs.csv`, `storage.csv`, `threat_canary.csv`, `env.txt`.
2. Arkivo: `mv results results_demo_week2 && git add -A && git commit -m "Demo data (week 2)"`. Të dhënat e Demos **nuk përzihen** me matricën finale.
3. Prapë në `lab/`: matrica e plotë nis me `sudo env T4A_DEVICE=$DISK T4A_CONFIRM_WIPE=yes DBMS=pg make perf` (hapat janë te `docs/HAP_PAS_HAPI.md`, Faza 6).

---

## Çdo gabim i mundshëm → çfarë të bësh

| Simptomë | Çfarë bën |
|---|---|
| `aes` nuk del në `/proc/cpuinfo` | shih Hapi 1 (Hyper-V / CPU passthrough), mos mat |
| `refusing … T4A_CONFIRM_WIPE` | ke harruar `T4A_CONFIRM_WIPE=yes` (është mbrojtje) |
| `pg_ctl: could not start server` / «address already in use» | proces i mbetur nga një ekzekutim i ndërprerë: `sudo docker rm -f t4a-pg`, pastaj përsërite të njëjtën komandë (e bën edhe vetë në fillim) |
| `Permission denied` te `results/tables` | `sudo chown -R $USER: results secrets` |
| `make smoke` ose `make demo` dështon me gabim Docker | `sudo docker ps -a`, `sudo systemctl status docker`; dërgoma `tail -40 demo.log` |
| TPS shumë i ndryshëm midis përsëritjeve (CV > 5 %) | shënoje dhe raportoje (analiza e shënon vetë). **Mos fshi runs** pse nuk të pëlqejnë; përsëritje lejohet vetëm për dështim të infrastrukturës (disk i plotë, container i rrëzuar) |
| `analyze` refuzon të dhënat | ka `smoke`/sintetike në `results/`; është mbrojtja. Fshi `results/smoke`, ose kontrollo që po përdor `results/` real |
