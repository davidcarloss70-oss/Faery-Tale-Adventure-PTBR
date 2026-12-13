# The Faery Tale Adventure • Mega Drive em português brasileiro

**[Baixar o patch IPS](https://raw.githubusercontent.com/davidcarloss70-oss/Faery-Tale-Adventure-PTBR/main/Patches/Faery-PTBR-previa.ips)** · [Ver capturas](Testes/) · [Relatar um problema](https://github.com/davidcarloss70-oss/Faery-Tale-Adventure-PTBR/issues/new)

Prévia jogável da tradução brasileira para Mega Drive / Genesis. O livro de abertura, os menus, os itens, as falas e as mensagens de campanha identificadas foram traduzidos. O início do jogo foi testado no Genesis Plus GX. A revisão da campanha completa continua em aberto.

| O livro de abertura | A missão de Julian | A aldeia de Tambry |
| :---: | :---: | :---: |
| ![Página de abertura](Testes/02-livro1.png) | ![Pedido do prefeito](Testes/06-missao.png) | ![Início da aventura](Testes/07-tambry.png) |

## Como jogar

1. Separe uma cópia da sua ROM original de **The Faery Tale Adventure (USA, Europe)**, sem cabeçalho extra nem modificações. Confira o tamanho e o CRC32 na tabela abaixo.
2. Baixe o [patch IPS](Patches/Faery-PTBR-previa.ips) e aplique-o uma única vez nessa cópia com um aplicador de patches IPS.
3. Abra o arquivo resultante em um emulador de Mega Drive. A tela de créditos deve mostrar “Aperte START e jogue”.

A distribuição inclui apenas o patch, os textos, o código e as capturas. As ROMs ficam no computador de cada jogador. Se você já tem a versão compilada localmente, basta abrir `ROM/Faery-PTBR.bin`.

| Identificação | Valor |
| --- | --- |
| Original | The Faery Tale Adventure, Book 1, GM T-50156 -01 |
| Tamanho | 524.288 bytes |
| CRC32 original | 963F4969 |
| SHA-256 original | `3041ea2a9e62ed8896f925b7d52c829ff86ac08df2f6ab78f70cfc749c34db94` |
| SHA-256 da prévia | `d6fdf7d51369d09efdaa020b46e36e454a35d4eb3a429dd8216511fb4e2f6e10` |

## Como revisar e compilar

O arquivo `Textos/pt-BR.json` tem 341 entradas. Há 64 falas no bloco principal, 36 itens, 21 opções de viagem e loja, 86 mensagens de eventos e lugares, 19 partes de cenas, 4 páginas do livro e 111 textos ou fragmentos de posição fixa. A contagem inclui fragmentos de frases, controles de posição e artigos removidos para adequar a gramática. O título gráfico, os nomes próprios e as assinaturas das empresas foram preservados.

Edite os valores em UTF-8. Preserve a ordem dos blocos, o sinal `%` para o nome do herói, as quebras `\r`, os espaços de junção e as bordas `^`. As iniciais ornamentais O, T, P e G já fazem parte das páginas do livro. Os textos dessas páginas começam na segunda letra. A fonte usa doze posições para á, à, â, ã, é, ê, í, ó, ô, õ, ú e ç.

Crie a pasta `ROM/` na raiz do projeto e coloque nela a ROM original descompactada. Execute os comandos abaixo na pasta do projeto com Python 3.11. As ferramentas usam apenas a biblioteca padrão.

```powershell
python Ferramentas/compilar.py --verificar
python Ferramentas/compilar.py
python Testes/testar.py
```

O primeiro comando valida em memória. O segundo gera novamente a prévia e o patch. O último compara a compilação, o IPS e os arquivos locais.

## O que foi verificado

- Abertura, quatro páginas do livro, missão do prefeito, entrada em Tambry, menus de ações e itens, comando de pegar objetos e telas de salvar e retomar no Genesis Plus GX. Há 11 capturas em `Testes/`.
- A região das runas de uma partida inicial foi comparada com a mesma sequência no original, sem diferença de pixels.
- Seis testes automáticos cobrem as somas de integridade, reconstrução pelo patch, limites, preços, bordas, alfabeto das runas, ponteiros e preservação das capitulares e ilustrações.

## Revisão pendente

Conferir em jogo a compra com os três irmãos, os nomes e plurais de itens encontrados, viagens e montarias, diálogos longos e a transição entre páginas. Testar a entrada completa das runas, trocas de protagonista, resgates e finais. Procurar ainda mensagens em inglês ou símbolos inesperados. Ao [relatar um problema](https://github.com/davidcarloss70-oss/Faery-Tale-Adventure-PTBR/issues/new), informe o local, o personagem, a ação e o emulador usado. Se puder, inclua uma captura da tela. Evite anexar arquivos do jogo.

## Créditos

- Iniciativa e coordenação do projeto por [davidcarloss70-oss](https://github.com/davidcarloss70-oss).
- Tradução, adaptação da fonte, ferramentas e testes iniciais com assistência de IA (Codex, OpenAI).
- Os créditos originais do jogo foram preservados. Esta é uma tradução de fãs.
