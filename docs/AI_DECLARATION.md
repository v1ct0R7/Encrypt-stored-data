# Deklarata e përdorimit të AI (kërkohet nga detyra — seksioni Acknowledgements)

Detyra kërkon: *«Declare any AI tool used for writing or code in an Acknowledgements section.»* Fabrikimi ose ndryshimi i të dhënave = **0 pikë për gjithë detyrën**.
Ky skedar përputhet me seksionin «Acknowledgements and AI-use declaration» të artikullit (`03_FINAL_java4/paper/main.tex`). Përditësuar më 6 dhjetor 2026.

## Çfarë bëri asistenti AI (Claude, Anthropic)

1. Hartoi skriptat e laboratorit (`lab/scripts`, `lab/sql`, `lab/config`), kodin e analizës (`lab/analysis/analyze.py`) dhe testet (`lab/tests`).
2. Hartoi strukturën dhe tekstin e raportit të Demos dhe të artikullit (`02_DEMO_java2`, `03_FINAL_java4`), përfshirë Results dhe Discussion pasi ne i dhamë të dhënat e matura, hartën e kërcënimeve dhe paragrafët që lidhin rezultatet me nën-temat T4-B dhe T4-C (numrat e tyre i morëm nga skedarët e atyre grupeve).
3. Na udhëzoi hap pas hapi gjatë ekzekutimit të laboratorit dhe na shpjegoi konceptet, përfshirë një udhëzues në shqip. **Nuk pati akses në VM-në tonë.**
4. Ekzekutoi skriptën e analizës (`analyze.py`) mbi skedarët e papërpunuar që ne i kopjuam nga VM-ja dhe i ngarkuam; tabelat dhe figurat e artikullit vijnë nga ai ekzekutim.
5. Ekzekutoi një provë të vogël (`make rehearsal`) në sandbox-in e vet me të dhëna sintetike për të testuar skriptat. Ato rezultate janë të shënuara `data_origin=smoke`; analiza i refuzon dhe **nuk përdoren në asnjë tabelë ose figurë**.
6. Gjeti burime shkencore përmes kërkimit në internet dhe verifikoi titullin, autorët, vendin dhe vitin në faqet e botuesit (shih komentet në `references.bib`). **Nuk i ka lexuar punimet e plota.**

## Çfarë bëmë ne

* Ekzekutuam vetë laboratorin në VM-në tonë. **Të gjitha matjet në artikull vijnë nga ekzekutimet tona** të skriptave të publikuara (120 ekzekutime të performancës dhe 54 vëzhgime të kërcënimeve).
* Kopjuam rezultatet nga VM-ja dhe i ngarkuam për analizë.
* I lexuam abstraktet e burimeve që citohen.
* E rishikuam kodin dhe tekstin, e ekzekutuam kodin dhe marrim përgjegjësi të plotë; do t'i mbrojmë në mbrojtje.

## Tekst për Acknowledgements (anglisht, siç është në `main.tex`)

> We used Claude (Anthropic) as an AI assistant. It drafted the lab scripts and the analysis code; it drafted the structure and text of this manuscript, including the results and discussion after we supplied the measured data; it guided us step by step while we ran the lab; and it explained concepts to us. It also ran a small rehearsal on synthetic data in its own sandbox to test the scripts, and it ran the released analysis script on the raw result files that we copied from our VM and uploaded; it did not have access to our VM. It searched the web for references and checked their titles, authors, venues and years against the publishers' pages, but it did not read the full papers.
>
> The smoke-test runs that we executed on the VM and the sandbox rehearsal are not used in any table or figure. All reported measurements were produced by running the released scripts on our own VM; we reviewed, ran and take responsibility for all code, numbers and text.
