# Deployment Process

## Branches and reviews

All changes land on the main branch through pull requests. Every pull request needs one approving review from a code owner of the files it touches. Changes to the safety controller or the motion planner need two approving reviews, and one of them must come from the safety team.

Pull requests must pass the full continuous integration pipeline, which runs unit tests, the simulation regression suite and a static analysis pass. The simulation regression suite replays 1,200 recorded warehouse scenarios and fails the build if collision count or average task time regresses by more than 2 percent.

## Release trains

Backend services deploy continuously: a merge to main deploys to staging automatically, and to production after 30 minutes of healthy staging metrics.

Robot firmware follows a weekly release train. The firmware branch is cut every Thursday at 12:00 UTC. The release candidate then runs on the test fleet of 20 robots in the Rotterdam lab for 72 hours before it is rolled out to customer sites.

## Staged rollout

Firmware rolls out to customer sites in three waves: 5 percent of robots on day one, 25 percent on day two, and the rest on day four. A wave only proceeds if the error rate stays below 0.5 percent of task attempts and no P1 incident was opened against the release.

## Freezes

There is a deployment freeze for firmware during the last two weeks of December and during the week of any major customer peak, such as a retailer's annual sale. Backend services may still deploy during a freeze, but only with approval from the incident commander on duty.

## Rolling back

Any engineer may roll back a backend deploy without asking permission; write a note in #deploys afterwards. Firmware rollbacks are triggered with the command `fleetctl rollback --release <id>` and must be announced to the customer success team before they start, because robots reboot during the rollback.
