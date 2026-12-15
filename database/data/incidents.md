# Incident Notes (sample data, fictional company)

## INC-2041: Payment gateway retry storm
Date: 2026-03-02. Severity: SEV-1. Service: checkout-service.
Summary: A change added a retry loop around the payment gateway call. The loop had no maximum attempts and no delay between attempts. When the gateway slowed down, every checkout request retried forever. Traffic to the gateway grew about 40 times in 5 minutes and the gateway rate limited all of our requests. Checkout was down for 47 minutes.
Root cause: Unbounded retry with no backoff.
Fix: Cap retries at 5 attempts and use exponential backoff with jitter. See RULE-7.

## INC-2077: Order search SQL injection attempt
Date: 2026-05-19. Severity: SEV-2. Service: order-search.
Summary: A search endpoint built its SQL query by joining user input into the query string. A security scan found that a crafted search term could read other customers' orders. No data was confirmed taken.
Root cause: SQL built from user input with string formatting.
Fix: Use parameterized queries only. See RULE-3.

## INC-2102: Profile service hang from missing HTTP timeout
Date: 2026-08-11. Severity: SEV-2. Service: profile-service.
Summary: The profile service called an address validation API with no timeout. The API stopped responding. Worker threads waited forever, the thread pool filled up, and the whole service stopped answering health checks for 31 minutes.
Root cause: Outbound HTTP call with no timeout.
Fix: Every outbound HTTP call must set a timeout. See RULE-9.

## INC-2130: API key printed in application logs
Date: 2026-10-27. Severity: SEV-3. Service: notifications-service.
Summary: A debug log line printed the full request headers, which included a third party API key. The key was found in the log search tool and had to be rotated.
Root cause: Secrets written to logs.
Fix: Never log headers, tokens or keys. See RULE-12.
