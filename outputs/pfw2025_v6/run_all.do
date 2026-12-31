version 19
clear all
set more off
* From outputs/pfw2025_v6. Supply the optional path to the V6 Excel file.
args workbook
foreach spec in historical2440 v6_common v6_2440 frozen2440 pfw_dates strict_link {
 global variant "`spec'"
 do PFW_REPRODUCE_PSM_2820_FROM_V6.do "`workbook'"
 do PFW_RUN_TABLE3_PATENT_APPLICATION_WIN3_v3.do
}
macro drop variant
display "ALL TABLE 3 RUNS COMPLETE"

