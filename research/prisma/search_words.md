# PRISMA search words

Written and tested on 23 Dec 2026. "Test hits" = OpenAlex, title + abstract, 2018 onwards. Your numbers will be different.

## Scopus (try this first)

Scopus > Advanced document search. Paste one, search, write the number of results in the table at the bottom, then Export > CSV > tick **Citation information** and **Abstract**.
Save as `exports/scopus_R1.csv` and so on.

**R1** (test hits: 21)

```
TITLE-ABS-KEY("Monte Carlo" AND (WebGPU OR WebAssembly OR WebGL OR JavaScript OR "web browser") AND (radiation OR dose OR particle)) AND PUBYEAR > 2017
```

**R2** (test hits: 119)

```
TITLE-ABS-KEY("Monte Carlo" AND GPU AND dose AND (photon OR radiotherapy)) AND PUBYEAR > 2017
```

**R3** (test hits: 79)

```
TITLE-ABS-KEY("Monte Carlo" AND "dose engine" AND (validation OR benchmark OR "gamma index")) AND PUBYEAR > 2017
```

**R4a** (test hits: 461)

```
TITLE-ABS-KEY(WebGPU OR WGSL) AND PUBYEAR > 2017
```

**R4b** (test hits: 54)

```
TITLE-ABS-KEY("Monte Carlo" AND GPU AND ("single precision" OR "floating point" OR "mixed precision" OR "rounding error")) AND PUBYEAR > 2017
```

**R5** (test hits: 359)

```
TITLE-ABS-KEY(("formal verification" OR "theorem prover" OR "proof assistant") AND (radiotherapy OR radiation OR GPU OR "scientific computing")) AND PUBYEAR > 2017
```

**R6** (test hits: 355)

```
TITLE-ABS-KEY(("large language model" OR "large language models" OR "AI agent") AND (Geant4 OR "Monte Carlo simulation" OR "simulation code" OR "scientific code")) AND PUBYEAR > 2017
```

**R7** (test hits: 135)

```
TITLE-ABS-KEY(("deep learning" OR "neural network") AND "Monte Carlo" AND dose AND (denoising OR surrogate OR "dose prediction")) AND PUBYEAR > 2017
```

## ScienceDirect (only if Scopus does not open)

Advanced search > put the words in **Title, abstract or author-specified keywords**, and `2018-2026` in **Year(s)**. Export > RIS. Save as `exports/sciencedirect_R1.ris` and so on.

**R1**

```
"Monte Carlo" AND (WebGPU OR WebAssembly OR WebGL OR JavaScript OR "web browser") AND (radiation OR dose OR particle)
```

**R2**

```
"Monte Carlo" AND GPU AND dose AND (photon OR radiotherapy)
```

**R3**

```
"Monte Carlo" AND "dose engine" AND (validation OR benchmark OR "gamma index")
```

**R4a**

```
WebGPU OR WGSL
```

**R4b**

```
"Monte Carlo" AND GPU AND ("single precision" OR "floating point" OR "mixed precision" OR "rounding error")
```

**R5**

```
("formal verification" OR "theorem prover" OR "proof assistant") AND (radiotherapy OR radiation OR GPU OR "scientific computing")
```

**R6**

```
("large language model" OR "large language models" OR "AI agent") AND (Geant4 OR "Monte Carlo simulation" OR "simulation code" OR "scientific code")
```

**R7**

```
("deep learning" OR "neural network") AND "Monte Carlo" AND dose AND (denoising OR surrogate OR "dose prediction")
```

## IEEE Xplore (optional, for R4, R5 and R6)

Use the ScienceDirect words in Advanced Search > Command Search. Set the years to 2018-2026.

## Results log

| Search | Database | Date | Results | File |
|---|---|---|---|---|
| R1 | Scopus | | | |
| R2 | Scopus | | | |
| R3 | Scopus | | | |
| R4a | Scopus | | | |
| R4b | Scopus | | | |
| R5 | Scopus | | | |
| R6 | Scopus | | | |
| R7 | Scopus | | | |
