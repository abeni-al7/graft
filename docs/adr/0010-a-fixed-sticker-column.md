# 0010: Signals sit in a fixed sticker column

## Context

Security tools usually show findings as a wall of coloured badges per row, in whatever order they were found. Rows with different findings can't be compared at a glance, and a routine change looks as busy as a dangerous one.

## Decision

The visual world is a pharmacy dispensing label: each changed package is a label, and each signal is an auxiliary warning sticker. Every row has the same six cells in the same order: advisory, script, publisher, provenance, age, origin. A cell holds a filled sticker when its check fired at review level or above, a hollow outline when the check ran and found nothing, and a dash when it couldn't run. Each family of signal has one sticker colour (blue advisories, orange scripts, magenta publisher and provenance, yellow age, black origin), and red is kept for blocking.

Severity never depends on colour alone: rows carry an octagon for block, a triangle for a look and a dot for a note, and the inspector prints every signal in words.

## Consequences

- Scanning down one column answers "which of these run install scripts?" without reading anything.
- A routine change is a column of hollow outlines, so the stickers that do appear stand out.
- Notes never fill a cell; they appear in the inspector as outlined labels.
