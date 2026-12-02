# cnf-sms-runner

Generic GitHub Actions cube-and-conquer runner for [SAT Modulo Symmetries (SMS)](https://github.com/markirch/sat-modulo-symmetries) on bounded-occurrence $k$-CNF formulas, using the QCIR 2-graph encoding of Zhang, Peitl, and Szeider (SAT 2024, `arXiv:2405.16149`, Zenodo `10.5281/zenodo.11282310`).

Author: Christian Rolando, independent researcher (ORCID `0009-0008-6423-5366`).

## Usage

Trigger the workflow **SMS Cube-and-Conquer Matrix** manually from the GitHub **Actions** tab (or via `gh workflow run sms-matrix.yml`):

```sh
gh workflow run sms-matrix.yml -R LegatronX/cnf-sms-runner \
  -f k=4 -f p=3 -f q=3 -f v=7 -f m=10 -f staircase=201 -f cutoff=18 -f prerun=15 -f cube_timeout=300
```

- **Job `prepare`**: builds/caches `smsg`, generates the QCIR instance and splits it into independent cubes.
- **Job `solve`**: fans out across **20 parallel GitHub runners × 4 vCPUs = 80 concurrent `smsg` workers**.
- **Job `summarize`**: aggregates all shards into a clean Markdown verdict on the workflow summary page (and decodes any discovered CNF model).
