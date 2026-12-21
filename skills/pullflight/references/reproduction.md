# Reproduce first

No reproduction, no fix. A plausible-looking patch for a bug that does
not reproduce on current main is the definition of a drive-by PR.

## Steps

1. **Check current main, line by line.** Issues stay open after their
   fix merges under a different PR number. Confirm the broken code path
   still exists as reported.
2. **Write the smallest reproduction.** One script or one test, minimal
   inputs, no unrelated setup. It should fail for exactly the reported
   reason — not a different error that happens to occur nearby.
3. **Run it on main and save the output.** The traceback or wrong result
   is evidence for the PR description.
4. **Prove reachability for self-found bugs.** Show the broken path is
   reachable through a public or actively used entry point and produces
   a wrong result or crash in realistic use. "This crashes if you pass
   nonsense to a private helper" is not a contribution.
5. **Keep the reproduction.** It becomes the regression test, or the
   before/after evidence in the description.

## If it does not reproduce

Say so, with what you tried and on which commit. Possibilities: already
fixed, environment-specific, or the report is incomplete. All three are
useful findings; none of them justify opening a fix PR anyway.
