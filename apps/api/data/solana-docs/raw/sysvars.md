---
title: Sysvars
url: https://solana.com/docs/core/sysvars
section: Core Concepts > Sysvars
---

Sysvars are special read-only accounts provided by the runtime. They expose cluster data such as clock information, rent parameters, and recent instruction metadata.

Programs read sysvars when they need trusted runtime context instead of passing that information through regular program accounts.
