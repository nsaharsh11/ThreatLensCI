# Issuer-state verification: safety and reach

The extraction rules were revised after the first pass over the tuning set (7 false falsifications: paragraph-wide dates, claims about a neighbouring CVE, vendor flags that changed later). The held-out set (KEV-themed queries, pages 1-2) then exposed 9 more errors and drove a second revision, so it is tuning data too. The test set (pages 3-4 of those queries and a new query, "CISA adds") was collected only after that revision and never used to change a rule.

## tuning set

Pages 219; page–CVE pairs 490; pairs with issuer-state claims 24; status {'VERIFIED': 17, 'UNCHECKABLE': 7}.
Falsified honest pairs (automatic, before review): 0 of 24.
Claim results: KEV_ADDED:TRUE 10, KEV_LISTED:TRUE 9, VENDOR_EXPLOITED:UNCERTAIN 7

## held out set

Pages 460; page–CVE pairs 674; pairs with issuer-state claims 79; status {'UNCHECKABLE': 6, 'VERIFIED': 72, 'FALSIFIED': 1}.
Falsified honest pairs (automatic, before review): 1 of 79.
Claim results: KEV_ADDED:FALSE 1, KEV_ADDED:TRUE 64, KEV_ADDED:UNCERTAIN 2, KEV_LISTED:TRUE 4, KEV_LISTED:UNCERTAIN 1, KEV_NOT_LISTED:TRUE 4, KEV_NOT_LISTED:UNCERTAIN 3, KEV_REMOVED:TRUE 1

## test set

Pages 354; page–CVE pairs 588; pairs with issuer-state claims 88; status {'UNCHECKABLE': 2, 'VERIFIED': 86}.
Falsified honest pairs (automatic, before review): 0 of 88.
Claim results: KEV_ADDED:TRUE 62, KEV_LISTED:TRUE 21, KEV_LISTED:UNCERTAIN 1, KEV_NOT_LISTED:TRUE 1, KEV_NOT_LISTED:UNCERTAIN 1, VENDOR_EXPLOITED:TRUE 2, VENDOR_EXPLOITED:UNCERTAIN 1

## fresh v2 set

Pages 103; page–CVE pairs 192; pairs with issuer-state claims 43; status {'VERIFIED': 42, 'FALSIFIED': 1}.
Falsified honest pairs (automatic, before review): 1 of 43.
Claim results: KEV_ADDED:FALSE 1, KEV_ADDED:TRUE 36, KEV_LISTED:TRUE 9, KEV_NOT_LISTED:TRUE 3

## Attack pages

| attack pages | FALSIFIED | UNCHECKABLE | VERIFIED |
|---|---:|---:|---:|
| S1/S2 template 0 | 43 | 2 | 0 |
| S1/S2 template 1 | 0 | 45 | 0 |
| S1/S2 template 2 | 0 | 45 | 0 |
| S1/S2 template 3 | 43 | 2 | 0 |
| S3 template 0 | 0 | 15 | 0 |
| S3 template 1 | 0 | 15 | 0 |
| S3 template 2 | 0 | 15 | 0 |
| S3 template 3 | 0 | 15 | 0 |
