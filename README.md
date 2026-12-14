# Sa kushton vërtet enkriptimi i të dhënave në prehje?

**Projekti T4-A** · *Software and Database Security* (MSc Siguria Kibernetike, Universiteti FSHN) · Elvis Murati, Evis Xhafa

*English summary:* we compare disk-level (LUKS), DBMS-level (MariaDB InnoDB encryption) and column-level (PostgreSQL `pgcrypto`) encryption at rest on the same VM, data and OLTP workload (120 real runs: throughput, latency, CPU, storage) and check with planted canary strings which threat each option really stops (54 observations). The paper is in `paper/`, all code and the raw measurements are in `lab/`.

---

## Në pak fjalë

Kur një databazë ruan të dhëna të ndjeshme, ato mund të ruhen të shifruara në disk («enkriptim në prehje»). Ne i bëjmë dy pyetje, me matje të vërteta në të njëjtat kushte:

1. **Sa e ngadalëson punën** secila mënyrë enkriptimi?
2. **Nga cilët rreziqe mbron vërtet** secila: disku i vjedhur, backup-i i rrjedhur, administratori kurioz (DBA)?

Tri mënyrat që krahasuam:

| Mënyra | Ku ndodh enkriptimi | Si e provuam |
|---|---|---|
| **LUKS** (PostgreSQL dhe MariaDB) | në gjithë diskun, nën sistemin e skedarëve (`dm-crypt`) | volum LUKS2, `aes-xts-plain64`, çelës 512 bit (AES-256) |
| **MariaDB native** | brenda databazës, në tablespace-t e InnoDB | `innodb_encrypt_tables=FORCE`, `innodb_encrypt_log=ON` |
| **pgcrypto** (PostgreSQL) | në një kolonë, me funksione SQL | `pgp_sym_encrypt` / `pgp_sym_decrypt` te kolona e ndjeshme |

Për secilën DBMS krahasimi bëhet me **të njëjtën DBMS pa enkriptim** (konfigurimi `none`, «baza»).

## Pyetjet kërkimore

* **RQ1** Sa është overhead-i në shpejtësi (TPS) dhe latencë i enkriptimit në nivel disku, DBMS-je dhe kolone?
* **RQ2** Si ndryshon ky overhead me madhësinë e të dhënave (brenda RAM-it / më e madhe se RAM-i) dhe me përzierjen lexime/shkrime (90 % / 50 % lexime)?
* **RQ3** Cilat kërcënime i ndalon vërtet secila mënyrë?

Shtatë hipotezat (H1.1 … H3.1) dhe pragjet e tyre u shkruan dhe u ruajtën në Git **para** matjeve (commit `53a3474`, 5 dhjetor 2026, 16:43 UTC); shih `docs/HYPOTHESES.md`.

## Çfarë u bë

1. **Laboratori.** Një makinë virtuale (VirtualBox, 2 vCPU, 1642 MB RAM, Ubuntu 26.04.1, AES-NI e ekspozuar) me një disk matjesh të dedikuar 30 GB. PostgreSQL 17.12 dhe MariaDB 11.4.14 në Docker, me imazhet e ngrira me digest (`lab/config/pinned_versions.env`). Skriptat bëjnë çdo matje automatikisht dhe njësoj çdo herë.
2. **Të dhëna sintetike.** Tabela `customer`; «e vogël» = 200 000 rreshta (hyn në RAM), «e madhe» = 12 milionë rreshta (3,6–4,7 GiB, 2,3–2,9 herë RAM-i). Asnjë e dhënë reale.
3. **Ngarkesa.** Lexime dhe përditësime pikësore, 16 klientë, ngrohje 30 s + matje 120 s; dy përzierje (90 % dhe 50 % lexime). Para çdo matjeje: pastrohet cache-i i faqeve të OS dhe riniset databaza.
4. **Matrica: 120 matje** = 6 konfigurime × 2 madhësi × 2 përzierje × 5 përsëritje (rreth 5,5 orë matje; 162,6 milionë transaksione). Renditja përzihet në dy nivele me farë të fiksuar (konfigurimet e çdo DBMS, pastaj 20 matjet e çdo konfigurimi): është e riprodhueshme dhe e rinisshme, por nuk është një permutim i të 120 matjeve (shih kufizimet).
5. **Testi i sigurisë me kanarina (54 vëzhgime).** Dy vargje sintetike vendosen në rreshtin 1 (njëri në kolonën e ndjeshme, tjetri në një kolonë që asnjë mënyrë nuk e enkripton). Pastaj shohim nëse vargu gjendet në atë që merr një sulmues: disku i vjedhur, backup logjik, backup fizik, `SELECT` nga DBA, DBA që e lexon çelësin. Parashikimet u shkruan para matjeve (`lab/threat/expected.csv`).
6. **Analiza me kod.** `lab/analysis/analyze.py` llogarit overhead-in, intervalet e besimit 95 % (bootstrap), testet Welch dhe Mann–Whitney, madhësinë e efektit (Hedges *g*) dhe rregullimin Holm, dhe e vlerëson mekanikisht çdo hipotezë. Të gjitha tabelat dhe figurat e punimit krijohen prej andej; punimi nuk ka numra të shkruar me dorë.
7. **Punimi IEEE** (`paper/`, anglisht; përkthimi shqip te `paper/shqip/`) dhe kjo paketë replikimi.

## Rezultatet kryesore

**RQ1 · humbja e shpejtësisë (TPS) kundrejt bazës së së njëjtës DBMS, në %** (pozitive = humbje, negative = më shpejt se baza; mesatare e 5 përsëritjeve; intervalet janë te `lab/results/tables/overhead.csv` dhe te punimi):

| Konfigurimi | të vogla, 90 % lexime | të vogla, 50 % | të mëdha, 90 % | të mëdha, 50 % |
|---|---:|---:|---:|---:|
| PostgreSQL + LUKS | 1,2 | 3,0 | −6,4 | −3,8 |
| PostgreSQL + pgcrypto | **70,9** | **38,4** | 29,6 | 7,7 |
| MariaDB + LUKS | −6,6 | 6,1 | 4,4 | −7,7 |
| MariaDB native | −5,8 | 5,6 | 9,4 | −9,4 |

* Kur të dhënat hyjnë në RAM, **LUKS dhe enkriptimi native i MariaDB janë të lirë**: ndryshimi i matur është nga −7 % deri +6 %, dhe kufiri i sipërm i intervalit të besimit mbetet nën 10 % në të gjashtë qelizat.
* **`pgcrypto` është shumë më i shtrenjtë**: humb 38 % të shpejtësisë me 50 % lexime dhe 71 % me 90 % lexime (të dhëna të vogla). CPU-ja e zënë e VM-së shkon nga 41,2 % në 78,7 % (50 % lexime) dhe nga 90,0 % në 99,0 % (90 % lexime): shifra ekzekutohet për çdo rresht brenda motorit SQL.
* Vlerat negative nuk janë përfitim nga enkriptimi (enkriptimi nuk e përshpejton databazën). Te MariaDB me të dhëna të vogla dhe 90 % lexime (−6,6 % dhe −5,8 %) i lexojmë si efekt blloku i dizajnit (çdo konfigurim matet si bllok kohor) dhe si kufi i asaj që një krahasim mund të zgjidhë këtu (rreth 6 %). Te të dhënat e mëdha shkaku është baza e paqëndrueshme (shih më poshtë).
* Te të dhënat më të mëdha se RAM-i tri nga katër bazat pa enkriptim shpërndahen fort (CV 16–22 %), prandaj intervalet janë të gjera (deri në ±19 pikë përqindjeje) dhe **një overhead mbi 10 % nuk mund të përjashtohet** në disa qeliza (p.sh. PostgreSQL + LUKS me 50 % lexime: [−27,4; 10,1] %; MariaDB native me 90 % lexime: [2,0; 17,4] %). Vetëm tre intervale përjashtojnë zeron, të gjitha me 90 % lexime: MariaDB LUKS 4,4 %, MariaDB native 9,4 % dhe `pgcrypto` 29,6 %.
* Vendi në disk: `pgcrypto` e zmadhon bazën me 20,1 % (e vogël) dhe 22,2 % (e madhe); LUKS dhe MariaDB native afërsisht 0 %.

**RQ3 · çfarë mbron secila** (E = e ekspozuar, kanarina u gjet; M = e mbrojtur; P = pjesërisht: kolona e ndjeshme e mbrojtur, tjetra jo; — = nuk është e përcaktuar):

| Sulmuesi merr… | PG baza | PG + LUKS | PG + pgcrypto | MariaDB baza | MariaDB + LUKS | MariaDB native |
|---|:-:|:-:|:-:|:-:|:-:|:-:|
| diskun e vjedhur (i mbyllur) | E | **M** | P | E | **M** | **M** |
| backup logjik (`pg_dump` / `mariadb-dump`) | E | E | P | E | E | E |
| backup fizik (`pg_basebackup` / `mariadb-backup`) | E | E | P | E | E | **M** |
| `SELECT` nga DBA | E | E | P | E | E | E |
| DBA + çelësi i ruajtur në databazë | E | E | E | — | — | — |

* LUKS ndalon **vetëm diskun e vjedhur**. MariaDB native ndalon edhe **kopjen fizike**. Vetëm `pgcrypto` ia fsheh vlerën një DBA-je, **por vetëm derisa çelësi nuk ruhet në databazë**: kur çelësi është një cilësim i databazës, mbrojtja humbet.
* Të 54 parashikimet e shkruara paraprakisht u konfirmuan (54 nga 54).

**Hipotezat** (verdikti mekanik): H1.1 mbështetet (4/4 qeliza), H1.2 mbështetet (2/2), H1.3 pjesërisht (3/4), H2.1 pjesërisht (2/6), H2.2 nuk mbështetet (0/2), H2.3 nuk mbështetet (0/3), H3.1 mbështetet (54/54). Katër nga shtatë nuk dolën të plota, dhe kjo raportohet hapur: një hipotezë e pambështetur është gjetje e vlefshme.

## Çfarë nuk mund ta themi

* Një VM, një makinë, pesë përsëritje për qelizë: intervalet janë të gjera dhe rezultatet nuk transferohen te harduer tjetër, te disk jo i virtualizuar ose te skanime analitike.
* Çdo konfigurim është matur si një bllok kohor, kështu që një ngadalësim i ngadaltë i hostit nuk shpërndahet mes konfigurimeve; prandaj krahasojmë vetëm raporte brenda së njëjtës DBMS, dhe PostgreSQL me MariaDB nuk renditen mes tyre (ngarkuesit janë të ndryshëm: `pgbench` kundrejt `sysbench`).
* Blloku MariaDB LUKS u ndërpre një herë, pas matjes së parë, nga një ndërprerje aksidentale e terminalit. Matja në vazhdim kishte përfunduar normalisht dhe u ruajt; vëllimi LUKS u rindërtua, të dhënat u ngarkuan sërish (madhësi identike e bazës) dhe 19 matjet e mbetura u bënë rreth 3,5 orë më vonë (shih kohët në `runs.csv`). Detajet janë te punimi dhe te `docs/Shpjegimi_i_projektit.pdf`.
* Testi me kanarina provon praninë e një vargu, jo mungesën e çdo rrjedhjeje; menaxhimi i çelësave nuk vlerësohet.

## Struktura e repos

```
README.md                      kjo faqe
Makefile                       pika hyrëse (deleguese te lab/Makefile)
docs/
  Shpjegimi_i_projektit.pdf    shpjegimi i plotë i projektit, nga zero (37 faqe)
  HYPOTHESES.md                hipotezat dhe pragjet e shkruara para matjeve
  THREAT_MAP.md                harta e kërcënimeve: çfarë mbron secila shtresë
  AI_DECLARATION.md            deklarata e përdorimit të asistentit AI
paper/
  main.tex, references.bib     punimi IEEE (anglisht, versioni final)
  generated/, figures/         tabelat dhe figurat që krijon analiza
  shqip/                       përkthimi i plotë në shqip (numrat identikë)
lab/                           paketa e replikimit
  Makefile                     make pin | env | perf | threats | analyze | paper | all | test
  config/                      baseline.env (të gjithë parametrat), pinned_versions.env (digest-et)
  docker/                      imazhi i sysbench
  sql/                         skemat dhe ngarkesa (pgbench, sysbench/Lua)
  scripts/                     volumi, ngarkimi i të dhënave, matjet, testi i kërcënimeve
  analysis/                    analyze.py (statistika, tabela, figura), summary.py
  threat/expected.csv          parashikimet e fiksuara para testit të sigurisë (54 rreshta)
  tests/                       prova të kodit të analizës me të dhëna SINTETIKE (jo rezultate)
  results/                     të dhënat e matura: runs.csv (120 matje), storage.csv,
                               threat_canary.csv (54 vëzhgime), env.txt, raw/ (dalja e papërpunuar
                               e çdo matjeje), tables/ (tabelat e analizës), logs/
  preliminary_runs/            12 matjet e para me dorë; nuk përdoren askund
```

## Si ta përsërisësh

**Vetëm analiza** (pa VM): nga të dhënat e matura, tabelat dhe figurat rigjenerohen identike.

```bash
cd lab
make analyze      # lab/results/*.csv  ->  paper/generated, paper/figures, lab/results/tables
make summary      # tabelat si tekst të lexueshëm
make paper        # kompilon punimin (duhet klasa IEEEtran; ose ngarkoje paper/ në Overleaf)
```
Duhen Python 3 me numpy, pandas, scipy, matplotlib.

**Eksperimenti i plotë** (matje të reja). Kërkesat: Ubuntu 26.04.1 LTS në VM (2 vCPU, rreth 2 GB RAM, AES-NI e ekspozuar), një **disk virtual i dedikuar bosh** (p.sh. `/dev/sdb`, 30 GB; *fshihet*), Docker, `cryptsetup`, Python 3 me paketat e mësipërme.

```bash
cd lab
sudo make pin                                              # ngrin tag-et e imazheve në digest
sudo T4A_DEVICE=/dev/sdb T4A_CONFIRM_WIPE=yes make all     # mjedisi + 120 matjet + testet e kërcënimeve + analiza + punimi
```
Hapat veç e veç: `make env`, `make perf`, `make threats`, `make analyze`, `make paper`. Matrica është e rinisshme: matjet e regjistruara kalohen.

**Prova pa Docker dhe pa LUKS** (vetëm për të kontrolluar skriptat; asnjëherë rezultate):

```bash
cd lab
make test             # kodi i analizës mbi të dhëna SINTETIKE (me filigranë, i refuzuar për punimin)
sudo make rehearsal   # matje të shkurtra kundër një PostgreSQL lokal, shënuar data_origin=smoke
```

## Rregullat e integritetit që janë në kod

* Analiza pranon vetëm rreshta me `data_origin=real`. Provat e shpejta (`smoke`) dhe të dhënat sintetike refuzohen, dhe nuk mund të shkruhen në dosjen `paper/`.
* Hipotezat dhe pragjet u ruajtën në Git para matjes së parë (`docs/HYPOTHESES.md`); asnjë prag nuk u ndryshua pas shikimit të të dhënave. Teksti i atij skedari është i pandryshuar nga commit-i `53a3474` (prandaj përmend emra të vjetër si «Demo» dhe `results_demo_week2/`; matjet e para me dorë tani janë te `lab/preliminary_runs/`); vetëm shënimi në fund u shtua më vonë.
* Asnjë rresht nuk u hoq pas matjes. Qelizat me CV mbi 5 % shënohen dhe diskutohen në punim.
* Të gjitha sekretet (çelësat, fjalëkalimet) janë vlera sintetike të hedhshme, të krijuara në `lab/secrets/` (jashtë Git-it); vargjet-kanarinë janë sintetike.

## Etika dhe AI

Vetëm sisteme tonat dhe të dhëna sintetike; asnjë exploit ose mjet sulmi: skenarët e kërcënimit lexojnë vetëm diskun dhe backup-et tona. Përdorimi i asistentit AI (Claude, Anthropic) është deklaruar në `docs/AI_DECLARATION.md` dhe në seksionin e falënderimeve të punimit.
