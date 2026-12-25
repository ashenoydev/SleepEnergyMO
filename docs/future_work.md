# Future Work

1. **Deep Learning Baselines:**
   - Incorporate CNN-LSTM / Transformer sequence models using the tested resumable PyTorch training harness (`src/sleepmo/models/train_resumable.py`).
   - Benchmark neural representation energy costs vs handcrafted feature pipelines.

2. **Hardware Power Profiling:**
   - Replace analytical relative-unit energy models with real empirical oscilloscope / power monitor measurements on target microcontrollers (e.g., STM32, nRF5340, ESP32-S3).
   - Profile hardware accelerators (CMSIS-NN, Edge Impulse, microTVM).

3. **Multi-Dataset Generalization:**
   - Evaluate Pareto-selected feature subsets across independent cohorts (e.g., Apple Heart & Movement Study, MESA, SHHS, PhysioNet Sleep-EDF).

4. **Online / Streaming Embedded Inference:**
   - Implement fixed-point quantization (INT8) and sliding-window causal buffer management.
   - Evaluate trade-offs under MCU SRAM/Flash memory constraints.
