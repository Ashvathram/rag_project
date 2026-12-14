# Security Policies

## Secrets

Secrets never go in source code or in environment files committed to a repository. Services read secrets from the central secrets manager at start-up. A pre-commit hook scans for keys and tokens, and a secret found in the repository history must be rotated within 24 hours, even if the commit was reverted.

## Device security

Robot firmware images are signed, and robots refuse to boot an unsigned image. The signing keys live in a hardware security module, and a release needs approval from two people on the firmware release rota before it can be signed.

Laptops must have full-disk encryption and automatic screen lock after 5 minutes. A lost or stolen laptop must be reported to the security team within one hour, through the #security-help channel or by phone outside business hours.

## Access reviews

Production access is reviewed every quarter. Managers confirm that each person on their team still needs the access they have; access that is not confirmed within two weeks is removed automatically.

Contractors receive access that expires after 90 days, and it must be renewed by the hiring manager.

## Vulnerability handling

Critical vulnerabilities in services exposed to the internet must be patched within 7 days, high severity within 30 days, and medium within 90 days. Robots in the field receive security patches through the normal firmware release train, unless the security team declares an emergency release, which skips the 72-hour test-fleet soak but still uses the staged rollout waves.

## Reporting

Anyone who suspects a phishing email should use the report button in the mail client rather than forwarding the email. Reporting a suspected incident is never penalised, even if it turns out to be harmless.
