# Mbrojtja: 10 minuta prezantim + 5 minuta pyetje (e premte 18.12)

**Rubrika (4 pikë):** Prezantimi 2 (histori e qartë, brenda kohës, rezultatet vizualisht) · Pyetjet 2 (**të dy** studentët përgjigjen me siguri për metodën dhe rezultatet).
Slajdet bëhen **pasi ke numrat përfundimtarë** (Java 4); ky është skeleti. Titujt e slajdeve në anglisht (si punimi); shënimet në shqip. Figurat dhe tabelat merren nga `03_FINAL_java4/paper/figures` dhe `generated` — jo të rishkruara me dorë.

| # | Min | Slajd (titull + përmbajtje) | Kush | Shënim për folësin |
|---|---|---|---|---|
| 1 | 0:45 | **Title + the question**: *What does encryption at rest really cost — and what does it really protect?* | A | një fjali motivuese: disk i vjedhur, backup, DBA; kërkesë GDPR Art. 32 / NIST SC-28 |
| 2 | 1:00 | **Three layers, three RQs**: LUKS · MariaDB native · pgcrypto · RQ1–RQ3 (diagram me 3 shtresa) | A | ku ndodh enkriptimi në çdo rast |
| 3 | 1:00 | **Related work and our contribution**: tabela e shkurtër (Carvalho 2025, Istifan 2022, Daoud 2022, Percona 2026) + «what is new» | B | mos pretendo më shumë nga ç’thotë abstrakti i secilit |
| 4 | 1:30 | **Method**: VM, versionet e pinned, të dhëna small/large, 2 mix, 5 rep, random seeded, cache drop; hipotezat e pre-regjistruara | A | diagrami i një ekzekutimi: cache → restart → warm-up → matje |
| 5 | 1:45 | **RQ1 result**: `fig_overhead_tps` + një fjali për çdo shtresë | B | numrat e saktë me CI nga `table_overhead` |
| 6 | 1:15 | **RQ2 result**: ndryshimi me madhësinë dhe mix-in (`table_scaling`) + storage | B | cila hipotezë u mbështet, cila jo — thuaje hapur |
| 7 | 1:30 | **RQ3 result**: tabela Y/P/N e kërcënimeve + «key next to the data» | A | demonstrimi: LUKS nuk mbron nga DBA; pgcrypto mbron vetëm nëse çelësi është jashtë DB |
| 8 | 0:45 | **Hypotheses scorecard** (`table_hypotheses`) + threats to validity (3 pika) | B | pikat e dobëta: n = 5, një VM, pgp_sym S2K, loop device |
| 9 | 0:30 | **Recommendations + team view**: LUKS + column-level janë plotësuese; lidhja me T4-B (TLS) dhe T4-C (sekrete) | A | një rekomandim praktik |
| 10 | 0:00 | **Replication**: `make all`, repo, README (në slajd rezervë) | — | vetëm nëse pyesin |

**Total ≈ 10:00.** Provo me kohëmatës të paktën 2 herë; prerje e parë kur ke tejkaluar: slajdi 3 dhe 8.

## Pyetje që duhen mësuar (të dy)

| Pyetje | Përgjigje në një fjali |
|---|---|
| Pse enkriptimi në nivel kolone është më i shtrenjtë? | Çdo lexim/shkrim i rreshtit thërret shifrimin në SQL, dhe `pgp_sym_*` bën derivim çelësi për çdo thirrje; LUKS punon vetëm kur bllokimi shkon/vjen nga disku. |
| Pse LUKS kushton më pak kur të dhënat hyjnë në RAM? | Leximet ngrenë nga cache; disku preket vetëm për WAL/checkpoint. |
| Çfarë do të thotë 'CI i bootstrap'? | Interval besimi nga rimostrimi i 5 përsëritjeve 10 000 herë; tregon pasigurinë e overhead-it. |
| Pse Holm? | Bëjmë shumë krahasime; Holm kontrollon probabilitetin e një alarmi të rremë. |
| Çfarë është canary dhe pse nuk është ekzekutim sulmi? | Varg sintetik i vendosur në databazën tonë; vetëm lexojmë diskun/backup-in tonë — asnjë exploit. |
| Si e dini që LUKS ishte vërtet aktiv? | `cryptsetup status` ruhet në `results/luks_status.txt`; disku i skanuar nuk jep canary. |
| Çfarë nuk mbulon studimi? | Analitikë (scan), TLS, hardware pa AES-NI, menaxhimi i çelësave, integriteti. |
| Çfarë do të bënit ndryshe? | Më shumë përsëritje, disk fizik, një variant `pgcrypto` me çelës të papërpunuar për të ndarë koston e S2K. |
