# Decisions

Why the project looks and works the way it does, one file per area:
[style](style.md), [video-type](video-type.md), [pipeline](pipeline.md), [archive](archive.md),
[process](process.md), [sharing](sharing.md), [store](store.md). [STYLE.md](../STYLE.md) always holds the *current*
rules.

Each area file has three sections:

- **Why it … this way:** the current reasons, one bullet per topic;
- **Mistakes not to repeat:** what was tried and rejected, so nobody tries it again;
- **Log:** one entry per decision since the compaction, oldest first.

## Adding a decision

In the same pull request as the change, add an entry at the end of the area file's Log:

```markdown
### <yyyy-mm-dd>: <short title> (<GitHub handle, or "project owner">)

**Feedback:** <what was asked, in the requester's words where possible>

**Decision:** <what changed and why: values, edits affected, trade-offs>
```

## Rules

- **Keep the summary true.** If the decision changes a reason, edit that bullet; if something was
  rejected, add it to the mistakes. The Log keeps what was asked and when.
- **One entry per decision.** If a request changes two things, write two entries.
- **Keep the rules in sync.** If a decision changes a rule, update the matching STYLE.md
  section in the same pull request. `tests/test_decisions.py` checks the format.
