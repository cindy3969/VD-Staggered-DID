version 19
clear all
set more off
* Table 3 only. Preserve all four specifications in the original v3.
if "$variant"=="" global variant "historical2440"
capture log close
log using "$variant/v3_results.log", text replace
use "$variant/v6_matched.dta", clear
isid firm_id
assert VDyear<=2021
assert !missing(VD,priorpatentdummy_VD,latestage_VD,ln_MoneyRaised_VD,NumofFundingRounds_VD,Region2,Industry2,Foundingyear)
gen double ln_grantedbyfiling_norm_win3=ln(1+grantedpatentbyfiling_norm_win3)
gen double ln_mature=ln(1+mature)
gen double ln_unadjusted=ln(1+grantedpatentbyfiling_win3)
gen double ln_observed=ln(1+patent_application_win3)
save "$variant/Table3_analysis.dta", replace
tempname h
postfile `h' str32 outcome int model str32 term double(b se p lower upper n r2) using "$variant/Table3_results.dta", replace
foreach outcome in ln_grantedbyfiling_norm_win3 ln_mature ln_unadjusted ln_observed {
 local m=0
 reghdfe `outcome' VD i.priorpatentdummy_VD i.latestage_VD ///
    ln_MoneyRaised_VD NumofFundingRounds_VD, ///
    absorb(Region2 Industry2 Foundingyear) vce(robust)
 local m=1
 if "`outcome'"=="ln_grantedbyfiling_norm_win3" {
  estimates store col1
 }
 foreach x in VD   1.priorpatentdummy_VD 1.latestage_VD ln_MoneyRaised_VD NumofFundingRounds_VD _cons {
  local ci=invttail(e(df_r),.025)*_se[`x']
  post `h' ("`outcome'") (`m') ("`x'") (_b[`x']) (_se[`x']) (2*ttail(e(df_r),abs(_b[`x']/_se[`x']))) (_b[`x']-`ci') (_b[`x']+`ci') (e(N)) (e(r2))
 }
 reghdfe `outcome' i.VD##i.priorpatentdummy_VD i.latestage_VD ///
    ln_MoneyRaised_VD NumofFundingRounds_VD, ///
    absorb(Region2 Industry2 Foundingyear) vce(robust)
 local m=2
 if "`outcome'"=="ln_grantedbyfiling_norm_win3" {
  estimates store col2
 }
 foreach x in 1.VD 1.VD#1.priorpatentdummy_VD  1.priorpatentdummy_VD 1.latestage_VD ln_MoneyRaised_VD NumofFundingRounds_VD _cons {
  local ci=invttail(e(df_r),.025)*_se[`x']
  post `h' ("`outcome'") (`m') ("`x'") (_b[`x']) (_se[`x']) (2*ttail(e(df_r),abs(_b[`x']/_se[`x']))) (_b[`x']-`ci') (_b[`x']+`ci') (e(N)) (e(r2))
 }
 reghdfe `outcome' priorpatentdummy_VD i.VD##i.latestage_VD ///
    ln_MoneyRaised_VD NumofFundingRounds_VD, ///
    absorb(Region2 Industry2 Foundingyear) vce(robust)
 local m=3
 if "`outcome'"=="ln_grantedbyfiling_norm_win3" {
  estimates store col3
 }
 foreach x in 1.VD  1.VD#1.latestage_VD priorpatentdummy_VD 1.latestage_VD ln_MoneyRaised_VD NumofFundingRounds_VD _cons {
  local ci=invttail(e(df_r),.025)*_se[`x']
  post `h' ("`outcome'") (`m') ("`x'") (_b[`x']) (_se[`x']) (2*ttail(e(df_r),abs(_b[`x']/_se[`x']))) (_b[`x']-`ci') (_b[`x']+`ci') (e(N)) (e(r2))
 }
 reghdfe `outcome' i.VD##i.priorpatentdummy_VD ///
    i.VD##i.latestage_VD ln_MoneyRaised_VD NumofFundingRounds_VD, ///
    absorb(Region2 Industry2 Foundingyear) vce(robust)
 local m=4
 if "`outcome'"=="ln_grantedbyfiling_norm_win3" {
  estimates store col4
 }
 foreach x in 1.VD 1.VD#1.priorpatentdummy_VD 1.VD#1.latestage_VD 1.priorpatentdummy_VD 1.latestage_VD ln_MoneyRaised_VD NumofFundingRounds_VD _cons {
  local ci=invttail(e(df_r),.025)*_se[`x']
  post `h' ("`outcome'") (`m') ("`x'") (_b[`x']) (_se[`x']) (2*ttail(e(df_r),abs(_b[`x']/_se[`x']))) (_b[`x']-`ci') (_b[`x']+`ci') (e(N)) (e(r2))
 }
}
postclose `h'
esttab col1 col2 col3 col4 using "$variant/Table3_main.rtf", replace b(4) p(4) r2(4) star(* 0.10 ** 0.05 *** 0.01) ///
 title("Table 3. VD and post-VD patent quantity") rename(1.VD VD priorpatentdummy_VD 1.priorpatentdummy_VD) order(VD 1.VD#1.priorpatentdummy_VD 1.VD#1.latestage_VD 1.priorpatentdummy_VD 1.latestage_VD) ///
 coeflabels(1.VD#1.priorpatentdummy_VD "VD x Prior patent" 1.VD#1.latestage_VD "VD x Later-stage" 1.priorpatentdummy_VD "Prior patent" 1.latestage_VD "Later-stage" ln_MoneyRaised_VD "Log funding" NumofFundingRounds_VD "Funding rounds" _cons "Constant") ///
 nomtitles varwidth(21) modelwidth(10) nobaselevels noomitted nonotes addnotes("Robust p-values in parentheses. Region, industry and founding-year FE." "Filing years t+1 through t+3. Grants observed by December 31, 2025." "VD coefficients refer to the omitted groups in interaction models." "* p < .10, ** p < .05, *** p < .01")
use "$variant/Table3_results.dta", clear
format b se p lower upper r2 %14.10f
export delimited using "$variant/Table3_all.csv", replace
keep if outcome=="ln_grantedbyfiling_norm_win3"
export delimited using "$variant/Table3_main.csv", replace
list model term b se p n r2, noobs
log close

