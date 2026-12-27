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
