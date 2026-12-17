#!/usr/bin/env node
// Writes the evidence file beside a brief: every source, quote and gap for every candidate.
// Usage: node evidence.js <run result JSON> <brief path>
// The first argument is the Workflow tool's saved output file. On the fallback path it is a JSON
// file with the same fields: research, candidates, profiles, evaluations, skipped.
// The output is <brief stem>.evidence.md. Its path is printed.
//
// The brief holds what the user decides from. An agent used to copy all of this into it, which
// made briefs of 56 to 87 KB and took over 3 minutes of writing.

const fs = require('fs')

function fail(message) {
  process.stderr.write(`evidence.js: ${message}\n`)
  process.exit(1)
}

const bullets = (items, line) => (items || []).map((x) => `- ${line(x)}`)
const block = (title, lines) => (lines.length ? [`**${title}**`, '', ...lines, ''] : [])

function researchSection(r) {
  return [
    `### ${r.question}`, '',
    ...block('Findings', bullets(r.findings, (f) => `${f.claim} (${f.source_type}) ${f.source_url}`)),
    ...block('Approaches', bullets(r.approaches, (a) => `${a.name}: ${a.evidence} ${(a.source_urls || []).join(' ')}`)),
    ...block('People named', bullets(r.names_mentioned, (n) => `${n.name}: ${n.why} ${n.source_url}`)),
  ]
}

function candidateSection(c, p = {}, e = {}) {
  const rating = e.rating
    ? [`Rated ${e.rating}: ${e.books_counted} books, ${e.hours} hours, ${e.terms_counted} terms.`, '']
    : ['No rating.', '']
  return [
    `### ${c.name}`, '',
    ...rating,
    `Why considered: ${c.why_considered} ${c.source_url}`, '',
    ...(p.name ? [`Credentials: ${p.credentials}`, '', `Approach: ${p.approach}`, '', `Fit: ${p.fit}`, ''] : []),
    ...block('Key works', bullets(p.key_works, (w) => `${w.title} (${w.year}) ${w.url}`)),
    ...block('Profile sources', bullets(p.sources, (url) => url)),
    ...block('Books', bullets(e.books, (b) => `${b.title} (${b.year}) ${b.url}`)),
    ...block('Talks and podcasts', bullets(e.talks, (t) => `${t.title}, ${t.minutes} min ${t.url}`)),
    ...block('Distinctive terms', bullets(e.distinctive_terms, (t) => `${t.term} ${t.url}`)),
    ...block('Quotes', bullets(e.quotes, (q) => `"${q.text}" — ${q.url}`)),
    ...(e.availability ? [`Availability: ${e.availability}`, ''] : []),
    ...block('Not verified by the profile agent', bullets(p.unverified, (x) => x)),
    ...block('Not found by the evaluate agent', bullets(e.not_found, (x) => x)),
  ]
}

function main() {
  const [file, brief] = process.argv.slice(2)
  if (!file || !brief) fail('usage: node evidence.js <run result JSON> <brief path>')
  let saved
  try {
    saved = JSON.parse(fs.readFileSync(file, 'utf8'))
  } catch (err) {
    fail(`cannot read ${file} as JSON: ${err.message.split('\n')[0]}`)
  }
  const run = (saved && saved.result) || saved
  if (!run || !Array.isArray(run.research) || !Array.isArray(run.candidates)) {
    fail(`${file} has no research and candidates, so there is no evidence to write`)
  }
  const named = (list, name) => (list || []).find((x) => x.name === name)
  const order = (run.evaluations || []).map((e) => e.name)
  const rank = (c) => (order.includes(c.name) ? order.indexOf(c.name) : order.length)
  const lines = [
    '# Evidence for the advisor search', '',
    'Everything the agents returned, as it was before the brief was checked. Where this file and',
    'the brief differ, the brief is right.', '',
    '## Candidates', '',
    ...[...run.candidates].sort((a, b) => rank(a) - rank(b))
      .flatMap((c) => candidateSection(c, named(run.profiles, c.name), named(run.evaluations, c.name))),
    '## Research', '',
    ...run.research.flatMap(researchSection),
    '## Steps that failed', '',
    ...((run.skipped || []).length ? bullets(run.skipped, (x) => x) : ['None.']), '',
  ]
  const out = `${brief.replace(/\.md$/, '')}.evidence.md`
  fs.writeFileSync(out, lines.join('\n'))
  process.stdout.write(`${out}\n`)
}

main()
