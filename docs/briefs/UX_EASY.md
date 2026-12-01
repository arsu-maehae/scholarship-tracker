# UX brief — make the catalogue easy to use

Start Claude Code from the project root (after `/clear`), then say:
"Read docs/briefs/UX_EASY.md and follow it. Plan first and wait for my approval."

---

Read CLAUDE.md, AGENTS.md, docs/CODEX_HANDOFF.md and docs/PLAN.md. Make sure `main` is up to date and create `feat/easy-catalogue` from `main`. Frontend only; no backend, data or migration changes unless a tiny API addition is truly needed (ask first).

## Why

The owner tried the live site and found it hard to use. Problems seen on the live site:

1. Cards are very tall: only 1-2 visible per screen, hard to compare.
2. The same text repeats on every card ("Checked by AI assistant…", "Check official requirements", "Funding and source details").
3. The most useful scholarships are not first (MEXT with no deadline is first; EDISS, open and closing 12 Jan, is far down).
4. Jargon: "Call unverified", "Programme overview – current call unverified", a grey "Unverified" funding tag.
5. Long filter panel; nothing changes until "Find scholarships" at the bottom is clicked.
6. Bugs: "2027 intake · 2027 intake" (cycle already contains the intake year); the Australian programme shows its name twice (scheme name = title).

Goal: a Thai student sees what is open, whether they can apply, and when it closes, at a glance, in a few seconds, on a phone.

## 1. Compact result cards

- Each card: title (largest), provider/scheme small (hidden when identical to the title), and one row of key facts as chips:
  - Status, in plain words, computed from dates and call status: "Open · closes 12 Jan 2027" (with "Closes in N days" when ≤ 30), "Opens 15 Dec 2026", "Closed", "Deadline passed", "Dates not confirmed".
  - Funding: "Full funding" / "Partial funding" / "Tuition only"; omit the chip when unknown (no grey "Unverified" chip).
  - "✓ Open to Thai applicants" when true; nothing when unknown; "Not open to Thai applicants" when false.
  - Degree levels.
- The whole card is clickable to the detail page (keep a real link for keyboard and screen readers). A small save (☆/★) icon button on the card replaces the big "Save to my list" button.
- Move to the detail page only: notes, destinations, fields, calendar links, official link, "Checked by AI assistant…" notice, funding/source details. Show the AI notice once on the detail page, plus one short line above the results ("Details are checked against official pages; always confirm before applying").
- Target: at least 5 cards visible on a laptop screen, 3 on a phone.

## 2. Best first

- Default order: open now (soonest deadline first), then upcoming (soonest opening first), then dates not confirmed, then closed/passed last. Use the existing `sort=deadline` behaviour or sort client-side over the full result set (23 records); explain the choice.
- Show all results on one page when there are fewer than ~50 (no pagination at this size).

## 3. Quick filters

- At the top of the results: a search box and toggle chips that apply instantly (no "Find scholarships" button): Open now · Closing in 60 days · Full funding · Open to Thai · Master's · PhD.
- A field selector (AI, data science, cybersecurity, robotics…) next to them.
- Everything else (country, scheme, intake year, include-unknown options, hide past) goes into a collapsible "More filters" section, closed by default.
- A clear "Clear filters" link and a result count ("6 scholarships").
- Keep the honest behaviour: "Open to Thai" includes not-stated records only if the user opts in inside More filters; label them clearly.
- Filters are reflected in the URL so a filtered view can be shared.

## 4. Plain language and layout

- Replace jargon everywhere: "Call unverified" → "Dates not confirmed"; "Call open" → "Applications open"; "Upcoming call" → "Opens soon"; "Programme overview – …" subtitles → hidden from cards.
- Smaller header: one short headline and one sentence, so results start in the first screen.
- Fix the two bugs above.

## 5. Detail page

- Top: title, status chip, big "Official website ↗" button, "Add to calendar" when a deadline is confirmed, save button.
- Then sections in this order: When (dates and note), Can I apply? (Thai eligibility, eligibility note, English requirement), Funding, Where and what (destinations, degrees, fields), Source (checked by/on, official link).

## 6. My list

- Same compact card style, with status chips, sorted by deadline. Keep status, note, export/import as they are.

## Checks

- Build, lint, all existing tests.
- Headless click-through at laptop and 375 px phone width with fake data, plus screenshots of: results (default), results with "Open now" + "Open to Thai", a detail page, My list. Show me the screenshots before pushing.
- Accessibility basics: cards and chips reachable by keyboard, visible focus, chips are real toggle buttons (`aria-pressed`), sufficient contrast.
- Local tracker mode still works.

## Finish

Focused commits; show the diff stat and the screenshots, explain the changes in plain English, ask before pushing; then PR into `main`, wait for CI, report. Don't merge. After merge, Vercel deploys the site from `main` automatically.
