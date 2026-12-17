# 0013 · Recover a backup by its original operation

Accepted for [synthetic Save Counter tests](../../experiments/save-counter/README.md#losing-both-processes).

A surviving parent previously predicted the next revision. Another writer can take that number. Choosing the latest backup or matching a digest also fails when several requests save identical bytes.

Before launching the writer, exclusively create a checksummed request containing a random operation ID, ROM SHA-256 and SRAM SHA-256 in the private test workspace. Bind that ID to the verified revision inside the same transaction as the backup. Reject a second committed use of the ID. The cost is a separate request file and an indexed database entry per tracked backup.

After both processes exit, inspect by the original ID and validate the request, operation binding, receipt and full payload in a read-only transaction. An absent binding leaves the result unconfirmed. Invalid or unavailable storage fails inspection. Neither case authorizes retry. Committed bytes establish what the archive contains, without establishing that the caller received a reply.

The test harness retains the operation ID and directory for targeted recovery. A separate inventory reader receives the directory alone. It joins request files to tracked database operations by ID and labels unmatched entries without attempting repairs. The initial design required an idle fixture. The [live inventory test](../../experiments/save-counter/README.md#inventory-during-a-write) now supports cooperating append-only writers. Automatic selection would risk restoring an unrelated save. Checksums target accidental damage. This is disposable storage with trusted parents and a fresh schema. Revisit before durable use, including request removal and replacement, authentication, safe retention, database migration, recovery from a host crash and protection against filesystem replacement. No device or personal-save access follows from this decision.
