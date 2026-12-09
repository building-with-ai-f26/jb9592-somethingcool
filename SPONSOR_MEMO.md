# Sponsor Memo: Maintain

**Product:** Tailor ([live app](https://jb9592-somethingcool.onrender.com) · [Product Page](https://building-with-ai-f26.github.io/jb9592-somethingcool/)) · **Builder:** Jason Britto, NYU Stern · December 2026

## 1. Executive Call: `MAINTAIN`
Tailor works: paste a job link, and about a minute later you get your own resume and cover letter tailored to it, with nothing invented (10/10 hard test cases pass). It costs about $0.07 per completed task on free hosting. What's missing is proof of demand beyond people I know, so I recommend keeping it running at near-zero cost and deciding on investment after a 30-day test with 10 Stern PM recruiters.

## 2. Real Usage & Evidence
- **Users & sessions (PostHog, all time):** 25 unique visitors and 37 sessions (18 visitors on the app). On the live app: **17 workflow starts → 9 completions (53%)**, 8 failed runs, 3 downloads. These counts include my own test and demo runs. `tailor_failed` also fires when a job page can't be fetched and the paste box opens, so not every failure is an error, but the failure rate is the first thing to investigate.
- **What worked:** Meher Walia (consulting recruiting) went from job link to tailored documents in 1 min 58 s with no help: "it will make applying to jobs a lot easier." Her replay showed her resume only as `****`, so privacy masking works. Iyaapan Subbiah (Deloitte) reviewed the results page; his feedback drove the Dec 2 redesign (documents first, details folded).
- **Where they got stuck:** in the replays I watched, no one paused or backtracked. But only 3 of 9 completions ended in a download, which may mean Markdown isn't the format people need. Iyaapan wouldn't use his real resume because sessions are recorded, which led to the private, browser-only resume and tracker. Limit: both testers know me, and neither is recruiting for PM.

## 3. Total Cost of Ownership (TCO) & Unit Economics

| Cost Category | Actual Spend | Notes |
| :--- | :--- | :--- |
| **Coding Agent / Build Tokens** | $40 + $1.09 | Claude Pro ($20/month, 2 months) for Claude Code; $1.09 OpenRouter during the builds, $0.79 of it for three 10-case eval runs |
| **Runtime Inference / API Calls** | $0.59 | Tailor's key: $1.68 total over 50 calls (317K tokens) minus build spend. **~$0.07 per completed task** ($0.59 ÷ 9, failures included); ~$0.03 per AI call |
| **Hosting & Infrastructure** | $0 | Render, GitHub Pages and PostHog free tiers |
| **Builder Hours** | 10.25 hrs | 1.5 hrs each for Builds 1–4, 3.5 for Build 5, 0.75 for this memo |
| **Total Sprint Cost** | **$41.68 + 10.25 hrs** | |

Spending is capped by a $20 hard limit on the key, 5 runs per visitor per hour and 100 runs per day site-wide (at most about $4/day).

## 4. What Broke (and How You Recovered)
1. **Real resume broke the app (Nov 15).** The output limit fit the short sample but cut off my real resume, and the app said "invalid JSON." The API's finish reason (`length`) showed why. Fixed: higher limit, a clear "cut off" error, and a test.
2. **Cover letters confessed weaknesses (Nov 30 eval).** Reading every output by hand, 6 of 9 letters told the employer what the candidate lacked; no code check caught it. The first prompt fix overcorrected into invented claims, and a second fix plus a full re-run reached 10/10. A pasted recipe also came back as a "success"; it now gets a "paste a job posting" message.
3. **Security.** The job-URL box could reach internal addresses (blocked; a failing test later caught a NAT64 bypass); 121 known dependency vulnerabilities; error messages leaked an account link. All fixed, with tests.
4. **Ops.** A test made a paid AI call, so tests can no longer see the key. The rollback drill took 33 s, but the site stayed on the old version until I redeployed by hand.

## 5. Risks & Next 30 Days
**Risks.** *Operational:* the free server sleeps (first visit takes 30–60 s), job sites change their pages, and I'm the only maintainer. *Security:* the per-visitor limit can be dodged with a faked header (the daily cap still bounds cost), and resumes pass through OpenRouter and Anthropic. *Cost:* low and capped, but abuse that hits the $20 cap would take the site down for real users.

**30-day plan (Dec 14 – Jan 13):**
- **Week 1:** share Tailor with 10 Stern classmates recruiting for PM. Goal: 5 complete a run with their own resume.
- **Week 2:** break down failures by reason and fix the top one; close the header-spoofing gap.
- **Week 3:** test whether Markdown downloads block people; add Word/PDF export if so.
- **Week 4, decide:** if 3+ people come back for a second job, **invest** (about $7/month hosting to end cold starts, more eval cases). If not, **sunset** and keep it as a personal tool.
