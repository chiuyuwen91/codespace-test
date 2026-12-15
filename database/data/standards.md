# Coding Standards (sample data, fictional company)

RULE-3: All database queries must be parameterized. Never build SQL with string formatting, concatenation or f-strings that include user input.

RULE-7: Any retry loop must have a maximum number of attempts (at most 5) and must wait between attempts with exponential backoff. Retries without a limit or without a delay are not allowed.

RULE-9: Every outbound HTTP or network call must set an explicit timeout.

RULE-12: Never write secrets (API keys, tokens, passwords, full request headers) to logs, error messages or source code. Read secrets from environment variables.

RULE-15: Worker loops that run forever must handle shutdown signals and must sleep or block between iterations. This is not a retry loop and RULE-7 does not apply to it.
