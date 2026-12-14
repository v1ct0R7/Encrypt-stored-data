# Deklarata e përdorimit të AI

Detyra kërkon që çdo mjet AI i përdorur për shkrim ose kod të deklarohet në seksionin *Acknowledgements*. Teksti më poshtë është i njëjtë me atë të punimit (seksioni «Acknowledgements and AI-use declaration»).

## Teksti i punimit (anglisht)

> We used Claude (Anthropic) as an AI assistant. It drafted the lab scripts and the analysis code; it drafted the structure and text of this manuscript, including the results and discussion after we supplied the measured data; it guided us step by step while we ran the lab; and it explained concepts to us. It also ran a small rehearsal on synthetic data in its own sandbox to test the scripts, and it ran the released analysis script on the raw result files that we copied from our VM and uploaded; it did not have access to our VM. It searched the web for references and checked their titles, authors, venues and years against the publishers' pages, but it did not read the full papers.
>
> The smoke-test runs that we executed on the VM and the sandbox rehearsal are **not** used in any table or figure. All reported measurements were produced by running the released scripts on our own VM; we reviewed, ran and take responsibility for all code, numbers and text.

## Në shqip

Kemi përdorur Claude (Anthropic) si asistent AI. Ai hartoi skriptet e laboratorit dhe kodin e analizës, strukturën dhe tekstin e punimit (përfshirë rezultatet dhe diskutimin, pasi ne i dhamë të dhënat e matura), na udhëzoi hap pas hapi gjatë punës në laborator dhe na i shpjegoi konceptet. Ai ekzekutoi një provë të vogël me të dhëna sintetike në sandbox-in e vet për të testuar skriptet, dhe e ekzekutoi skriptin e publikuar të analizës në skedarët e papërpunuar që ne i kopjuam nga VM-ja jonë; ai nuk kishte qasje në VM-në tonë. Kërkoi në ueb për burime dhe i kontrolloi titujt, autorët, vendet e botimit dhe vitet kundrejt faqeve të botuesve, por nuk i lexoi punimet e plota.

Provat e shpejta (smoke) që ekzekutuam në VM dhe prova në sandbox **nuk** përdoren në asnjë tabelë apo figurë. Të gjitha matjet e raportuara u prodhuan duke ekzekutuar skriptet e publikuara në VM-në tonë; ne i shqyrtuam, i ekzekutuam dhe marrim përgjegjësi për të gjithë kodin, numrat dhe tekstin.

## Çfarë mbrojnë rregullat e kodit

* Analiza i refuzon rreshtat që nuk kanë `data_origin=real` (provat e shpejta dhe të dhënat sintetike nuk mund të hyjnë në punim).
* Çdo numër dhe tabelë e punimit krijohet nga `lab/analysis/analyze.py`; nuk ka numra të shkruar me dorë.
