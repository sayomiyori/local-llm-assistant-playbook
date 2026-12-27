# Glimmer 1.5 on an RTX 3090 with a Q8 draft

## Question

How many complete, correct answers arrive within one second and within two seconds? Compare a Q8 DFlash2 configuration with the [original Glimmer prefix run](../results/glimmer-fast.jsonl). Keep every miss in the denominator. Report new and recovered question IDs, p50, nearest-rank p95 and throughput for each condition. A response exactly at the deadline counts.

## Protocol

Use the original 64 invented observations, 32 bilingual questions, two context modes and one or three clients. Run three shuffled rounds per condition after one warm-up per mode. Retain all 384 attempts. The runner's `glimmer-fast` field identifies the prompt protocol shared by both runs. The file path identifies the runtime. No changes to the prompt, evidence rules, generation budget or scorer.

Measure wall time from evidence selection through both local HTTP calls and JSON parsing. Exclude warm-up, queue time before a worker begins, browser rendering and external network hops. Use the same host class and driver as [the original profiles](../profiles.json). Treat the comparison as two observations on different runs. The draft, runtime switches and cache history can all affect the result.

## Candidate

Use Muse-Glimmer-1.5-30B UD-IQ4_XS, a Q8_0 DFlash2 draft and the Turbo build based on llama.cpp `e922afc6eaafefa3aafe1ef5a806643171b46841`. This run uses Turbo revision `109555b1c7768ebc97f8bb292c87b97141e7e820` with local build changes. Confirm draft support in the build you use. The bit mask below is specific to this revision.

```sh
export SPEC_TREE_N=32 SPEC_TREE_TOTAL=32 SPEC_TREE_GROW=0.01,0.5,0.8,0.1
export DRAFTOPT=1789
unset GGML_CUDA_U4_PROMPT_BITS
llama-server -m "$TARGET" --model-draft "$DRAFT" -ngl 999 -ngld 999 \
  -fa on -np 3 -c 24576 -kvu -ctk q8_0 -ctv q8_0 --swa-full \
  --spec-type draft-dflash2 --spec-draft-n-max 15 --jinja --reasoning off \
  --temp 0 --host 127.0.0.1 --port 8080 --alias muse-glimmer-1.5-30b \
  --no-webui --no-slots -lv 2
```

With the server running, use a second terminal at the repository root.

```sh
.venv/bin/python atlas.py glimmer-fast --port 8080 --repeat 3 --out runs/q8.jsonl
.venv/bin/python tools/glimmer_q8.py --trace runs/q8.jsonl
```

The [comparison tool](../tools/glimmer_q8.py) checks the original input hashes and regrades the complete trace. It rejects duplicate or missing attempts, unknown fields, invalid times and values outside the fictional vocabulary. An external run never updates the published comparison.

## Results

Each arrow runs from the original BF16 draft configuration to the Q8 configuration. Every row has 96 attempts per configuration.

| Context | Clients | Correct | p50 ms | p95 ms | Correct by 1 s | Correct by 2 s | Requests/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Full | 1 | 94 → 93 | 215.25 → 107.67 | 257.51 → 147.49 | 94 → 93 | 94 → 93 | 4.93 → 9.23 |
| Full | 3 | 95 → 94 | 508.00 → 247.36 | 617.43 → 751.91 | 95 → 91 | 95 → 94 | 5.97 → 9.83 |
| Lookup | 1 | 93 → 93 | 182.20 → 120.78 | 478.59 → 237.58 | 93 → 93 | 93 → 93 | 4.85 → 6.94 |
| Lookup | 3 | 93 → 93 | 447.18 → 295.44 | 892.07 → 466.19 | 93 → 93 | 93 → 93 | 5.96 → 9.58 |

The median fell in all four conditions. At three clients with full context, three correct completions crossed the one-second deadline. That cost is easy to miss if you track only requests per second.

Both configurations failed on the same question. Q16 lists Mica-7B and Mica-7, then asks in Russian for the sector of the second object. The correct answer is West, from N05. The Q8 configuration missed 11 of the 12 repetitions of Q16. Across all questions it scored 373/384, compared with 375/384 in the earlier run. These are repeated measurements of 32 questions. They cannot establish accuracy equivalence on new questions.

For this dataset, use Q8 with lookup when lower p95 matters. Keep the ordinal-reference failure as a regression case. Rerun both configurations in alternating order before attributing the difference to draft precision alone.

[384 measurements](../results/glimmer-q8/trace.jsonl) · [Full comparison and hashes](../results/glimmer-q8/comparison.json) · [Runner](../atlas.py)

Verify the archived measurements offline with `.venv/bin/python tools/glimmer_q8.py`.
