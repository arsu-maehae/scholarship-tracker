# Proposals that did not match the reference (v2)

Every `wrong` and `unsupported` case behind [EVALUATION.md](../EVALUATION.md). A mismatch does not prove the extractor wrong: the reference is mostly an AI assistant's reading. These rows are where a person's check is worth most.

## Pattern rules

| Record | Field | Case | Proposed | Reference | Checked by | Extractor's quote |
|---|---|---|---|---|---|---|
| fulbright:thai-graduate:overview | `funding_category` | wrong | full | partial | assistant | 1. Is the Fulbright grant fully funded? |
| daad:stem-masters:2027-2028 | `degree_levels` | wrong | bachelor, master | master | assistant | The legal and subject-specific admission requirements for a Master's degree programme in Germany must be fulfilled. Please note that Master'… |
| nl-scholarship:bachelor-master:overview | `degree_levels` | wrong | master | bachelor, master | assistant | You are applying for a full-time bachelor’s or master’s programme at one of the participating Dutch higher education institutions. |
| vistec:graduate:2027 | `funding_category` | unsupported | full | — | assistant | Get Fully Funded to Change the World!&nbsp;VISTEC Student Admission 2027 is Officially OPEN 🚀✨📍Apply here:&nbsp;https://admission.vistec.ac.… |
| global-korea:graduate:overview | `degree_levels` | wrong | phd | master, phd | owner | Asian nationals planning to enroll in Master’s or Doctoral programs in the following academic year |

## Gemma (gemma4:e4b)

| Record | Field | Case | Proposed | Reference | Checked by | Extractor's quote |
|---|---|---|---|---|---|---|
| erasmus-mundus:ediss:2027-2029 | `call_status` | wrong | (two pages gave different values) | open | assistant | For the next application period (EDISS intake 7 students, academic years 2027-29, studies starting in August 2027), several EMJM scholarship… |
| fulbright:thai-graduate:overview | `intake_year` | unsupported | 2018 | — | assistant | 2018 TGS in Ocean Climate at Texas A&M University |
| fulbright:thai-graduate:overview | `call_status` | unsupported | closed | — | assistant | 2018 TGS in Ocean Climate at Texas A&M University |
| mext:research-students:overview | `funding_category` | wrong | partial | full | assistant | Scholarship / ¥143,000～145,000 per month |
| daad:stem-masters:2027-2028 | `funding_category` | wrong | full | partial | assistant | Funding is available for a complete Master's degree (full-time, on-campus) at a state or state-recognised university in Germany in the STEM … |
| nl-scholarship:bachelor-master:overview | `intake_year` | unsupported | 2027 | — | assistant | The application period for the 2027-2028 academic year is currently open. |
| nl-scholarship:bachelor-master:overview | `call_status` | unsupported | open | — | assistant | The application period for the 2027-2028 academic year is currently open. |
| thai-government:science-technology-general-degree:fy2570 | `application_opens` | unsupported | 2026-07-07 | — | assistant | 07/07/2026 |
| thai-government:science-technology-general-degree:fy2570 | `application_deadline` | wrong | 2026-09-18 | 2026-12-29 | assistant | 18/09/2026 |
| thai-government:science-technology-general-degree:fy2570 | `funding_category` | unsupported | full | — | assistant | เพื่อศึกษาวิชา ณ ต่างประเทศ และศึกษาวิชาภายในประเทศ |
| thai-government:science-technology-general-degree:fy2570 | `degree_levels` | wrong | master, phd | master, master_phd, phd | assistant | เพื่อศึกษาวิชา ณ ต่างประเทศ และศึกษาวิชาภายในประเทศ |
| thai-government:science-technology-general-degree:fy2570 | `countries` | unsupported | TH | — | assistant | เพื่อศึกษาวิชา ณ ต่างประเทศ และศึกษาวิชาภายในประเทศ |
| gates-cambridge:international:2027-2028 | `application_deadline` | unsupported | 2026-10-14 | — | assistant | Application deadline / Wednesday 14th October 2026 (Full application must be submitted by 11:59pm UK time on the date given) |
| gates-cambridge:international:2027-2028 | `degree_levels` | wrong | phd | master, phd | assistant | In particular, the PhD in Law and MLitt often have an earlier Course Application Deadline, so please check carefully. |
| vistec:graduate:2027 | `funding_category` | unsupported | full | — | assistant | Get Fully Funded to Change the World! |
| vistec:graduate:2027 | `degree_levels` | unsupported | master | — | assistant | VISTEC Student Admission 2027 is Officially OPEN 🚀✨ |
| erasmus-mundus:jemaro:2027 | `application_opens` | unsupported | 2026-12-15 | — | assistant | Opening of the application portal (tentative): 15 December 2026 |
| erasmus-mundus:cyberus:2027 | `funding_category` | wrong | partial | tuition_only | assistant | 5 of whom with a consortium scholarship equivalent to a fee waiver and 15 as fee-paying students. |
| erasmus-mundus:cyberus:2027 | `call_status` | wrong | open | upcoming | assistant | Applications are invited until 31 March 2027. |
| manaaki:tertiary:2027 | `funding_category` | unsupported | full | — | assistant | Scholarships for international tertiary students |
| manaaki:tertiary:2027 | `degree_levels` | wrong | bachelor, master, phd | master, phd | assistant | Scholarships for undergraduate and postgraduate study |
| manaaki:tertiary:2027 | `intake_year` | unsupported | 2027 | — | assistant | The application portal for the 2027 Manaaki New Zealand Scholarships tertiary intake will open on 1 March 2027 and close on 31 March 2027. |
| manaaki:tertiary:2027 | `call_status` | wrong | open | upcoming | assistant | The application portal for the 2027 Manaaki New Zealand Scholarships tertiary intake will open on 1 March 2027 and close on 31 March 2027. |
| erasmus-mundus:ifros:2027-2029 | `funding_category` | unsupported | full | — | assistant | CONSORTIUM GRANT APPLICATION |
| erasmus-mundus:ifros:2027-2029 | `call_status` | wrong | open | upcoming | assistant | Applications open for Consortium Grants: 11th January, 2027 |
| global-korea:graduate:overview | `funding_category` | unsupported | full | — | owner | Airfare, Korean language training fees, tuition, and monthly allowances |
| global-korea:graduate:overview | `call_status` | unsupported | open | — | owner | Application Period : February |
