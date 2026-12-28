# How to run a local AI assistant benchmark on one 24 GB GPU

The benchmark sends read-only requests. Start a **single** inference server on a dedicated test host, then run the client from this directory. The client always connects to the IPv4 loopback address. It uses no API key and follows no redirects. Keep the listener private, including from untrusted local applications. Use a separate machine or isolated runtime if that assumption does not hold.

## 1. Check the dataset and scoring

The measured client used CPython 3.12.3 on Linux. Only standard library modules are required. The commands below assume a local virtual environment at `.venv`. Use the equivalent interpreter path on Windows.

```bash
.venv/bin/python -B tools/check.py
```

[The offline runner](../tools/check.py) runs the unit tests, checks every archived experiment and verifies the generated figures with the current interpreter. It stops on the first failure. None of its commands starts a model or requests a rewrite of the archived evidence. On Windows, use `.\.venv\Scripts\python.exe -B tools\check.py` from the repository root. The model weights and server software are separate downloads. Check upstream licenses before using them. Save the exact model revision and server build for any new experiment.

## 2. Choose a server

The commands use environment variables for **your** local weights and binary locations. Provide one visible GPU to the selected server. The examples normalize the listener to port 8080. Replace it on both ends when needed. The profiles are measured configurations, not minimum requirements. Other builds can change the flags, chat template or memory footprint.

### Qwen4 35B-A3B · seppia

```bash
seppia serve "$QWEN4_GGUF" \
  --drafter hybrid --drafter-path "$QWEN4_DRAFT" \
  --quant kv=int8,drafter=int8 --embed-host \
  --ctx 32768 --max-batch 3 --no-vision \
  --model-id qwen4-35b-a3b --device 0 \
  --host 127.0.0.1 --port 8080 --default-effort off
```

Use the first shard of the UD-IQ4_XS GGUF and a compatible draft directory. This profile requires host RAM for pinned tables and experts. One GPU is only part of the memory budget.

[seppia](https://github.com/sfumato-ai/seppia) · [GGUF files](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) · [DFlash2](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2)

### Muse Glimmer 1.5 30B · glimmer-turbo

```bash
LLAMA_ARG_BATCH=1536 llama-server \
  -m "$GLIMMER_GGUF" -ngl 999 -fa on -np 3 -c 24576 \
  -ctk q8_0 -ctv q8_0 -kvu \
  --model-draft "$GLIMMER_DRAFT" -ngld 999 \
  --spec-type draft-dflash2 --spec-draft-n-max 16 \
  --jinja --alias muse-glimmer-1.5-30b --reasoning off \
  --host 127.0.0.1 --port 8080
```

The measured binary identifies as 1.2.0-dev, base commit `e922afc`. Its source checkout had local changes. These instructions describe the run and do not claim a bit-identical rebuild. The target was UD-IQ4_XS with a BF16 DFlash2 draft. The server limited the requested draft length to 15. Use the same process for both Glimmer profiles.

The installed Muse template accepts a low effort request. It can still produce reasoning tokens despite the server flag. The regular client therefore budgets 1024 generated tokens, including internal work. The experimental client calls the renderer, checks the expected suffix and supplies the start of the final JSON response. This path is only for the closed classification task, with no tool calls. See [the protocol](method.md).

[glimmer-turbo](https://github.com/NevermindNilas/glimmer-turbo) · [GGUF files](https://huggingface.co/unsloth/Muse-Glimmer-1.5-30B-GGUF) · [Model card](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF) · [Server interface](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md)

### Qwen3 14B AWQ · vLLM

```bash
OMP_NUM_THREADS=4 vllm serve "$QWEN3_DIR" \
  --served-model-name qwen3-14b-awq --tensor-parallel-size 1 \
  --max-model-len 8192 --max-num-seqs 3 --gpu-memory-utilization 0.80 \
  --dtype half --generation-config vllm --enable-prefix-caching \
  --host 127.0.0.1 --port 8080
```

The client sets `enable_thinking=false` in the chat template parameters. Record the quantization kernel selected on startup when comparing across GPUs.

[Qwen3 AWQ](https://huggingface.co/Qwen/Qwen3-14B-AWQ) · [vLLM](https://github.com/vllm-project/vllm)

## 3. Run only the matching profile

```bash
.venv/bin/python atlas.py qwen4 --port 8080
.venv/bin/python atlas.py glimmer --port 8080
.venv/bin/python atlas.py glimmer-fast --port 8080
.venv/bin/python atlas.py qwen3 --port 8080
```

The runner sends two warm-ups, then shuffles the 32 questions with the same seeds for every profile. Each invocation writes 384 rows to a new file under `runs/`. For a quick pass add `--repeat 1 --out runs/quick.jsonl`. A pre-existing path is rejected. Stop the previous server and check free VRAM before switching weights.

Use `tools/verify.py` for the published evidence. A new measurement belongs in a fresh directory until it has been checked against the same questions and scoring rules. Keep failed runs and record the reason for any exclusion in the [experiment log](experiments.md).
