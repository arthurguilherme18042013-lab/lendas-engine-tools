# Lendas Engine Tools

**Find slow frames, compare Unreal settings and build a coastal driving scene.**

[**Testar no navegador**](https://arthurguilherme18042013-lab.github.io/lendas-engine-tools/) · [Download ZIP](https://github.com/arthurguilherme18042013-lab/lendas-engine-tools/archive/refs/heads/main.zip) · [Guia de instalação](GUIDE.md) · [Report a bug](https://github.com/arthurguilherme18042013-lab/lendas-engine-tools/issues/new)

**Start in 30 seconds.** Extract the ZIP, open `index.html` in a modern browser and try the built-in synthetic demo. The dashboard is in Brazilian Portuguese. No server, account or Python installation required for the browser tools. All captures stay on your machine.

**Teste com a gente.** Abra `example.csv` e depois `optimized.csv`. Experimente uma captura própria. Qual coluna faltou? Qual pico o painel não explicou? [Conte como foi](https://github.com/arthurguilherme18042013-lab/lendas-engine-tools/issues/new) com seu navegador, versão do motor e um exemplo fictício mínimo. Remova dados pessoais e caminhos privados.

### Onde o jogo travou?

Na demonstração a 60 FPS, escolha **Comparação** e clique no primeiro trecho lento. Use as setas no gráfico para examinar os quadros vizinhos. Mude para **Base** e observe como a duração das travadas muda. O relatório JSON inclui os cinco trechos com maior atraso de cada captura.

At 60 FPS, two consecutive 30 ms frames exceed the budget by 26.67 ms in total. A single 40 ms frame exceeds it by 23.33 ms. The dashboard ranks the pair first. Each on-time frame ends a streak. Times include skipped warm-up frames, but those frames never contribute to the ranking. These are CSV-relative timestamps, not synchronized video timecodes.

### Offline dashboard

Compare average FPS, 1% lows, P99, slow-frame streaks and individual spikes. Export a local JSON summary. The Unreal panel generates an A/B test plan for screen percentage or shadows using the original value you supply. It never executes commands or edits engine files. Its suggestions are heuristics. Check the [workflow and limitations](GUIDE.md) before using it on a real capture.

![Cobalt coupe on a Brazilian beachfront avenue, rendered in Blender](chase.png)

| Coastal layout | Side tracking |
| --- | --- |
| ![Generated coast](crane.png) | ![Coupe with a rear wing](side.png) |

These are Blender renders from frame 64 of the included example. All geometry is generated locally. No game files, paid assets, external packages or network connection required after download.

## Studio · Blender 5.2

Download the repository, extract it and run from its root. Replace `blender` with the path to your Blender executable if necessary. Choose a **new** output directory for each run.

```sh
blender -b --factory-startup --python-exit-code 1 -P studio.py -- --out demo --camera chase --wing --preview
```

Open `demo/coast.blend`, switch to camera view and play frames 1–145. The six-second animation runs at 24 fps. The optional PNG uses Cycles. Omit `--preview` to save only the editable scene. Use a separate background process as shown above. Studio initializes an empty scene in that process.

| Option | What changes |
| --- | --- |
| `--seed 86 --blocks 5` | Reproducible buildings, shops and palms. Choose 3–12 blocks. |
| `--paint cobalt` | Also accepts mango, cherry or lagoon. Add `--wing` for a spoiler. |
| `--camera crane` | Aerial view by default. Try side or chase. |
| `--grip 1` | Scale lateral grip from 0.5 to 1.5 in Studio. |
| `--no-slide` | Disable the brief rear grip reduction during the lane change. |

## Experimento de direção

Para recriar as imagens, use o comando acima com `--camera chase`, `--camera side` ou `--camera crane`. Troque também o nome da pasta em `--out`. A avenida, a ciclovia e o calçadão seguem o eixo X. A praia curva fica no lado negativo de Y. Cada unidade representa um metro.

Para comparar a mesma manobra com e sem freio de mão, use apenas Python 3.9 ou superior. Não é necessário abrir o Blender.

```sh
python coast.py > slide.csv
python coast.py --no-slide > control.csv
```

Compare o máximo absoluto de `lateral_m_s` nos dois CSVs. Com aderência 1, a velocidade lateral de pico nesta demonstração é de aproximadamente 0,88 m/s com freio de mão e 0,21 m/s sem ele. A coluna `yaw_rad` registra a orientação em radianos. Esses dados descrevem movimento e não devem ser usados como tempos de quadro.

O modelo plano de dois eixos integra dez passos por quadro, limita as forças laterais e reduz a aderência traseira com o freio de mão. A manobra é pré-programada. O exemplo é um protótipo visual e não simula colisões, suspensão ou física de pneus calibrada. Para testar controles próprios, importe `Car` de `coast.py` e chame `step(1/240, steer, throttle, brake, handbrake, grip)` com direção em radianos e pedais entre 0 e 1.

## Frame pacing · Python 3.9+

Compare two CSV captures, spot frame spikes and measure how often you miss a target. Uses the standard library.

### Quick start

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

Please include a minimal synthetic CSV, expected result and a regression test for parser changes. Avoid sharing raw project captures or personal paths. Run `python -m unittest` and `node --test frames.test.js` (Node 20+) before submitting a patch.

MIT license.
