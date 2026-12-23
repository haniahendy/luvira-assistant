# Luvira support assistant (independent demo)

A customer-support assistant for a real Egyptian skincare company, Luvira Cosmetics, that answers from Luvira's own
public pages in Arabic and English and can carry a demo order from product choice to a confirmation.

**Independent demo. Not affiliated with Luvira Cosmetics. No order is placed with them and nothing is sent to their
site: the checkout is simulated in this app and the confirmation says so.**

Product data, prices and policies belong to Luvira and were read from its public pages on **2026-12-23**. Every URL,
its character count and a sha256 prefix are recorded in `corpus/raw/manifest.json`. No logo or brand asset is used
anywhere; the company name appears only as the subject of the demo.

Saved session and demo order, readable without installing anything:
**https://haniahendy.github.io/luvira-assistant/**

## What it does

- **Grounded answers.** It retrieves from the crawled site (BM25 fused with a local multilingual embedding model),
  quotes the passage and cites the page URL.
- **Fallback answers.** When the site does not cover the question it answers from `knowledge/general.md` and opens
  with a line saying the answer is not from Luvira's pages. The two paths are never blended.
- **Policy questions in English.** Luvira publishes its policies in Arabic. The Arabic wording is quoted verbatim and
  a short working translation is added, labelled as a translation by this demo rather than as Luvira's own English.
- **Simulated order flow.** Products and quantities, an address, cash on delivery or a demo card, then a confirmation
  with a `LUV-DEMO-` order number, subtotal, shipping (free from 1,000 EGP) and total. Nothing leaves the process.

## Corpus

| | |
|---|---|
| Company | Luvira Cosmetics, https://luviracosmetics.com |
| Crawl date | 2026-12-23 |
| Products | 19, with EGP prices (300 to 2,870) and variants |
| Pages | shipping, refunds, terms, privacy, about, contact, Luvira Friday, collections, Arabic home, /en |
| Passages | 87: 19 product, 10 whole-page documents, 58 page sections |

## Evaluation

30 held-out questions written after the routing change and run once, plus 4 scripted order cases.

| Metric | Result |
|---|---|
| Grounded answer accuracy | **75.0%** (16 questions) |
| Fallback answer accuracy | **57.1%** (14 questions) |
| Wrong path chosen | **6.7%** (2 of 30) |
| Order-flow correctness | **100%** (4 cases) |

Two expectations were corrected after the first run because the site itself publishes two different delivery windows:
the shipping policy says 2-5 working days and the FAQ says 2-4. Both are accepted in the marked facts. Nothing else was
changed after seeing the held-out results, and that discrepancy is itself a finding worth reporting to a client.

The routing decision is a comparison of dense similarity against the two corpora with a small intent prior, and the
answer-type gate vetoes a grounded answer that cannot carry the fact asked for. The held-out set has not been used to
change anything since it was run.

### What it still gets wrong

- **Fallback accuracy is the weak number.** General answers come from a hand-written file of 13 topics; a question
  outside those topics gets the closest topic, which can be the wrong one.
- **Two of thirty questions took the wrong path**: one shipping question that is genuinely both (the site's policy and
  general Egyptian courier practice), and one where a product page read closer than the general topic.
- **The site disagrees with itself** on delivery time (policy 2-5 working days, FAQ 2-4). A client should fix that;
  the assistant quotes whichever page it retrieved, which is why both are accepted above.
- **Product price answers match on words.** A question naming a product type the catalogue uses loosely can land on a
  neighbouring product; the four scripted order cases pass, but the price answer is only as good as the title match.
- **English over Arabic policies is a labelled translation**, not Luvira's English. That is deliberate: the
  alternative would be presenting a machine translation as the company's wording.

## Run it

```bash
pip install -r requirements.txt     # numpy + sentence-transformers; the model downloads once (~470 MB)
python3 src/corpus.py               # rebuild passages from corpus/raw
python3 app/server.py               # http://127.0.0.1:8000 — chat and demo checkout
python3 src/evaluate.py --set heldout.jsonl --out report_heldout.json
python3 src/transcript.py           # regenerate the saved session in demo/
python3 tests/test_assistant.py
```

`POST /ask {"question": "بكام الشامبو؟"}` returns the answer, `mode` (`grounded` or `fallback`), the sources and the
routing decision.

## Layout

```
corpus/raw/     crawled pages, product catalogue, manifest with URLs and hashes
src/corpus.py   passages from the crawl
src/router.py   grounded vs general decision
src/retrieve.py BM25 + dense fusion
src/gate.py     answer-type veto
src/assistant.py answers and the simulated order flow
src/translations.py labelled English glosses for Arabic policies
knowledge/      general knowledge, bilingual, used only for fallback answers
app/            local chat and checkout UI
demo/           saved session served by GitHub Pages
```

Code: MIT. Product data and policies belong to Luvira Cosmetics; this repo is an independent demo and claims no
affiliation.
