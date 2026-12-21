<!--
pullflight review-reply patterns.
Verify each comment against the code first. Fix only what the evidence
supports. One push per round, sibling paths swept. Keep it short.
-->

## When you fixed it

> Good catch — fixed in <commit>. The same pattern existed in
> `<sibling path>`; I updated that too and added a test covering both.

## When the comment is partly right

> You're right about <part>. I changed <X>. I kept <Y> because
> <evidence: test/behaviour/doc link> — happy to change it if you'd
> rather have <alternative>.

## When you believe the code is already correct

> I checked this against <test/doc/behaviour>: <evidence>. So I left
> it as is — but if I'm missing context, point me at it and I'll update.

<!-- Never argue from authority you do not have, never cite tests you
     did not run, and never reply before re-reading the thread — the
     comment may already be answered. -->

## When a conflict is resolved

> The conflict is resolved from my side in <commit>; the earlier
> request for help can be ignored. The PR should read pullflight now.

## When the PR is closed under a policy

> Understood — thanks for explaining the policy, and for the work on
> this project. I'll follow the <issue-first / discussion> route if I
> contribute again.

<!-- Then stop. Do not reopen, do not resubmit the same change. -->
