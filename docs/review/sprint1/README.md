# Data sprint 1: review sheets

One sheet per catalogue record.

**Owner decision, 29 November:** the owner does not fill these by hand. An AI assistant (Claude) filled them from official pages. Each value has an exact quote and URL under **My notes**. Records imported from them are marked `checked_by = assistant`, and the public pages say so. The owner spot-checks a random sample in [SPOT_CHECK.md](SPOT_CHECK.md).

These files are committed to GitHub: keep personal details out of them.

## How the sheets were filled

- Saved page copies, plus further pages on the same official sites read with the pipeline's fetcher only. No web search or other page reader.
- Manual-only and previously refused sites were not requested.
- A script confirmed that every quote appears in the page text. That shows the quote is on the page, not that it supports the value.
- A published record was updated only if every value it already had was confirmed.
- Pages beyond each record's sources are not monitored for changes.

## Progress

17 filled records were imported on 29 November. Global Korea is filled but **not imported**: the owner skipped it on 30 November, and its new values were removed from the data file.

| Record | Saved copy | Sheet filled | Dates | Published |
| --- | --- | --- | --- | --- |
| [thai-government:regional-pre-study:fy2570](thai-government__regional-pre-study__fy2570.md) | no | no | not checked | yes |
| [hkpfs:phd:2027-2028](hkpfs__phd__2027-2028.md) | yes | by assistant | yes | yes |
| [thai-government:science-technology-general-degree:fy2570](thai-government__science-technology-general-degree__fy2570.md) | yes | by assistant | yes | yes |
| [gates-cambridge:international:2027-2028](gates-cambridge__international__2027-2028.md) | yes | by assistant | no full date | yes |
| [erasmus-mundus:cybersure:2027](erasmus-mundus__cybersure__2027.md) | yes | by assistant | yes | yes |
| [erasmus-mundus:ipcvai:2027-2029](erasmus-mundus__ipcvai__2027-2029.md) | yes | by assistant | yes | yes |
| [vistec:graduate:2027](vistec__graduate__2027.md) | yes | by assistant | yes | yes |
| [erasmus-mundus:jemaro:2027](erasmus-mundus__jemaro__2027.md) | yes | by assistant | yes | yes |
| [erasmus-mundus:cyberus:2027](erasmus-mundus__cyberus__2027.md) | yes | by assistant | yes | yes |
| [manaaki:tertiary:2027](manaaki__tertiary__2027.md) | yes | by assistant | yes | yes |
| [erasmus-mundus:ifros:2027-2029](erasmus-mundus__ifros__2027-2029.md) | yes | by assistant | yes | yes |
| [kaust:graduate:fall-2027](kaust__graduate__fall-2027.md) | no | by assistant | yes | yes |
| [erasmus-mundus:deai:2027-2029](erasmus-mundus__deai__2027-2029.md) | no | no | not checked | no |
| [taiwan-icdf:higher-education:2027](taiwan-icdf__higher-education__2027.md) | no | no | not checked | no |
| [gist:international-graduate:fall-2027](gist__international-graduate__fall-2027.md) | no | no | not checked | no |
| [erasmus-mundus:ediss:2027-2029](erasmus-mundus__ediss__2027-2029.md) | yes | by assistant | yes | yes |
| [chevening:thailand:2027-2028](chevening__thailand__2027-2028.md) | yes | by assistant | no full date | yes |
| [fulbright:thai-graduate:overview](fulbright__thai-graduate__overview.md) | yes | by assistant | no full date | yes |
| [mext:research-students:overview](mext__research-students__overview.md) | yes | by assistant | no full date | yes |
| [daad:stem-masters:2027-2028](daad__stem-masters__2027-2028.md) | yes | by assistant | no full date | yes |
| [global-korea:graduate:overview](global-korea__graduate__overview.md) | yes | by assistant, skipped | no full date | yes |
| [nl-scholarship:bachelor-master:overview](nl-scholarship__bachelor-master__overview.md) | yes | by assistant | no full date | yes |
| [erasmus-mundus:emai:funding-overview](erasmus-mundus__emai__funding-overview.md) | no | no | not checked | yes |
| [australian-rtp:research-degrees:overview](australian-rtp__research-degrees__overview.md) | no | no | not checked | yes |
| [clarendon:full-time-graduate:overview](clarendon__full-time-graduate__overview.md) | no | no | not checked | yes |
| [nus-research:graduate:overview](nus-research__graduate__overview.md) | no | no | not checked | yes |

## What M5 must say

- The filled values are **AI-assistant labels**, not a human-verified answer key. Report agreement with them, not accuracy. Values the owner checks personally are reported separately.
- The assistant that wrote the labels also wrote the extractors' date check.
- The assistant did not open the extractor hints or stored extraction runs while filling the sheets, but it had seen the HKPFS hints earlier that day.
- Dates read during candidate screening were shown to the owner in chat. One deadline was also quoted in chat from a saved page.
