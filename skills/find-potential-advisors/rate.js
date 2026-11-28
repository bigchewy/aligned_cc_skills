#!/usr/bin/env node
// Rates evaluated candidates the same way workflow.js does, for the fallback path
// (no Workflow tool). Usage: node rate.js <evaluations.json>
// The input is a JSON array of evaluation objects. The output is the same array with
// books_counted, talk_minutes, hours, terms_counted and rating added, sorted High, Medium, Low,
// then by hours, most first.
//
// `hasUrl` and `rate` are copied from workflow.js. A test checks they stay identical.
// workflow.js is a Workflow-tool script that cannot import local files, so the copy is deliberate.

const fs = require('fs')

const hasUrl = (x) => typeof x.url === 'string' && /^https?:\/\//.test(x.url)

function rate(e) {
  const books = (e.books || []).filter(hasUrl)
  const talks = (e.talks || []).filter((t) => hasUrl(t) && t.minutes > 0)
  const terms = (e.distinctive_terms || []).filter(hasUrl)
  const minutes = talks.reduce((sum, t) => sum + t.minutes, 0)
  const hours = Math.round((minutes / 60) * 10) / 10
  let rating = 'Low'
  if (books.length >= 2 && hours >= 5 && terms.length >= 3) rating = 'High'
  else if ((books.length >= 1 || hours >= 2) && terms.length >= 1) rating = 'Medium'
  return {
    ...e,
    books_counted: books.length,
    talk_minutes: talks.map((t) => t.minutes),
    hours,
    terms_counted: terms.length,
    rating,
  }
}

function fail(message) {
  process.stderr.write(`rate.js: ${message}\n`)
  process.exit(1)
}

function main() {
  const file = process.argv[2]
  if (!file) fail('give the path of an evaluations JSON file: node rate.js <evaluations.json>')
  let raw
  try {
    raw = fs.readFileSync(file, 'utf8')
  } catch (err) {
    fail(`cannot read ${file}: ${err.code || err.message}`)
  }
  let data
  try {
    data = JSON.parse(raw)
  } catch (err) {
    fail(`${file} is not valid JSON: ${err.message.split('\n')[0]}`)
  }
  if (!Array.isArray(data)) fail(`${file} must hold a JSON array of evaluations`)
  if (data.some((e) => e === null || typeof e !== 'object' || Array.isArray(e))) {
    fail(`every item in ${file} must be an evaluation object`)
  }
  const order = { High: 0, Medium: 1, Low: 2 }
  const evaluations = data.map(rate)
  evaluations.sort((a, b) => order[a.rating] - order[b.rating] || b.hours - a.hours)
  process.stdout.write(`${JSON.stringify(evaluations, null, 2)}\n`)
}

main()
