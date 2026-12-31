# CursorOS Design Philosophy

CursorOS is intended to be a capable operating system that remains understandable and respectful of its users.

## 1. User control by default

Users should be able to choose optional applications and components during installation and manage those choices later.

## 2. Minimal background activity

A service should have a clear purpose. Optional features should not become permanent background processes without a good reason.

Prefer:

- on-demand activation;
- systemd socket or D-Bus activation where appropriate;
- event-driven behavior instead of constant polling;
- existing Linux services and interfaces where possible;
- clear controls for optional services.

Do not disable essential system services merely to make process counts look smaller.

## 3. Transparency

Users should be able to understand:

- what is running;
- why it started;
- what resources it uses;
- whether it communicates over a network;
- how to disable optional functionality.

## 4. Safe updates and recovery

System updates, driver changes, and recovery features must be designed carefully. Show meaningful warnings, preserve user choice, and test recovery paths before recommending them.

## 5. Privacy

Do not collect or transmit usage data by default. Diagnostics should be local unless the user explicitly chooses to share a report.

## 6. Reuse the Linux ecosystem

CursorOS should build on established Linux components rather than replacing them without a strong reason. This improves maintainability and reduces duplicated work.

## 7. Honest project status

Documentation must distinguish between planned, in-progress, testing, and completed features. A mockup or roadmap item is not an implemented feature.
