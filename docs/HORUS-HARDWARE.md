# HORÚS AI — Hardware detection and model sizing

The hardware inventory is local and read-only. Run `horus hardware` for a
human-readable report or `horus hardware --json` for machine-readable output.

The detector reads Linux CPU and memory information, DRM/sysfs GPU metadata,
uses `nvidia-smi` when available, checks root filesystem capacity, and probes
the local Ollama tags endpoint on loopback with a short timeout. Optional
utilities are never required.

## Profiles

- **Mínimo:** very low RAM; prefer a cloud backend only if the operator opts in,
  or a very small local model.
- **Leve:** 8–15 GiB RAM; 1B–3B quantized models.
- **Econômico:** 16–31 GiB RAM; 3B–4B quantized models.
- **Equilibrado em CPU:** 32 GiB or more RAM; up to 8B quantized, with slower
  inference expected.
- **Equilibrado com GPU:** at least 8 GiB VRAM and 16 GiB RAM; up to 8B
  quantized, subject to free VRAM and context length.
- **Avançado:** at least 20 GiB VRAM and 32 GiB RAM; larger quantized models
  may be feasible, but the report does not automatically download or select one.

Recommendations are starting points, not guarantees. Actual capacity depends
on quantization, context length, concurrent applications, runtime, and memory
offload behavior. No hardware inventory is transmitted to cloud providers.
