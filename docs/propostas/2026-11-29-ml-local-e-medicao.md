# Proposta (pendente de aprovação): medir por código, projetar sombra e ferramentas de ML local

**Status:** não aplicada ao `SKILL.md`. Mostrada ao dono em 2026-11-29; aguarda aprovação.
**Origem:** rodada 11 do experimento da raposa (`experiments/raposa/skill-feedback.jsonl`).

## Resumo das mudanças propostas

1. **§4 Ficha de referência — "Meça, não estime."** Extrair a ficha por código, com o mesmo extrator na referência e no sprite gerado:
   - segmentação por material a partir das rampas da ficha;
   - por material: histograma de níveis, direção da luz, fração de transições suaves e largura das bandas;
   - contorno: luminância e cores da borda;
   - marcos: pálpebras, nariz, boca e botas.
   Na raposa, a luz que a skill assumia (alto à esquerda) estava errada: a medida deu luz de cima.
2. **§5** Verificar por código que nenhum pixel de detalhe fica fora da união das peças: detalhe em coordenada fixa vira buraco quando a forma é ajustada.
3. **§6 Ordem de construção:** a luz padrão passa a ser a medida na referência; sem referência, alto à esquerda.
4. **§6 Pixels isolados:** em vez de "sem pixels órfãos", a quantidade fica na faixa de 50–120% da referência (estilos ricos usam pixel solto como AA e textura). Chuvisco em área plana nunca é aceito.
5. **§6 Projetar a sombra em vez de pintá-la:**
   - campo contínuo de sombra por peça (normal, profundidade, posição, oclusão por objetos acima);
   - distribuição de tons local por região;
   - cálculo na área visível da peça;
   - oclusão só entre objetos diferentes.
   O volume vem das bandas estreitas de meio-tom entre luz e sombra.
6. **§6 Contorno seletivo:** com referência, usar a cor de borda medida por material (pode ser colorida na volta inteira) e conferir a luminância média da borda (±3 L*).
7. **§8 Checks:** acrescentar tolerâncias para marcos (±3°, ±2 px), para transição e largura de banda (±15%) e o P(real) do discriminador em validação.
8. **§10 nova — Ferramentas de ML local:** extrator, modelo de sombreamento, ajustador de formas, overlay e discriminador, com as regras do loop tipo GAN:
   - discriminador independente do gerador;
   - termo estrutural na pontuação do gerador;
   - aprovação por validação antes e depois do retreino;
   - vencedor escolhido pela validação;
   - vigilância de exploits, com inspeção visual como segundo verificador;
   - features de maior peso como hints.

## Atualização sugerida após o pixely (2026-11-29)

Substituir o discriminador de imagem única (`tools/disc.py`) pelo crítico do pixely como verificador principal de estilo: ele foi treinado em 3.045 sprites e generaliza para além de uma referência. O discriminador de imagem única continua útil para medir a distância até uma referência específica.

## Acréscimo após a rodada 12 (2026-11-29)

9. **Dois verificadores independentes.** Em loops de otimização, use o discriminador da referência **e** um crítico treinado em dataset amplo (pixely). Um exploit (ex.: ruído Bayer) pode enganar o primeiro e ser pego pelo segundo. Critério de aceite: P(real) do discriminador ≥ versão anterior **e** crítico com "limpo" como defeito mais provável, com chuvisco ≤ 1,1× o da referência.
10. **Detalhe com cor fixa vira peça.** Áreas desenhadas por cima com cor fixa (interior de orelha, ponta de cauda) ficam fora do ajuste de forma e do sombreamento. Torne-as peças do material correto: na raposa, o malva do interior da orelha surgiu sozinho pela distribuição local de tons, e a IoU das áreas creme foi de 0,66 para 0,88.
