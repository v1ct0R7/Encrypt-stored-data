# Demo live 10 minuta (e premte 4.12) — skenari minutë për minutë

**Rubrika (6 pikë):** RQ + hipoteza (2) · laborator i pinned që ekzekutohet live, skriptat e mbledhjes funksionojnë (2) · matje reale + ≥ 6 burime, ≥ 3 të recensuara (2).
Folësi i parë = Student B (pyetjet, hipotezat, rezultatet). Folësi i dytë = Student A (laboratori, ekzekutimi live). Ndërrojini rolet në pjesën e pyetjeve.

## Para demos (e mërkurë–e enjte)

☐ VM-ja ndizet dhe `docker ps` është bosh ☐ `sudo make env` është ekzekutuar këtë javë ☐ `results/` (demo) ka të dhëna reale ☐ `make analyze-demo` ka prodhuar tabelat dhe raporti kompilon
☐ **Video rezervë** (2–3 min) e një ekzekutimi të plotë ☐ terminali ka font të madh ☐ kohëmatës në telefon ☐ rezervë: pamje ekrani të tabelave

## Skenari

| Minuta | Kush | Çfarë thuhet / bëhet | Çfarë shfaqet |
|---|---|---|---|
| 0:00–1:00 | B | Problemi: «Disku i vjedhur, backup-i i rrjedhur, DBA kurioz.» Tre mënyra për të enkriptuar; askush nuk i krahason në të njëjtin hardware. Tre RQ. | slajd 1: pyetjet |
| 1:00–2:00 | B | Hipotezat H1.1–H3.1 **të commit-uara para matjeve** (tregoje commit-in në Git). Pragjet (10 %, ±5 pp) dhe pse. | `docs/HYPOTHESES.md` + `git log` |
| 2:00–3:00 | A | Laboratori: VM, Docker me digest-e, një disk, LUKS vs plain me të njëjtin ext4, workload-i identik. `baseline.env` = çdo parametër në një vend. | `lab/config/baseline.env`, `results/env.txt` (AES-NI!) |
| 3:00–3:15 | A | **Nise live:** `cd ~/T4A_project/lab && sudo env T4A_DEVICE=$DISK T4A_CONFIRM_WIPE=yes SMOKE=1 ONLY_SIZES=small ONLY_CONFIGS="none luks" DBMS=pg scripts/run_matrix.sh` (~3 min; para demos: `sudo rm -rf results/smoke`) | terminal 2 |
| 3:15–5:15 | A | Ndërkohë shpjego një ekzekutim: cache bosh → rinisje → ngrohje → matje; pse rend i rastësishëm me seed; pse 5 përsëritje. | diagram i vogël ose `run_pg.sh` |
| 5:15–7:15 | B | **Rezultatet e para** (n = 2, nga `make analyze-demo`): tabela e overhead-it, figura. Thuaj ndershmërisht: «n = 2, intervalet nuk janë ende informative; H2.* kërkojnë të dhënat e mëdha.» | `generated/table_overhead.tex` (PDF), figura |
| 7:15–8:45 | A | **RQ3:** shfaq `results/threat_canary.csv` (canary u gjet / nuk u gjet në disk, dump, backup). Pastaj live (kur komanda e minutës 3:00 ka mbaruar): `sudo scripts/demo_dba.sh` (~30 s) → `SELECT pii` jep ciphertext, `SELECT app_read(1)` jep tekst të qartë, dhe çelësi shfaqet në cilësimet e databazës (mos skano diskun live: zgjat). | terminal + `threat_canary.csv` |
| 8:45–9:30 | B | Plani: matrica e plotë 120 runs, MariaDB, hartë e kërcënimeve; të dhënat e papërpunuara u dërgohen T4-B dhe T4-C **sot**. Burimet (≥ 6, ≥ 3 të recensuara). | slajd i fundit |
| 9:30–10:00 | të dy | Pyetje nga profesori | — |

## Nëse diçka dështon

* Docker/Rrjeti: kalo në **videon rezervë** dhe thuaj çfarë po shihet; mos kërko të korrigjosh live.
* Komanda zgjat: tregoje `results/smoke/runs.csv` që po mbushet dhe vazhdo me rezultatet e para të gatshme.
* Një numër duket «i çuditshëm»: mos e justifiko me mend. Thuaj «e shënuam, do ta hetojmë me CV dhe me më shumë përsëritje» — kjo është përgjigje e mirë shkencore.

## Pyetje të mundshme nga profesori (përgatiti të dy)

1. *Pse overhead krahasohet vetëm brenda të njëjtit DBMS?* → sepse pgbench dhe sysbench janë mjete të ndryshme; krahasimi PG vs MariaDB do të ishte i padrejtë.
2. *Pse zbrazet cache-i para çdo runi?* → që çdo ekzekutim të nisë nga të njëjtat kushte; përndryshe përsëritja e dytë përfiton nga cache-i i së parës.
3. *Çfarë është 'pre-regjistrim' i hipotezave?* → pragjet u commit-uan para të dhënave; kështu nuk i përshtatim pragjet pas rezultateve.
4. *Pse n = 5 mjafton?* → është minimumi i detyrës; intervalet janë të gjera dhe e themi hapur; vendosim me CI, jo vetëm me p.
5. *Çfarë tregon që LUKS 'nuk mbron' nga DBA-ja?* → pasi volumi është i montuar, çdo proces lexon tekst të qartë; canary gjendet në `SELECT`.
