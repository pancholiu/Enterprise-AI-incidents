"""Seed the database with realistic sample incidents for local development.

Inserts rows directly through the ORM (not the API) so ``created_at`` can be spread over the
past months. Output is deterministic for a given ``--seed``.

Seeded incidents are marked ``is_protected``: the API refuses to delete them (409), so the
sample history stays complete for demos and, later, for retrieval and evaluation.

Usage (from ``backend/`` with the virtual environment active)::

    python scripts/seed_incidents.py                 # 300 incidents, refuses if table not empty
    python scripts/seed_incidents.py --reset         # delete all incidents first
    python scripts/seed_incidents.py --count 50 --seed 7
"""

import argparse
import random
import sys
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import create_db_engine
from app.models.incident import Incident, IncidentSeverity, IncidentStatus

HISTORY_DAYS = 180


@dataclass(frozen=True)
class Scenario:
    services: tuple[str, ...]
    title: str
    symptoms: str
    impact: str
    findings: str
    root_cause: str
    resolution: str
    # Relative weights for low / medium / high.
    severity_weights: tuple[int, int, int]


SCENARIOS: tuple[Scenario, ...] = (
    Scenario(
        services=("payments-api", "order-service", "checkout-web", "billing-service"),
        title="Elevated 5xx error rate on {service}",
        symptoms="Error rate on {service} rose to {pct}% (baseline below 0.5%) starting at "
        "{time} UTC. Most failures are HTTP 503 returned by the upstream load balancer.",
        impact="Roughly {count} customer requests failed during the window.",
        findings="Errors correlate with deployment {version}. Pods on {host} restart repeatedly.",
        root_cause="Release {version} introduced a blocking call in the request path that "
        "exhausted the worker pool under peak traffic.",
        resolution="Rolled back to the previous release, then shipped a fix moving the call to a "
        "background task. Added a worker-saturation alert.",
        severity_weights=(1, 3, 6),
    ),
    Scenario(
        services=("postgres-primary", "reporting-db", "orders-db"),
        title="Database connection pool exhausted on {service}",
        symptoms="Applications report 'too many clients already'. Active connections reached "
        "{count} of {limit} allowed.",
        impact="Dependent services time out on write operations; read replicas unaffected.",
        findings="A batch job opened connections without returning them to the pool.",
        root_cause="The nightly export job leaked connections when a query raised an exception "
        "before the session was closed.",
        resolution="Killed idle sessions, patched the job to use a context-managed session and "
        "set idle_in_transaction_session_timeout to 5 minutes.",
        severity_weights=(1, 4, 5),
    ),
    Scenario(
        services=("auth-service", "sso-provider", "api-gateway"),
        title="TLS certificate expiring in {days} days on {service}",
        symptoms="Certificate monitoring flagged the public certificate for {service} as "
        "expiring in {days} days. Automatic renewal did not run.",
        impact="No user impact yet. Expiry would break all logins and API calls.",
        findings="The renewal cron job has failed silently since the secret store migration.",
        root_cause="The renewal job still referenced the old secret store path and failed "
        "without alerting.",
        resolution="Renewed the certificate manually, fixed the secret path and added an alert "
        "on renewal job failures.",
        severity_weights=(4, 5, 1),
    ),
    Scenario(
        services=("auth-service", "sso-provider"),
        title="Users unable to log in via SSO on {service}",
        symptoms="Login attempts fail with 'invalid_grant' after the identity provider redirect. "
        "Help desk received {count} tickets in {minutes} minutes.",
        impact="Employees cannot access internal applications that depend on SSO.",
        findings="Clock skew of {seconds} seconds detected on {host}.",
        root_cause="NTP was disabled on {host} after an image update, so token timestamps were "
        "rejected as not yet valid.",
        resolution="Re-enabled NTP, resynchronized clocks and added a clock-drift check to the "
        "base image validation.",
        severity_weights=(0, 3, 7),
    ),
    Scenario(
        services=("redis-cache", "session-store"),
        title="High memory usage and evictions on {service}",
        symptoms="Memory usage on {service} reached {pct}% with {count} evictions per second.",
        impact="Cache hit ratio dropped, increasing latency on dependent APIs by {ms} ms.",
        findings="A new feature stores large uncompressed payloads with no TTL.",
        root_cause="Keys written by the recommendations feature had no expiry and grew without "
        "bound.",
        resolution="Added a 24-hour TTL to the affected keys, purged stale entries and raised "
        "the memory alert threshold earlier.",
        severity_weights=(3, 5, 2),
    ),
    Scenario(
        services=("kafka-cluster", "event-bus", "notification-service"),
        title="Consumer lag growing on {queue} topic",
        symptoms="Consumer group lag on '{queue}' reached {count} messages and keeps growing.",
        impact="Downstream notifications and analytics are delayed by about {minutes} minutes.",
        findings="One consumer instance is stuck processing a malformed message.",
        root_cause="A message with an unexpected schema caused the consumer to retry forever "
        "instead of sending it to the dead-letter queue.",
        resolution="Moved the poison message to the dead-letter queue, added a retry limit and "
        "schema validation before processing.",
        severity_weights=(3, 5, 2),
    ),
    Scenario(
        services=("file-storage", "backup-service", "log-aggregator"),
        title="Disk usage above {pct}% on {host}",
        symptoms="Disk usage on {host} reached {pct}% and is growing about {gb} GB per hour.",
        impact="Writes will fail once the volume is full; service currently healthy.",
        findings="Log rotation is not compressing files older than one day.",
        root_cause="A configuration change disabled compression in the log rotation policy.",
        resolution="Restored the rotation policy, compressed old logs and freed {pct}% of the "
        "volume.",
        severity_weights=(4, 4, 2),
    ),
    Scenario(
        services=("search-service", "user-profile-api", "inventory-service"),
        title="p95 latency above {ms} ms on {service}",
        symptoms="p95 latency on {service} rose from 120 ms to {ms} ms over the last hour.",
        impact="Pages that depend on {service} load slowly; no errors reported.",
        findings="A slow query appears in the database logs after the latest index change.",
        root_cause="A migration dropped a composite index used by the main listing query, "
        "causing full table scans.",
        resolution="Recreated the index concurrently and added a query-plan regression test.",
        severity_weights=(4, 5, 1),
    ),
    Scenario(
        services=("vpn-gateway", "corporate-network"),
        title="Remote users disconnected from {service} in {region}",
        symptoms="VPN sessions in {region} drop every few minutes. {count} users affected.",
        impact="Remote employees in {region} cannot reach internal tools reliably.",
        findings="Packet loss of {pct}% on the primary ISP link for the {region} site.",
        root_cause="Upstream ISP maintenance degraded the primary link and failover did not "
        "trigger because the health probe target was still reachable.",
        resolution="Forced failover to the secondary link and changed the probe to measure "
        "packet loss, not only reachability.",
        severity_weights=(1, 5, 4),
    ),
    Scenario(
        services=("email-relay", "notification-service"),
        title="Outbound emails delayed or rejected by {service}",
        symptoms="The {service} queue has {count} pending messages. Several providers return "
        "'550 rejected: sender reputation'.",
        impact="Password reset and order confirmation emails are delayed.",
        findings="Sending IP appears on a public blocklist.",
        root_cause="A compromised internal account sent bulk spam through the relay, damaging "
        "the sending IP reputation.",
        resolution="Disabled the account, requested delisting, enforced per-user rate limits and "
        "SPF/DKIM checks on the relay.",
        severity_weights=(2, 5, 3),
    ),
    Scenario(
        services=("ci-pipeline", "artifact-registry"),
        title="Build pipeline failing on {service}",
        symptoms="All builds fail at the dependency install step with timeout errors since "
        "{time} UTC.",
        impact="Developers cannot merge or deploy changes.",
        findings="The {service} runner cannot reach the package mirror.",
        root_cause="A firewall rule update removed egress access from the runners to the "
        "package mirror.",
        resolution="Restored the firewall rule and added a synthetic check for runner egress.",
        severity_weights=(3, 6, 1),
    ),
    Scenario(
        services=("api-gateway", "load-balancer"),
        title="Intermittent 502 errors from {service}",
        symptoms="About {pct}% of requests through {service} return 502 Bad Gateway.",
        impact="Random failures across multiple customer-facing applications.",
        findings="Backend keep-alive timeout is shorter than the gateway idle timeout.",
        root_cause="Backends closed idle connections before the gateway did, so the gateway "
        "reused dead connections.",
        resolution="Set backend keep-alive timeout above the gateway idle timeout and documented "
        "the requirement.",
        severity_weights=(1, 4, 5),
    ),
    Scenario(
        services=("dns", "corporate-network"),
        title="Internal DNS resolution failures for {domain}",
        symptoms="Lookups for {domain} intermittently return SERVFAIL from {host}.",
        impact="Services using {domain} fail to connect to their dependencies.",
        findings="One of the two internal resolvers has an outdated zone file.",
        root_cause="Zone transfer to the secondary resolver failed after a TSIG key rotation.",
        resolution="Updated the TSIG key on the secondary, forced a zone transfer and added "
        "zone serial monitoring.",
        severity_weights=(1, 4, 5),
    ),
    Scenario(
        services=("erp-integration", "reporting-service"),
        title="Nightly sync job failed on {service}",
        symptoms="The nightly synchronization job on {service} exited with code {code} after "
        "processing {count} records.",
        impact="Morning reports show yesterday's figures; finance team notified.",
        findings="The external ERP API returned HTTP 429 after a quota change.",
        root_cause="The vendor lowered the API rate limit and the job had no backoff logic.",
        resolution="Added exponential backoff and request batching, then re-ran the job "
        "successfully.",
        severity_weights=(5, 4, 1),
    ),
    Scenario(
        services=("monitoring-stack", "log-aggregator"),
        title="Missing metrics from {service} since {time} UTC",
        symptoms="Dashboards show gaps for {count} hosts. No alerts fired for the gap.",
        impact="Reduced visibility; other incidents may go undetected.",
        findings="The metrics agent crashed after an automatic update to {version}.",
        root_cause="Agent version {version} has a known memory leak on hosts with many containers.",
        resolution="Pinned the agent to the previous version and added an alert on missing "
        "heartbeat metrics.",
        severity_weights=(4, 5, 1),
    ),
    Scenario(
        services=("inventory-service", "order-service"),
        title="Stock levels out of sync between {service} and warehouse system",
        symptoms="{count} products show available stock that the warehouse reports as zero.",
        impact="Customers can place orders for unavailable items.",
        findings="Webhook deliveries from the warehouse system failed for several hours.",
        root_cause="The webhook signing secret was rotated on one side only.",
        resolution="Aligned the secret, replayed missed events and added an alert on webhook "
        "signature failures.",
        severity_weights=(1, 5, 4),
    ),
    Scenario(
        services=("user-profile-api", "auth-service"),
        title="Suspicious login activity detected on {service}",
        symptoms="{count} failed login attempts from {ip_count} IP addresses within {minutes} "
        "minutes, targeting existing accounts.",
        impact="Possible credential stuffing attack; no confirmed account takeover.",
        findings="Attempts use credentials from a known public breach list.",
        root_cause="Credential stuffing attack using leaked credentials from a third-party breach.",
        resolution="Enabled rate limiting per IP and account, forced password resets for "
        "matched accounts and required MFA for admin roles.",
        severity_weights=(0, 3, 7),
    ),
    Scenario(
        services=("backup-service", "postgres-primary"),
        title="Backup job failed for {service}",
        symptoms="Scheduled backup for {service} failed {count} times in a row with "
        "'permission denied' on the target bucket.",
        impact="No valid backup in the last {hours} hours; recovery point objective at risk.",
        findings="The backup role lost write permission after an IAM policy cleanup.",
        root_cause="An IAM cleanup removed a permission the backup role still needed.",
        resolution="Restored the permission, ran a manual backup, verified a test restore and "
        "added a policy test for the backup role.",
        severity_weights=(1, 4, 5),
    ),
    Scenario(
        services=("checkout-web", "customer-portal"),
        title="Blank page reported on {service} for some browsers",
        symptoms="Users on older browsers see a blank page after the latest frontend release. "
        "Console shows a syntax error in the main bundle.",
        impact="Approximately {pct}% of sessions cannot use {service}.",
        findings="The build target was changed to a newer ECMAScript version.",
        root_cause="A build configuration change dropped transpilation for browsers still in "
        "the support matrix.",
        resolution="Restored the previous build target and added a browser compatibility check "
        "to the CI pipeline.",
        severity_weights=(2, 5, 3),
    ),
    Scenario(
        services=("payments-api", "billing-service"),
        title="Payment provider timeouts on {service}",
        symptoms="Calls from {service} to the external payment provider time out after "
        "{seconds} seconds. Failure rate {pct}%.",
        impact="Customers see 'payment could not be processed' at checkout.",
        findings="Provider status page reports degraded performance in {region}.",
        root_cause="Degradation at the external payment provider in {region}.",
        resolution="Switched traffic to the secondary provider region until the incident "
        "closed, then added an automatic failover rule.",
        severity_weights=(0, 3, 7),
    ),
    Scenario(
        services=("reporting-service", "file-storage"),
        title="Scheduled report generation slow on {service}",
        symptoms="Monthly reports take {hours} hours instead of 20 minutes.",
        impact="Management reports delivered late; no data loss.",
        findings="Report queries run on the primary database instead of the replica.",
        root_cause="A configuration refactor pointed the reporting connection string to the "
        "primary database.",
        resolution="Pointed reporting back to the read replica and added a configuration test.",
        severity_weights=(6, 3, 1),
    ),
    Scenario(
        services=("search-service",),
        title="Search results missing recently added items",
        symptoms="Items created after {time} UTC do not appear in search results. {count} "
        "items affected.",
        impact="Users cannot find new products or documents.",
        findings="Indexing worker is stopped and its queue is full.",
        root_cause="The indexing worker crashed with an out-of-memory error on an unusually "
        "large document.",
        resolution="Restarted the worker with a document size limit, reindexed the backlog and "
        "added a queue depth alert.",
        severity_weights=(3, 5, 2),
    ),
    Scenario(
        services=("notification-service", "mobile-push"),
        title="Push notifications not delivered on {service}",
        symptoms="Delivery success rate dropped to {pct}% for mobile push notifications.",
        impact="Users do not receive order and security alerts on mobile.",
        findings="The push provider rejects requests with 'invalid credentials'.",
        root_cause="The push provider API key expired and was not tracked in the secret "
        "rotation calendar.",
        resolution="Rotated the key, added it to the rotation calendar with expiry alerts.",
        severity_weights=(2, 5, 3),
    ),
    Scenario(
        services=("corporate-network", "office-wifi"),
        title="Wi-Fi outage at {region} office",
        symptoms="Wireless access points at the {region} office are offline. {count} "
        "employees affected.",
        impact="Employees at the site rely on wired connections or mobile hotspots.",
        findings="The PoE switch powering the access points rebooted and failed to come back.",
        root_cause="Hardware failure of the PoE switch power supply.",
        resolution="Replaced the switch, restored configuration from backup and added the "
        "device to hardware health monitoring.",
        severity_weights=(3, 5, 2),
    ),
    Scenario(
        services=("kubernetes-cluster", "container-platform"),
        title="Pods stuck in CrashLoopBackOff on {host}",
        symptoms="{count} pods on node {host} are in CrashLoopBackOff after a node update.",
        impact="Reduced capacity for services scheduled on the node.",
        findings="Container runtime version mismatch after the node image update.",
        root_cause="The node image update installed a container runtime version incompatible "
        "with the cluster version.",
        resolution="Cordoned and drained the node, rolled back the image and pinned the runtime "
        "version.",
        severity_weights=(3, 5, 2),
    ),
    Scenario(
        services=("hr-portal", "customer-portal", "intranet"),
        title="Password reset emails not received on {service}",
        symptoms="Users requesting password resets on {service} do not receive the email. "
        "{count} help desk tickets.",
        impact="Users locked out cannot regain access without help desk intervention.",
        findings="Reset emails are sent but land in spam due to a missing DKIM signature.",
        root_cause="DKIM signing was not configured for the new sending subdomain.",
        resolution="Configured DKIM for the subdomain and verified delivery to major providers.",
        severity_weights=(3, 5, 2),
    ),
    Scenario(
        services=("api-gateway",),
        title="Rate limiting blocking legitimate partner traffic",
        symptoms="Partner integration receives HTTP 429 at {count} requests per minute, below "
        "the contracted limit.",
        impact="Partner order submissions are delayed.",
        findings="Rate limit rule applies per gateway node instead of globally.",
        root_cause="A scaling event added gateway nodes, and the per-node limit was configured "
        "assuming a fixed node count.",
        resolution="Moved rate limiting to a shared counter in the cache cluster.",
        severity_weights=(2, 6, 2),
    ),
    Scenario(
        services=("orders-db", "postgres-primary"),
        title="Replication lag of {minutes} minutes on {service} replica",
        symptoms="Read replica for {service} is {minutes} minutes behind the primary.",
        impact="Users see stale order status in their account pages.",
        findings="A long-running analytical query on the replica blocks WAL replay.",
        root_cause="An ad-hoc analytical query held a lock that delayed WAL replay on the replica.",
        resolution="Cancelled the query, set max_standby_streaming_delay and moved analytics to "
        "a dedicated replica.",
        severity_weights=(3, 5, 2),
    ),
    Scenario(
        services=("intranet", "hr-portal", "document-management"),
        title="{service} unavailable after scheduled maintenance",
        symptoms="{service} returns HTTP 500 since the maintenance window ended at {time} UTC.",
        impact="Employees cannot access internal documents and HR forms.",
        findings="Application cannot read its configuration file after the OS patch.",
        root_cause="The OS patch reset file permissions on the configuration directory.",
        resolution="Restored permissions, added a post-maintenance smoke test to the runbook.",
        severity_weights=(2, 5, 3),
    ),
    Scenario(
        services=("document-management", "file-storage"),
        title="File uploads failing on {service}",
        symptoms="Uploads larger than {mb} MB fail with HTTP 413 on {service}.",
        impact="Users cannot upload large contracts and scanned documents.",
        findings="The reverse proxy body size limit was reset to its default.",
        root_cause="A proxy configuration template overwrote the custom client_max_body_size.",
        resolution="Restored the limit in the template and added a configuration drift check.",
        severity_weights=(4, 5, 1),
    ),
)

HOST_PREFIXES = ("app", "web", "db", "worker", "node", "cache", "edge")
REGIONS = ("eu-west", "eu-central", "us-east", "us-west", "ap-southeast", "sa-east")
QUEUES = ("orders.created", "payments.settled", "user.events", "inventory.updates", "audit.log")
DOMAINS = ("internal.corp", "svc.cluster.local", "erp.corp", "hr.corp", "db.corp")
VERSIONS = ("v2.14.0", "v2.14.1", "v3.0.0", "v3.1.2", "v1.9.7", "v4.2.0", "v2.8.3")


def _placeholders(rng: random.Random, service: str, created_at: datetime) -> dict[str, object]:
    return {
        "service": service,
        "host": f"{rng.choice(HOST_PREFIXES)}-{rng.randint(1, 40):02d}",
        "region": rng.choice(REGIONS),
        "queue": rng.choice(QUEUES),
        "domain": rng.choice(DOMAINS),
        "version": rng.choice(VERSIONS),
        "time": created_at.strftime("%H:%M"),
        "pct": rng.choice((3, 7, 12, 18, 25, 35, 42, 87, 91, 94, 97)),
        "count": rng.choice((40, 120, 350, 800, 1500, 4200, 12000, 56000)),
        "limit": rng.choice((100, 200, 500)),
        "minutes": rng.randint(5, 90),
        "seconds": rng.choice((10, 30, 45, 90, 120, 300)),
        "hours": rng.randint(3, 48),
        "ms": rng.choice((450, 800, 1200, 2500, 4000)),
        "days": rng.randint(2, 14),
        "gb": rng.randint(2, 9),
        "mb": rng.choice((10, 25, 50)),
        "code": rng.choice((1, 2, 137, 143)),
        "ip_count": rng.randint(20, 900),
    }


def _random_created_at(rng: random.Random, now: datetime) -> datetime:
    # Squaring a uniform value skews towards recent dates, like a real incident history.
    age_days = (rng.random() ** 2) * HISTORY_DAYS
    return now - timedelta(days=age_days, seconds=rng.randint(0, 3600))


def _pick_status(rng: random.Random, age: timedelta) -> IncidentStatus:
    if age > timedelta(days=14):
        weights = (2, 3, 95)
    elif age > timedelta(days=2):
        weights = (15, 25, 60)
    else:
        weights = (45, 40, 15)
    return rng.choices(list(IncidentStatus), weights=weights)[0]


def _time_to_resolve(rng: random.Random, severity: IncidentSeverity) -> timedelta:
    max_hours = {
        IncidentSeverity.HIGH: 8,
        IncidentSeverity.MEDIUM: 48,
        IncidentSeverity.LOW: 120,
    }[severity]
    return timedelta(minutes=rng.randint(15, max_hours * 60))


def build_incident(rng: random.Random, now: datetime) -> Incident:
    scenario = rng.choice(SCENARIOS)
    service = rng.choice(scenario.services)
    created_at = _random_created_at(rng, now)
    values = _placeholders(rng, service, created_at)

    severity = rng.choices(list(IncidentSeverity), weights=scenario.severity_weights)[0]
    status = _pick_status(rng, now - created_at)

    sections = [
        scenario.symptoms.format(**values),
        f"Impact: {scenario.impact.format(**values)}",
    ]
    resolved_at: datetime | None = None
    updated_at = created_at

    if status is IncidentStatus.RESOLVED:
        resolved_at = min(created_at + _time_to_resolve(rng, severity), now)
        updated_at = resolved_at
        sections += [
            f"Findings: {scenario.findings.format(**values)}",
            f"Root cause: {scenario.root_cause.format(**values)}",
            f"Resolution: {scenario.resolution.format(**values)}",
        ]
    elif status is IncidentStatus.INVESTIGATING:
        updated_at = min(created_at + timedelta(minutes=rng.randint(5, 240)), now)
        sections.append(f"Findings so far: {scenario.findings.format(**values)}")

    return Incident(
        title=scenario.title.format(**values)[:200],
        description="\n\n".join(sections),
        severity=severity,
        status=status,
        affected_service=service,
        created_at=created_at,
        updated_at=updated_at,
        resolved_at=resolved_at,
        is_protected=True,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed sample incidents for development.")
    parser.add_argument("--count", type=int, default=300, help="number of incidents (default 300)")
    parser.add_argument("--seed", type=int, default=42, help="random seed (default 42)")
    parser.add_argument("--reset", action="store_true", help="delete all incidents first")
    args = parser.parse_args()

    settings = get_settings()
    if settings.app_env == "production":
        print("Refusing to seed: APP_ENV is 'production'.", file=sys.stderr)
        return 1

    rng = random.Random(args.seed)
    now = datetime.now(UTC)
    engine = create_db_engine(settings)

    with Session(engine) as session:
        existing = session.scalar(select(func.count()).select_from(Incident)) or 0
        if existing and not args.reset:
            print(
                f"Table already has {existing} incidents. Use --reset to replace them.",
                file=sys.stderr,
            )
            return 1
        if args.reset:
            session.execute(delete(Incident))

        session.add_all(build_incident(rng, now) for _ in range(args.count))
        session.commit()

    print(f"Inserted {args.count} incidents (seed={args.seed}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
