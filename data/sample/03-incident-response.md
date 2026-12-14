# Incident Response

## Severity levels

P1: robots stopped or unsafe at one or more customer sites, or customer data exposed. Page the incident commander immediately, day or night.

P2: degraded service at a customer site, such as task throughput down by more than 20 percent, with a workaround available. Page during business hours; out of hours, the on-call engineer decides.

P3: an internal tool or a non-customer-facing service is broken. Open a ticket; no page.

## On-call

Each team runs a one-week on-call rotation that starts Monday at 09:00 local time. The on-call engineer must acknowledge a page within 5 minutes for P1 and within 30 minutes for P2. If a page is not acknowledged in time it escalates to the secondary on-call, and then to the engineering manager.

On-call engineers receive a stipend of 300 euros per week on call, plus time off in lieu for any incident work done between 22:00 and 07:00.

## During an incident

The first responder opens an incident channel named `inc-<date>-<short-name>` and posts updates there at least every 30 minutes for P1 incidents. The incident commander owns communication with customers; engineers working the fix should not contact customers directly.

If robots at a site must be stopped, use the site's emergency stop procedure, never a remote firmware command. Remote stop commands can leave robots mid-aisle with a load lifted.

## After an incident

Every P1 and P2 incident gets a blameless postmortem. The draft is due within five business days, and the review meeting is held within ten business days. Postmortems list contributing factors, not a single root cause, and every action item has an owner and a due date.

The postmortem archive is searchable by error code. The most common firmware fault in the last year was E-4127, a lidar timeout during docking, which was fixed by increasing the dock approach timeout from 800 to 1,500 milliseconds.
