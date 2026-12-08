# Coordinated disclosure policy

Findings from this project name real papers and real people, so they are
handled like security vulnerabilities: private first, verified, authors
notified, then public.

## The pipeline

1. **Private.** Every finding is born in a private repository. Automated
   flags are unproven inconsistencies, not allegations.
2. **Verified.** A finding is hand-checked against the original paper and
   the pinned reference. False positives are discarded and counted, so the
   false-positive rate is known and publishable.
3. **Authors notified.** Corresponding authors (and, where appropriate, the
   journal) receive the finding, the evidence, and the pinned reference
   version, with a reasonable window to respond or correct.
4. **Public.** After correction, or after the notification window passes,
   the finding may be published as a correction record: what the identifier
   was, what the reference says, and what happened next.

## Principles

- No public naming of papers or authors before steps 2 and 3 complete.
- Findings are framed as inconsistencies, never as fraud. Intent is not
  something a validator can measure.
- Aggregate statistics (error rates, false-positive rates) may be published
  at any time, with no paper or author identified.
- Methods and validator code are public from day one, so anyone can
  reproduce a verdict or challenge it.
