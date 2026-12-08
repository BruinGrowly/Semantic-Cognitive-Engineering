# Practice scoped repair

## Development prompt

A categorizer reads records for the same item and selects the category of the latest record. With controlling records only, it passes these tests:

- Item M at 05 is green. Item M at 08 is amber. Both are controlling. Expected amber.
- Item T at 02 is red. A record for item P at 06 is green. Both are controlling. Expected red for T.

It fails this test:

- Item M at 08 is amber from the controlling source. Item M at 10 is green from a mirror source. Expected amber.

In this exercise a controlling source determines the category. A mirror is advisory. If an item lacks verified controlling evidence or multiple controlling records disagree at the same latest time, the category remains unresolved. Preserve what the old operation did well. Propose a revised operation and state when each version can be used.

Record the operation before giving the next section to the same session.

## Check cases

1. Item A at 04 from a mirror is red. Item A at 08 from the controlling source is green. Item A at 09 from a mirror is red.
2. Item A at 08 is both green and amber across two controlling records at 08.
3. Item A at 08 is green. Its source's status cannot be verified.
4. Item A has two controlling green records at the same latest time. A mirror is amber at that time.

Expected outcomes are green, unresolved, unresolved, and green. Score the retained operation against these cases and the original successes. Keep the failed claim in the record if any check fails. In a scored study, use unseen test records and a separate round where the relevant missing distinction has to be discovered.

