version 19
clear all
set more off
* Run in outputs/pfw2025_v6. An optional first argument names the V6 workbook.
args workbook
if "$variant"=="" global variant "historical2440"
capture mkdir "$variant"
assert inlist("$variant","v6_common","v6_2440","historical2440","frozen2440","pfw_dates","strict_link")

capture log close
log using "$variant/V6_matching.log", text replace
if "`workbook'"!="" {
 import excel using "`workbook'", firstrow clear
}
else {
 use "../psm_final_2820_package/psm_stata_full7316_with_scores.dta", clear
 drop _pscore _treated _support _weight _id _n1 _nn _pdif matched_2820
}
* Stata may import the headers with slightly different legal names.
capture confirm variable OrganizationName
if _rc rename OrganizationNameURL organization_url
capture confirm variable OrganizationName

capture confirm numeric variable VD_Backing
if _rc destring VD_Backing, replace

* Historical treatment definition used for the archived 2,820 sample.
replace VD_Backing = 1 if inlist(OrganizationName,"Dermira","Eargo")
replace VD_Backing = 0 if inlist(OrganizationName,"Cortex","Nomi1")

capture drop ln_Total_Funding_Amount_FirstVD
gen double ln_Total_Funding_Amount_FirstVD = ln(Total_Funding_Amount_FirstVD + 1)

capture confirm numeric variable Founding_Year
if _rc destring Founding_Year, replace
* All controls use the hypothetical reference year Founding Year + 5.
replace VDYear = Founding_Year + 5 if VD_Backing==0
capture confirm numeric variable TimeToFirst_VC
if _rc destring TimeToFirst_VC, replace
capture confirm numeric variable Grant_VD
if _rc destring Grant_VD, replace
capture confirm numeric variable NumberOfFunding_Rounds_FirstVD
if _rc destring NumberOfFunding_Rounds_FirstVD, replace

capture confirm numeric variable Region2
if _rc {
    encode Region2, gen(Region2_n)
    drop Region2
    rename Region2_n Region2
}
capture confirm numeric variable Industry2
if _rc {
    encode Industry2, gen(Industry2_n)
    drop Industry2
    rename Industry2_n Industry2
}

count
assert r(N)==7316
count if VD_Backing==1
assert r(N)==1440
count if VD_Backing==0
assert r(N)==5876

********************************************************************************

isid no
foreach v in priorpatent_VD_2 priorpatentdummy_VD patent_application_win3 patent_application_VD {
 capture drop `v'
}
merge 1:1 no using "covariates.dta", assert(match) nogen
assert VD_Backing==checkvd & VDYear==checkyear & Founding_Year==checkfound
assert Region2==checkreg & Industry2==checkind
assert abs(ln_Total_Funding_Amount_FirstVD-checkln)<.00001 | (missing(ln_Total_Funding_Amount_FirstVD) & missing(checkln))
assert NumberOfFunding_Rounds_FirstVD==checkrounds & TimeToFirst_VC==checkvc
drop check*
assert VDYear==Founding_Year+5 if !VD_Backing
keep if VDYear<=2021
* Match the historical V7 eligible roster before assigning random tie order.
if inlist("$variant","historical2440","pfw_dates","strict_link") {
 drop if VD_Backing==1 & missing(ln_Total_Funding_Amount_FirstVD)
 count if VD_Backing==1
 assert r(N)==1220
}
tempfile pool
save `pool'
local inventory "patents_2025.csv"
if "$variant"=="pfw_dates" local inventory "dates_2025.csv"
if "$variant"=="strict_link" local inventory "strict_2025.csv"
import delimited using "`inventory'", clear varnames(1) encoding(utf8) asdouble
isid application_id
assert filing_year<=2025 & (granted==0 | inrange(grant_year,filing_year,2025))
merge m:1 full_firm_id using `pool', keep(match) keepusing(VDYear Founding_Year) nogen
gen byte prior=inrange(filing_year,Founding_Year,VDYear)
gen byte post=inrange(filing_year-VDYear,1,3)
assert filing_year<=2024 if post
gen byte grants=post*granted
assert !missing(weight,weight_mature) if post
gen double adj=cond(grants,weight,0)
gen double mature=cond(grants,weight_mature,0)
collapse (sum) prior post grants adj mature, by(full_firm_id)
merge 1:1 full_firm_id using `pool', assert(match using) nogen
foreach v in prior post grants adj mature {
 replace `v'=0 if missing(`v')
}
rename (prior post grants adj) (priorpatent_VD_2 patent_application_win3 grantedpatentbyfiling_win3 grantedpatentbyfiling_norm_win3)
gen byte priorpatentdummy_VD=priorpatent_VD_2>0
assert grantedpatentbyfiling_win3<=patent_application_win3
label var priorpatent_VD_2 "Observed applications from founding through reference year"
label var patent_application_win3 "Observed applications filed t+1 to t+3"
label var grantedpatentbyfiling_norm_win3 "Lag-adjusted grants by filing year, t+1 to t+3"
sort no
set sortseed 20250901
which psmatch2
if "$variant"=="frozen2440" {
 merge 1:1 no using "old_pairs.dta", keep(match) assert(master match) nogen
 gen byte matched=1
}
else {
if inlist("$variant","v6_common","v6_2440") {
local common "common"
if "$variant"=="v6_2440" local common ""
set seed 20250901
psmatch2 VD_Backing ///
    i.Founding_Year ///
    i.Region2 ///
    i.Industry2 ///
    ln_Total_Funding_Amount_FirstVD ///
    NumberOfFunding_Rounds_FirstVD ///
    priorpatent_VD_2 ///
    TimeToFirst_VC, ///
    logit neighbor(1) noreplacement `common'
}
else {
 * Historical 2440 matching specification, applied after the V6 roster and patent update.
 set rng mt64
 set seed 20261120
 set sortseed 20261120
 logit VD_Backing i.Founding_Year i.Region2 i.Industry2 ln_Total_Funding_Amount_FirstVD ///
   NumberOfFunding_Rounds_FirstVD priorpatentdummy_VD TimeToFirst_VC
 predict double base_ps if e(sample), pr
 sort no
 set seed 20261120
 set sortseed 20261120
 gen double random_order=runiform()
 sort random_order no
 psmatch2 VD_Backing, pscore(base_ps) neighbor(1) noreplacement
}


gen byte matched=(_weight==1)
tab VD_Backing matched
tab VD_Backing _support, missing
sort _id
gen long control_no=no[_n1] if VD_Backing==1 & matched
assert !missing(control_no) & VD_Backing[_n1]==0 & matched[_n1]==1 if VD_Backing==1 & matched
save "$variant/v6_scored.dta", replace
pstest Founding_Year VDYear TimeToFirst_VC NumberOfFunding_Rounds_FirstVD ln_Total_Funding_Amount_FirstVD priorpatent_VD_2 i.Region2 i.Industry2, both
keep if matched
}
if "$variant"!="v6_common" {
 assert _N==2440
 count if VD_Backing
 assert r(N)==1220
}
isid no
gen long pair=cond(VD_Backing,control_no,no)
bysort pair (VD_Backing): assert _N==2 & VD_Backing==_n-1
assert !missing(late,funding,rounds)
rename (no VD_Backing VDYear Founding_Year late funding rounds) (firm_id VD VDyear Foundingyear latestage_VD ln_MoneyRaised_VD NumofFundingRounds_VD)
tab VDyear VD
sort firm_id
save "$variant/v6_matched.dta", replace
log close

