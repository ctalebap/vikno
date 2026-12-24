# Security

## Report a problem

Please do not open a public issue. Use **Report a vulnerability** on the
[Security page](https://github.com/ctalebap/vikno/security) of this repository, so
that it can be fixed before others learn of it.

Say what an attacker could do, how to repeat it, and which version you have. Leave
out calendar links, passwords, tokens and your address. This is a spare-time
project: expect a first answer within about two weeks.

Only the latest release gets fixes. A problem that is also in
[smalltv-mod](https://github.com/giovi321/smalltv-mod) should be reported there too.

## What is known

These are choices, described on the
[privacy page](docs/vikno/content/docs/privacy.md#on-your-own-network):

- The clock has no password until you set one.
- It speaks HTTP, not HTTPS, on your own network.
- `/api/plan` and `/api/usage` accept data without the password.
- The clock does not check the certificate of the weather service.

Do not make the clock reachable from the internet.

## Check a download

Each release has `SHA256SUMS.txt`. Compare it with your file:

```powershell
Get-FileHash vikno-firmware.bin
```
