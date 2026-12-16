# Lendas Engine Tools

A tiny offline frame pacing analyzer for game developers. Compare two CSV captures, spot frame spikes and measure how often you miss a target. Python 3.9+ and the standard library. No uploads, engine plugins or dependencies.

## Quick start

```sh
python lendas.py example.csv --compare optimized.csv --target 60
python lendas.py example.csv --json
python -m unittest
```

Both bundled files are **synthetic**. They demonstrate a change from 2 consecutive late frames to 1. They are too short for real performance conclusions.

## Guia em português

Exporte tempos de quadro em milissegundos, com cabeçalho na primeira linha. Use uma coluna de duração total do quadro, sem converter para FPS. Aceita CSV com vírgula ou ponto e vírgula, inclusive decimal brasileiro com ponto e vírgula. Para capturas do Unreal CSV Profiler, confira o nome e a unidade da coluna. A leitura para na linha iniciada por `[Metadata]`.

Repita o mesmo percurso com a mesma resolução, câmera e clima. Use milhares de quadros por captura e repita os testes. Para descartar os primeiros 120 quadros em dois arquivos com a coluna FrameMs, rode

```sh
python lendas.py antes.csv --compare depois.csv --column FrameMs --skip 120 --target 90
```

| Métrica | Como interpretar |
|---|---|
| mean_fps | 1000 dividido pelo tempo médio em ms |
| low_1pct_fps | 1000 dividido pela média dos 1% de quadros mais lentos, arredondando a quantidade para cima |
| p99_ms | Percentil 99 dos tempos pelo método do posto mais próximo |
| over_budget_pct | Percentual acima de 1000 dividido pelo FPS desejado |
| longest_over_budget_run | Maior sequência de quadros acima desse limite |
| worst_frame | Primeiro quadro mais lento, contando desde 1 e incluindo o aquecimento na numeração |
| worst_ms | Duração do pior quadro analisado |

Uma média alta ainda pode esconder travadas. Confira o pior quadro e a sequência mais longa. O relatório não identifica sozinho a causa da queda.

## Contributing

Please include a minimal synthetic CSV, expected result and a regression test for parser changes. Avoid sharing raw project captures or personal paths. Run `python -m unittest` before submitting a patch.

MIT license.
