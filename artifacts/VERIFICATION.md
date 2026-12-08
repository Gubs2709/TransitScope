# Verified submission evidence

Successful run: https://github.com/JayaDatla/bigdataese/actions/runs/48085338944

Tested source commit: `c170796dc7db4b0794ef29f60d0ca8989c34cf62`.

- Python 3.10, Java 17 and pinned PySpark 3.5.3.
- **18 tests passed**, no failures or skips, including synthetic and historical Spark parity and exact bundled-file checksum verification.
- Full historical-data Spark pipeline completed; output includes SQL metrics, plan and route-partitioned Parquet in the CI workspace.
- Actual listening HTTP server returned healthy, source-correct filtered JSON.
- Chromium loaded the application, verified route filtering and unavailable cancellation labels, tested feasible/infeasible scenarios and captured five real screenshots without page errors.
- Report rebuilt with measured Spark evidence and actual screenshot; page count independently checked as **18**.
- The CI-produced ZIP was downloaded, CRC-checked, raw checksums verified and test XML checked locally. It contains the Spark snapshot and evidence, not the earlier synthetic version.

A subsequent documentation-only handoff update records this completed result. No implementation changes were made after the successful run. Local sandbox limitations remain documented as local limitations; they do not describe the successful GitHub runtime.

Still owned by the team: proposal/instructor approval, individual role/contribution allocation, manual acceptance review, video recording and live demonstration/viva. The dataset remains a selected historical morning, not official network-wide service performance.
