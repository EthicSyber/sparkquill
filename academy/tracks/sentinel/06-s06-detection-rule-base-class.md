---
title: "S6: The DetectionRule base class"
group: "Arc 2: Rules and findings"
summary: abstract class DetectionRule, virtual/override, and a rule engine that runs them all.
status: outline
---
## What this lesson will cover

- `abstract class DetectionRule` with `Name`, `Severity` and `abstract Evaluate(...)`.
- BruteForceRule, CredentialStuffingRule and SuccessAfterFailuresRule as subclasses.
- A rule engine looping over a `List<DetectionRule>`.
- `sealed` rule classes.
