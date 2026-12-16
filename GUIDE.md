# Instalação · Lendas Engine Tools 1.0.1

1. Baixe o ZIP na [página de versões](https://github.com/arthurguilherme18042013-lab/lendas-engine-tools/releases).
2. Extraia a pasta inteira. Mantenha index.html, frames.js, panel.js e chase.png juntos.
3. Abra **index.html** no Chrome, Edge ou Firefox atualizado. Não é preciso servidor. Para desinstalar, basta remover a pasta extraída.
4. O painel abre com duas voltas simuladas de 720 quadros. Nenhum resultado da demonstração representa um teste de hardware real.

## Primeira comparação

Clique em **Abrir CSV base** e escolha example.csv. Use **Comparar CSV** para selecionar optimized.csv. A meta de 60 FPS equivale a cerca de 16,67 ms por quadro. Os arquivos didáticos têm oito quadros cada. O painel deve marcar amostra curta, com duas violações do limite na base e uma na comparação. Use o mouse ou as setas no gráfico para examinar os picos.

**Relatório JSON** salva métricas agregadas, meta, descarte inicial e sugestões. O arquivo não contém os nomes das capturas nem os dados quadro a quadro. O processamento fica na máquina.

## Diagnóstico da Unreal

Desde a versão 1.0.1 o painel reconhece GPUTime, GameThreadTime e RenderThreadTime, além dos nomes curtos. Aceita contadores acrescentados ao fim das linhas quando o CSV termina com o cabeçalho completo e a marca [HasHeaderRowAtEnd],1. A ordem das colunas iniciais deve permanecer igual.

Use uma cópia de teste ou uma sessão de desenvolvimento com console habilitado. Para obter arquivos do [CSV Profiler da Epic](https://dev.epicgames.com/documentation/en-us/unreal-engine/csv-profiler?application_version=4.27), experimente `csvprofile start` e `csvprofile stop`. Procure em Saved/Profiling/CSV. A disponibilidade e os nomes das colunas variam por versão, build e plataforma. O painel aceita tabelas compatíveis de outros motores também.

- A primeira linha deve conter os nomes das colunas. Se necessário, altere **Coluna em ms** para corresponder ao arquivo. Use duração total por quadro em milissegundos. Não use FPS ou timestamps acumulados.
- Use UTF-8 e uma linha por quadro. Limite de 16 MiB por arquivo. O painel aceita vírgula, tabulação ou ponto e vírgula. Para vírgula decimal, use um dos dois últimos separadores. Campos entre aspas podem incluir separadores, mas não quebras de linha. A linha [Metadata] encerra a leitura.
- As colunas opcionais GPU, GameThread e RenderThread devem estar em ms. O diagnóstico compara suas médias nos quadros acima do orçamento. Um componente precisa passar da meta e superar os demais em mais de 10% para ser destacado. As tarefas podem se sobrepor. Não some os tempos. Com dados incompletos, use stat unit ou Unreal Insights.
- Mantenha a mesma câmera, resolução, percurso, clima, limites de FPS e período de aquecimento. Evite processos pesados em paralelo. A opção **Ignorar início** descarta a mesma quantidade de quadros nas duas capturas.
- O painel procura regressões no 1% low e P99 mesmo quando a média melhora. Usa uma tolerância heurística de 2% e evita recomendar ajustes com menos de 100 quadros. Para conclusões práticas, compare milhares de quadros e repita as voltas.

## Um ajuste por vez

Abra **Montar um teste reversível**. Consulte o valor efetivo digitando a variável sozinha no console. Anote-o e informe o número no campo **Atual**. Em **Teste**, escolha outro valor. Baixe o roteiro de texto e siga as etapas no console. Espere a captura terminar antes de mudar os valores. Se o teste for interrompido, volte ao valor anotado.

| Variável | Experimento | O que observar |
| --- | --- | --- |
| r.ScreenPercentage | de 100 para 90, se a base for 100 | Nitidez de folhagem e contornos em movimento |
| sg.ShadowQuality | de 3 para 2, se a base for 3 | Contato dos pneus e sombras distantes |

O painel limita a escala a inteiros de 10 a 100 e sombras de 0 a 4. Se o valor original estiver fora desses limites ou for automático, não use o roteiro. A resolução dinâmica, o editor ou o projeto podem substituir valores. Mudar grupos de qualidade pode substituir ajustes personalizados. Para esses casos, teste em sessão descartável. Veja a [referência de escalabilidade da Epic](https://dev.epicgames.com/documentation/en-us/unreal-engine/scalability-reference-for-unreal-engine).

## Outros módulos

A CLI de análise e a simulação de direção usam Python 3.9+. O gerador de cenas requer Blender 5.2. Os testes do painel usam Node 20+. Os comandos estão no [README](README.md). Não é necessário instalar nenhuma dessas ferramentas para abrir o painel.

## Ajude a testar

[Abra uma issue](https://github.com/arthurguilherme18042013-lab/lendas-engine-tools/issues/new) com versão, navegador, motor, passos, resultado esperado e resultado observado. Se precisar mostrar o formato, invente três linhas de CSV. Evite anexar material confidencial, nomes de usuários, arquivos do projeto ou logs completos.
