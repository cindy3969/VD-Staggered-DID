# VD patent outcomes through December 2025

This directory adds an application-level snapshot and a rerun of the cross-sectional Table 3. The underlying archive and prior specifications are preserved. The observation date is December 31, 2025. The most recent eligible VD or reference year is 2021. Each firm's outcome includes filings in the three subsequent calendar years, excluding the reference year. Filings in 2025 are kept in the inventory only.

## Sources and limitations

The starting point is the [archived application inventory](../claude_replication_reference/data/application_level_list_through2024_used.csv) at commit aa17bf925eca958e679758e8537c51e0534a080d, with local ownership screening. Of 40,458 historical records, the ownership review removed 946 distinct-owner links. The remaining 39,512 include 596 pre-2010 filings outside the analysis. Grant evidence was reconciled with the [2024 PatentsView archive](https://zenodo.org/records/15783125), including 17 earlier grant flags with documented grants that the prior file had coded as zero.

The PFW source is a [public redistribution of USPTO Patent File Wrapper records](https://huggingface.co/datasets/trentmkelly/uspto-patent-data/tree/08e7fdf7ec5fe0f21a022f3d83434f0f4a91092c). Direct USPTO API access was unavailable. All 275 Parquet files were downloaded and checked against the pinned LFS SHA-256 values. The scan read 2,707,938 rows. The source is a later extract filtered by event dates. It cannot reconstruct exactly what was available to a researcher on December 31, 2025. In particular the PFW supplement covers filing cohorts from 2021, so grants issued in 2025 on earlier applications may be missing. This limitation is relevant to early outcomes and the lag distribution.

PFW utility applications qualify with an A1 publication or grant by the cutoff. The original 2024 ownership decision takes priority for existing application numbers. New IDs use a unique normalized applicant name of at least eight alphanumeric characters, a supported historical name or a project alias. Conflicting, previously rejected, short unverified and pre-founding candidate links are held out. Exclusions from earlier owner review are not added back. Applicants may differ from assignees, and matching coverage changes across source vintages. The update adds 17,923 applications, including records publicly available before 2025 but missed by earlier linkage. It identifies 808 additional grants for existing filings. Among retained prior links, 702 filing dates differ between the sources, including 680 filing-year differences, and eight have conflicting nonempty owner mappings. The primary analysis keeps historical dates for these links. The alternative date analysis uses PFW filing years.

## Public data

The compressed CSV contains 56,839 distinct 2010–2025 filings and 40,939 grants observed by the cutoff. Each row corresponds to one US application number. The fields are application_id, full_firm_id, filing_date, publication_date, grant_date, source, pfw_filing_year and archived_alias. Dates refer to the earliest supported dates in the merged sources. Empty dates mean that no qualifying event was observed. The source field distinguishes prior_only, prior_plus_PFW and PFW_added. The last column flags links added solely through the project alias list. The archive SHA-256 is 1b8470b83d6e39d91b052650b9e6b6fe91a55fd9983d1162f7033068da80cc5a.

Run `python restore_patents.py` in this directory with pandas and NumPy to regenerate the analysis CSVs. The three scripts fetch_pfw.py, scan_pfw.py and merge_2025.py document the full upstream collection. A full rescan also requires PyArrow and the local adjudication and name-link files, the historical grant extract and the firm crosswalk. Proprietary financing histories, the raw PFW shards, review labels, and individual matched samples are excluded from this branch.

## Grant lag correction

Following [Fang, Tian and Tice (2014), pp. 2090–2091](https://eng.pbcsf.tsinghua.edu.cn/__local/6/59/95/9396EDA9C7FE5D6575C716FA3E5_2C2C4231_6A567.pdf?e=.pdf) and [Chu, Tian and Wang (2019), p. 2449](https://eng.pbcsf.tsinghua.edu.cn/__local/D/4A/DC/42B307CF583ED8D509F18764818_A6FBFDC7_5679D.pdf?e=.pdf), the denominator is a cumulative distribution of years to grant among granted applications. The choice of reference cohorts below is specific to this project.

The primary calibration shifts the six-year historical block in Fang et al. forward by 19 years. It pools 8,327 grants with both filing and grant years in 2014–2019. For filing year y, the weight equals 1 divided by the empirical fraction with grant year minus filing year at most 2025 minus y. The firm outcome is log of one plus the sum of these weights for observed grants in t+1 through t+3. The 2024 weight is 2.601. A sensitivity calibration uses 11,886 observed grants on 2010–2017 applications with follow-up through 2025. Its 2024 weight is 5.432. The first block omits longer lags by construction, and the second may reflect earlier examination conditions. Neither approach imputes filings to firms with no observed grants or corrects unidentified applicants. See weights.csv and lag_distribution.csv.

## Matching and regression

Run `do run_all.do` in Stata 19 from this directory with psmatch2, reghdfe and esttab, after restoring the patent inputs and local firm inputs. The optional first argument is the V6 workbook. Without it, the V6 scored roster is reloaded and obsolete scores are discarded. covariates.dta supplies the stable ID crosswalk, aligned funding, financing rounds and later-stage indicator. old_pairs.dta is built from the earlier V7 sample by variants.py. These firm-level inputs remain local. The Stata scripts adapt the original V6 matching and v3 Table 3 code. The historical V6 roster corrections and pseudo-year equal to founding year plus five remain in place. All matching variants apply the cutoff before scoring. The 7,316 firms include 1,242 treated by 2021, of which 22 lack required funding. There are 5,131 eligible controls.

| Results folder | Interpretation |
|---|---|
| v6_2440 | V6 prior application count and 1:1 nearest-neighbor logit matching without replacement. Omits the common-support exclusion to retain 1,220 pairs. Two treated scores exceed the maximum control score. |
| v6_common | Original V6 matching covariates and common-support restriction. Retains 1,218 pairs. |
| historical2440 | Refit the historical 1,220-pair procedure using prior application presence. |
| frozen2440 | Keep all original V7 pairs and rebuild patent outcomes and the prior application indicator. |
| pfw_dates | Repeat the prior-presence procedure using PFW filing years where available. |
| strict_link | Repeat the prior-presence procedure omitting supplemental links based solely on archived aliases. |

The v3 regressions include prior filing activity, late funding stage, log funding, financing rounds and region, industry and founding-year fixed effects. Standard errors are heteroskedasticity-robust. The reference year is not exactly matched. The comparison file reports the VD coefficient from model 1 and interactions from model 4. The outcome codes ln_grantedbyfiling_norm_win3, ln_mature, ln_unadjusted, and ln_observed refer to the main lag correction, alternative calibration, raw grants, and all observed applications respectively. In all cases, the count is transformed using log(1 + count). The firm composition and the estimates can change when the propensity model is re-estimated. This is a sensitivity analysis, not a causal attribution of the change to the extra year of data.

