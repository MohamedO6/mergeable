# Security

Use GitHub private vulnerability reporting if enabled or contact the maintainer
privately. Avoid public issues containing secrets or private repository data.

Keep PR checks on read-only pull_request workflows. Pin the action to a reviewed
commit. Do not use pull_request_target to run a contributor's checkout.

Treat descriptions, policy excerpts, repository files and tool output as
untrusted data. Run the optional replay command only on trusted code with
a trusted image. Keep the local playground on loopback.
