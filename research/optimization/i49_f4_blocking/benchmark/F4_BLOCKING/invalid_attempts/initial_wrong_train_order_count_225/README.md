# Invalid short-prefix pilot

The first scheduler attempt failed the I49 workload configuration check after results showed 225 orders and 447 items, the I17 defaults. These JSON files are preserved as invalid diagnostics only. They are not fitness values, are not included in the F4_BLOCKING summary, and must not be used as I49 full-rollout evidence. The worker was corrected to pin I49/Train75/100 vehicles and assert 2,250 orders, 4,796 items, and the expected Train75 hash before/after rollout.
