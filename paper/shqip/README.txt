T4-A: punimi në shqip (përkthim i versionit final anglisht)
=========================================================

Si ta përdorësh në Overleaf
1. Overleaf -> New Project -> Upload Project -> zgjidh T4A_punimi_shqip_overleaf.zip.
2. Menu -> Compiler: pdfLaTeX (TeX Live 2022 ose më i ri; në Overleaf zgjidh versionin më të ri).
3. Kliko Recompile. Skedari kryesor është main.tex.

Çfarë ka brenda
- main.tex         teksti i plotë në shqip (klasa IEEEtran, njësoj si versioni anglisht)
- references.bib   i pandryshuar (titujt e burimeve mbeten në anglisht, siç janë publikuar)
- generated/*.tex  gjashtë tabelat me numrat e njëjtë, por me etiketa shqip dhe presje dhjetore
- figures/*.pdf    figurat e rigjeneruara nga të njëjtat të dhëna (120 ekzekutimet reale), me etiketa shqip

Konventa
- Presje dhjetore (3,0 %) dhe intervale besimi me pikëpresje: [1,1; 5,2].
- Numrat, formulat, kodi, emrat e skedarëve dhe citimet janë pa ndryshim.
- Në tabelën e kërcënimeve: M = e mbrojtur, P = pjesërisht, E = e ekspozuar.

Ku të kontrollosh pas kompilimit
- Titujt "Përmbledhje" dhe "Fjalët kyçe", si dhe "Burimet" dhe "Shtojca": nëse klasa IEEEtran i mban në anglisht, ndryshoji në blloqet \addto\captionsalbanian dhe \renewcommand{\IEEEkeywordsname} në krye të main.tex.
- Numri i faqeve: teksti shqip është rreth 10 % më i gjatë se anglishtja, prandaj mund të dalë 9 faqe në vend të 8.
