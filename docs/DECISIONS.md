# Decision log

Decisions made while maintaining this project, each with its reason. Newest review first.

## Review of December 2026

The project had not changed since January 2026. This review asked six questions: do the answers match the Rules, is it secure, are the dependencies healthy, is it licensed, is it documented, and does it still run.

### What was found

| Area | Finding |
|---|---|
| Rule text | Rules 1 to 38 matched the IMO consolidated text almost word for word. One sentence of Rule 35(h) was missing and Rule 38 had a typo. |
| Coverage | Part F (Rules 39 to 41) was missing. The overview said the Regulations have five parts. |
| Annexes | Annexes I, II and III were short summaries written from memory, and some of it was wrong: the whistle frequency limit for vessels of 200 m or more was given as 70-700 Hz (it is 70-200 Hz), a "70% of energy" requirement was invented, and Annex II was said to allow day shapes and to place a light "at the same height as sidelights". |
| Summary of Rule 18 | Presented as a seven-step ranking with "must give way" at every step. That ranks NUC above RAM (the Rule does not), and turns the "avoid impeding" duty owed to a vessel constrained by her draught into a give-way duty. |
| Light diagrams | A trawler not making way showed a sternlight. A dredger not making way showed masthead lights, and a dredger at anchor showed anchor lights (Rule 27(d)(iii) says the obstruction lights are shown instead). The air-cushion preset could never be displayed because its catalogue entry had the wrong type. |
| Captions | Day shapes for dredging cited Rule 27(b)(ii) instead of 27(d), diving cited 27(d) instead of 27(e). The anchor and aground "sound signals" described optional whistle signals and bell strokes as if they were required whistle blasts. Morse U and SOS cited Rule 35. |
| Prompt | Nothing told the model to answer from the supplied rule text only, or to say when the text does not cover a question. |
| Security | The backend key was in `NEXT_PUBLIC_API_KEY`, so it was compiled into the public JavaScript. Anyone could read it and use the backend, and the LLM account behind it, directly. The voice route was open to any caller with no size limit. Error messages from upstream services were sent to the browser. Session ids were timestamps. A database policy let every role, including the anonymous one, change the rule embeddings. |
| Bugs | Conversation history loaded the first ten messages of a session instead of the latest ten, so long conversations lost their recent context. The `chat_history` table had no migration. |
| Dependencies | About a year behind, with known vulnerabilities including a critical one in Next.js. `requirements.txt` no longer matched `pyproject.toml`. |
| Project | No licence, no tests, no CI. The README described a 3072-dimension index (it is 1536) and a `.env.local.example` file that did not exist. |
| Still runs | Yes. Backend and frontend both installed, started and built before any change. |

### Decisions

1. **Keep the rule text as the single source of truth, and store the annexes as text, not as summaries.**
   The answers can only be as right as the text they are generated from. A summary written from memory is where the wrong numbers came from, so Annexes I to III now hold the convention text, and tests pin the values that were wrong.

2. **Add Part F even though it is about audits of States, not watchkeeping.**
   A tool that says it covers the COLREGs should not have to answer "there is no Rule 39". It is short and costs nothing.

3. **Do not include unified interpretations, national rules or local regulations.**
   They are separate instruments with their own status. Mixing them into the rule text would blur what the Convention itself says. The README says so.

4. **Replace the "hierarchy" ranking with a summary that keeps the Rule's own words.**
   The ranking is a popular memory aid, but it teaches two things Rule 18 does not say. A study tool should not trade accuracy for a neat list. The corrected wording lives in the Rule 18 summary, which is what the search index and the browser receive. (The first version of this change put it in an overview entry that no code read, and left the ranking in the summary; independent review caught that.)

5. **Tell the model to answer from the supplied text, to keep "shall" and "may" apart, and to say when the text does not cover the question. Lower the answer temperature from 0.6 to 0.2.**
   The model's own recollection of the Rules is the main source of plausible wrong answers. Less randomness suits a reference subject.

6. **Add a visible "study aid, not for navigation" line under the chat input and in the README.**
   The public site can be reached by anyone, including someone on watch. The answers are generated and can be wrong.

7. **Move the backend key behind a server-side route in the frontend.**
   A key in a `NEXT_PUBLIC_` variable is public. The browser now calls `/api/chat` on its own origin and the server adds the key. The old variable names are still read on the server as a fallback so an existing deployment keeps working after it is redeployed, but the key that was public must be treated as leaked and replaced.

8. **Rate limit in memory, and say plainly that it is not a hard cap.**
   A shared store such as Redis would make the limit exact, but it is another service to run for a small open-source project. Same-origin checks, input size limits and a per-address limit remove the cheap abuse; the spending limit at the LLM provider is the real cap. The README says this.

9. **Remove LangGraph and langchain-core.**
   The "graph" was five steps in a fixed order with one early exit. A plain function does the same in forty lines, is easier to read and test, and removes a large dependency tree that had to be patched for vulnerabilities.

10. **Keep LiteLLM.**
    Replacing it with one provider's SDK would be simpler still, but being able to change provider with an environment variable is a stated feature, and a rewrite of the model calls could not be tested against a live provider in this review. The version is pinned by the lock file.

11. **Upgrade all dependencies within their declared ranges and regenerate `requirements.txt` from the lock file.**
    After the upgrade both `pip-audit` and `npm audit` report no high or critical issues. Two moderate advisories remain in a build-time styling plugin; fixing them means a breaking downgrade, and the code involved never handles untrusted input.

12. **Add tests that need no keys and no database, and run them in CI with the frontend type check and build.**
    The tests cover the rule data, the visual catalogue (including that every catalogue entry exists as a frontend preset), the stream parser, the search-index chunking, the preparation pipeline and the chat endpoint with the model replaced by a fake. Lint is not in CI yet because the existing code has lint errors unrelated to this review.

13. **Add a migration for `chat_history` with row level security and no policies, and drop the open policy on `rule_embeddings`.**
    Conversations are user text. Only the backend, using the service role key, needs them.

14. **Leave these alone.**
    - `backend/src/data/extended_content.json` is not read by any code. It looks like unfinished study notes, so it stays for its author to finish or remove. Its Rule 18 note still uses the ranking described in decision 4.
    - `data/eCOLREGs.pdf` is a third-party compilation of the Convention and is not read by any code. Whether it may be redistributed is a question for the repository owner.
    - Existing lint errors and unused helper functions. They do not affect behaviour and would bury the changes that do.

### Changes after independent review

- The prompt's worked example gave a vessel not under command "two prolonged blasts". It now matches Rule 35(c), and a test pins it.
- The Rule 35 summary was a copy of Rule 37's, which indexed every fog-signal chunk as a distress rule. Rewritten, with a test that no two rules share a summary.
- "Vessel aground" no longer has a play button: three bell strokes played on the whistle tone sound exactly like "operating astern propulsion".
- Aground over 100 m no longer shows deck lights (Rule 30(d) refers to paragraphs (a) and (b) only). The dredger side view shows the green passing-side lights. The default sailing preset is sidelights and sternlight.
- Forwarding headers are believed only on a platform that sets them itself; elsewhere a caller could forge them to pass the same-origin check and dodge the rate limit.
- A warning is logged when the old public variable names are still in use.

### How this was checked

- Rule text: every Rule and Annex was compared word by word, by script, with the text of the consolidated edition kept in `data/`. Differences were read one by one.
- Diagrams, shapes, sound signals and single-letter signals: read against Rules 20 to 37 and the Annexes.
- Backend: 35 tests pass. The upgraded model and embedding libraries were exercised against a local stand-in for the provider API, covering plain, structured, streaming and embedding calls.
- Frontend: type check and production build pass. The chat, the lights page and the sounds page were driven in a real browser against the real backend code with a canned model reply; no console errors and no failed requests. The built JavaScript was searched and does not contain the key.
- The guard on `/api/chat` was probed: no origin 403, foreign origin 403, oversized message 400, twenty-first request in a minute 429.

### Not checked, or uncertain

- **No call was made to a real LLM provider or a real database.** Answer quality with the new prompt has not been measured. A small set of questions with expected rule citations would be the next useful step. Before production, ask one question of each kind (text, lights, sound) on a preview deployment and check the rule extraction and the search in the backend log.
- Two items in the Annex I text were not in the source PDF and were written from the amending resolution as remembered: the cross-reference in section 2(d) (given as Rule 23(d)(i), because the PDF's "23(c)(i)" points at the WIG craft paragraph), and the formula in section 13(b), which the PDF holds as an image. Both should be confirmed against an official copy.
- The default model name (`gpt-4o-mini`) is old. Whether the provider still serves it was not checked.
- The follow-up suggestions use a strict output schema with a maximum list length. If the provider rejects that keyword the suggestions fail silently and nothing else breaks. This was already the case.
- Which file the hosting platform installs the backend from was not checked. `backend/.vercelignore` keeps `uv.lock` out of the deployment, so it is either `requirements.txt` (now complete and pinned, generated from the lock file) or `pyproject.toml` alone, which would resolve the newest versions at each deploy. If it is the latter, removing `uv.lock` from `.vercelignore` would pin the deployment.

### For whoever deploys this

1. Replace the backend `API_KEY` with a new random value, and set it as `BACKEND_API_KEY` on the frontend. The old value was public, and until it is replaced the backend can still be called directly, past the new guard. Do this with the first deploy. Order that degrades least: frontend variables, then both deployments, then migration `002` once the backend holds the service role key, then the ingestion.
2. On the frontend, set `BACKEND_URL` and `BACKEND_API_KEY`, then delete `NEXT_PUBLIC_API_URL` and `NEXT_PUBLIC_API_KEY`.
3. Check that the backend uses the Supabase service role key, then run migration `002`.
4. Run `uv run python -m scripts.ingest_rules` once, so the search index includes Part F and the full annex text.
5. Set a spending limit at the LLM provider.
6. ~~Choose a licence.~~ Done: the owner chose MIT (31 December 2026). It is the simplest permissive licence and fits a small study tool; it covers the code only, not the text of the Rules or the bundled PDF.

### Looking back on these decisions

- The largest risk taken was upgrading every dependency at once in a project that cannot be tested against its live services from a review environment. It was taken because the alternative was leaving a critical vulnerability in place; the stand-in provider test reduces the risk but does not remove it. The first deployment should be watched.
- Putting the full annex text into the prompt makes answers about technical details longer to generate than the old summaries did. That is the price of the numbers being right, and the number of rules per answer is now capped.
- The rate limit is the weakest of the security changes. It was kept simple on purpose, and the reasons are written down so that it is not mistaken for more than it is.
